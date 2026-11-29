"""Automated GitHub Profile Quality, Security, Accessibility & Contrast Auditor.

Reusable CLI and library for validating GitHub profile repositories containing
dark/light SVG assets and a README.md showcase.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

DEFAULT_MAX_SVG_BYTES = 50 * 1024
DEFAULT_BUDGET_SVG_BYTES = 10 * 1024

_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_EVENT_HANDLER_RE = re.compile(r"^on[a-z]+$", re.IGNORECASE)
_UNSAFE_URI_RE = re.compile(r"(?:javascript|vbscript)\s*:|data\s*:\s*text/html", re.IGNORECASE)
_EXTERNAL_URL_RE = re.compile(r"(?:^|[\s'\"(])(?:https?:)?//", re.IGNORECASE)
_CSS_IMPORT_RE = re.compile(r"@import\b", re.IGNORECASE)
_CSS_URL_EXTERNAL_RE = re.compile(
    r"url\(\s*['\"]?\s*(?:https?:|//|javascript:|data\s*:\s*text/html)",
    re.IGNORECASE,
)
_REDUCED_MOTION_RE = re.compile(
    r"@media\s*\([^)]*prefers-reduced-motion\s*:\s*reduce[^)]*\)",
    re.IGNORECASE,
)
_TRANSLATE_RE = re.compile(r"translate\(\s*([+-]?\d*\.?\d+)\s*(?:[,\s]\s*([+-]?\d*\.?\d+))?\s*\)")
_MD_LINK_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_DTD_RE = re.compile(r"<!(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)

_FORBIDDEN_SVG_TAGS = {"script", "foreignobject"}
_SMIL_ANIMATION_TAGS = {"animate", "animatetransform", "animatemotion", "set"}
_EXTERNAL_RISK_TAGS = {"image", "feimage", "use"}
_URI_ATTRIBUTES = {"href", "src", "action", "formaction"}


@dataclass(frozen=True)
class Finding:
    """Single validation finding produced during profile auditing."""

    level: str  # "error" | "warning" | "info"
    code: str
    file: str
    message: str


@dataclass
class AuditReport:
    """Aggregated audit report for a GitHub profile repository."""

    root: Path
    svg_files: list[Path]
    findings: list[Finding]
    stats: dict[str, Any]

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "warning"]

    @property
    def infos(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "info"]

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0


def parse_hex_color(value: str) -> tuple[int, int, int]:
    """Parse a #RGB or #RRGGBB hex string into an (r, g, b) 0-255 tuple."""
    candidate = value.strip()
    if not _HEX_COLOR_RE.match(candidate):
        raise ValueError(f"Invalid hex color: {value!r}")
    digits = candidate[1:]
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)


def _srgb_channel_to_linear(channel: int) -> float:
    srgb = channel / 255.0
    if srgb <= 0.04045:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    """Compute WCAG 2.1 relative luminance for a #RGB or #RRGGBB hex color."""
    r, g, b = parse_hex_color(hex_color)
    return (
        0.2126 * _srgb_channel_to_linear(r)
        + 0.7152 * _srgb_channel_to_linear(g)
        + 0.0722 * _srgb_channel_to_linear(b)
    )


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    """Compute WCAG 2.1 contrast ratio between two hex colors (1.0 to 21.0)."""
    l1 = relative_luminance(fg_hex)
    l2 = relative_luminance(bg_hex)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def wcag_threshold(font_size_px: float = 14.0, is_bold: bool = False) -> float:
    """Return WCAG 2.1 AA contrast threshold (3.0 for large text, 4.5 otherwise)."""
    if font_size_px >= 24.0 or (is_bold and font_size_px >= 18.67):
        return 3.0
    return 4.5


def check_wcag_aa(
    fg_hex: str,
    bg_hex: str,
    font_size_px: float = 14.0,
    is_bold: bool = False,
) -> tuple[bool, float, float]:
    """Check whether foreground/background pair meets WCAG 2.1 AA contrast."""
    ratio = contrast_ratio(fg_hex, bg_hex)
    required = wcag_threshold(font_size_px=font_size_px, is_bold=is_bold)
    return ratio >= required, ratio, required


def _local_name(tag_or_attr: str) -> str:
    if "}" in tag_or_attr:
        return tag_or_attr.split("}", 1)[1]
    return tag_or_attr


def _parse_float(raw: str | None, default: float = 0.0) -> float:
    if not raw:
        return default
    cleaned = re.sub(r"(?:px|pt|em|rem|%)\s*$", "", raw.strip(), flags=re.IGNORECASE)
    try:
        return float(cleaned)
    except ValueError:
        return default


def _parse_translate(transform: str | None) -> tuple[float, float]:
    if not transform:
        return 0.0, 0.0
    dx, dy = 0.0, 0.0
    for match in _TRANSLATE_RE.finditer(transform):
        dx += float(match.group(1))
        if match.group(2) is not None:
            dy += float(match.group(2))
    return dx, dy


def _is_opaque_hex(color: str | None, opacity: float = 1.0, fill_opacity: float = 1.0) -> bool:
    if not color or opacity < 0.8 or fill_opacity < 0.8:
        return False
    return bool(_HEX_COLOR_RE.match(color.strip()))


def _collect_gradients(root: ET.Element) -> dict[str, list[str]]:
    gradients: dict[str, list[str]] = {}
    for elem in root.iter():
        lname = _local_name(elem.tag).lower()
        if lname in {"lineargradient", "radialgradient"}:
            gid = elem.attrib.get("id")
            if not gid:
                continue
            stops: list[str] = []
            for child in elem:
                if _local_name(child.tag).lower() == "stop":
                    sc = child.attrib.get("stop-color", "").strip()
                    so = _parse_float(child.attrib.get("stop-opacity"), 1.0)
                    if _is_opaque_hex(sc, opacity=so):
                        stops.append(sc)
            if stops:
                gradients[gid] = stops
    return gradients


def _collect_contrast_data(
    root: ET.Element,
    rel_name: str,
) -> list[Finding]:
    """Audit solid-color and gradient-filled SVG <text> contrast against backdrops."""
    findings: list[Finding] = []
    vb_parts = [p for p in re.split(r"[\s,]+", (root.attrib.get("viewBox") or "").strip()) if p]
    vb_w = _parse_float(vb_parts[2], 880.0) if len(vb_parts) == 4 else _parse_float(root.attrib.get("width"), 880.0)
    vb_h = _parse_float(vb_parts[3], 200.0) if len(vb_parts) == 4 else _parse_float(root.attrib.get("height"), 200.0)

    gradients = _collect_gradients(root)
    backdrops: list[tuple[float, float, float, float, str]] = []
    canvas_bg: str | None = None
    text_items: list[tuple[float, float, list[str], float, bool, str]] = []

    def walk(node: ET.Element, ox: float, oy: float, in_defs: bool) -> None:
        nonlocal canvas_bg
        lname = _local_name(node.tag).lower()
        if lname in {"defs", "clippath", "mask", "pattern"}:
            return
        if node.attrib.get("display") == "none" or _parse_float(node.attrib.get("opacity"), 1.0) <= 0.05:
            return

        tx, ty = _parse_translate(node.attrib.get("transform"))
        cx, cy = ox + tx, oy + ty

        if lname == "rect" and not in_defs:
            fill = node.attrib.get("fill", "").strip()
            op = _parse_float(node.attrib.get("opacity"), 1.0)
            fop = _parse_float(node.attrib.get("fill-opacity"), 1.0)
            if _is_opaque_hex(fill, op, fop):
                rx = cx + _parse_float(node.attrib.get("x"), 0.0)
                ry = cy + _parse_float(node.attrib.get("y"), 0.0)
                rw = _parse_float(node.attrib.get("width"), 0.0)
                rh = _parse_float(node.attrib.get("height"), 0.0)
                if rw > 0 and rh > 0:
                    backdrops.append((rx, ry, rw, rh, fill))
                    if canvas_bg is None and rw >= vb_w * 0.7 and rh >= vb_h * 0.7:
                        canvas_bg = fill

        elif lname == "text" and not in_defs:
            content = "".join(node.itertext()).strip()
            if content:
                fill_attr = node.attrib.get("fill", "").strip()
                fg_candidates: list[str] = []
                if _HEX_COLOR_RE.match(fill_attr):
                    fg_candidates = [fill_attr]
                elif fill_attr.startswith("url(#") and fill_attr.endswith(")"):
                    grad_id = fill_attr[5:-1]
                    fg_candidates = gradients.get(grad_id, [])

                if fg_candidates:
                    px = cx + _parse_float(node.attrib.get("x"), 0.0)
                    py = cy + _parse_float(node.attrib.get("y"), 0.0)
                    font_size = _parse_float(node.attrib.get("font-size"), 16.0)
                    weight_raw = node.attrib.get("font-weight", "400").strip().lower()
                    is_bold = weight_raw in {"bold", "bolder"} or _parse_float(weight_raw, 400.0) >= 700.0
                    text_items.append((px, py, fg_candidates, font_size, is_bold, content[:40]))

        for child in node:
            walk(child, cx, cy, in_defs)

    walk(root, 0.0, 0.0, False)

    for px, py, fg_candidates, font_size, is_bold, snippet in text_items:
        sample_y = py - font_size * 0.35
        bg_hex = canvas_bg
        for rx, ry, rw, rh, fill_hex in backdrops:
            if rx <= px <= (rx + rw) and ry <= sample_y <= (ry + rh):
                bg_hex = fill_hex
        if not bg_hex:
            continue

        for fg_hex in fg_candidates:
            passes, ratio, required = check_wcag_aa(fg_hex, bg_hex, font_size_px=font_size, is_bold=is_bold)
            if not passes:
                findings.append(
                    Finding(
                        level="error",
                        code="SVG_LOW_CONTRAST",
                        file=rel_name,
                        message=(
                            f"Text {snippet!r} ({fg_hex} on {bg_hex}, {font_size:g}px) "
                            f"has contrast {ratio:.2f}:1 < WCAG AA {required:.1f}:1."
                        ),
                    )
                )
    return findings


def _check_svg_security(root: ET.Element, rel_name: str) -> list[Finding]:
    """Inspect parsed SVG DOM for scripts, event handlers, unsafe URIs, and external URLs."""
    findings: list[Finding] = []
    seen_codes: set[tuple[str, str]] = set()

    def add_finding(level: str, code: str, message: str) -> None:
        key = (code, message)
        if key not in seen_codes:
            seen_codes.add(key)
            findings.append(Finding(level=level, code=code, file=rel_name, message=message))

    for elem in root.iter():
        lname = _local_name(elem.tag).lower()

        if lname in _FORBIDDEN_SVG_TAGS:
            add_finding("error", "SVG_FORBIDDEN_TAG", f"Forbidden SVG tag <{lname}> detected.")

        if lname in _SMIL_ANIMATION_TAGS:
            add_finding(
                "warning",
                "SVG_SMIL_ANIMATION",
                f"SMIL <{lname}> ignores CSS prefers-reduced-motion; prefer CSS @keyframes.",
            )

        if lname == "style" and elem.text:
            css_text = elem.text
            if _CSS_IMPORT_RE.search(css_text) or _CSS_URL_EXTERNAL_RE.search(css_text):
                add_finding("error", "SVG_EXTERNAL_RESOURCE", "External CSS @import or url() is blocked by Camo/CSP.")
            if _UNSAFE_URI_RE.search(css_text):
                add_finding("error", "SVG_UNSAFE_URI", "Unsafe script URI inside SVG <style>.")

        for attr_name, attr_val in elem.attrib.items():
            attr_local = _local_name(attr_name).lower()
            val_str = attr_val.strip()

            if _EVENT_HANDLER_RE.match(attr_local):
                add_finding("error", "SVG_EVENT_HANDLER", f"Inline event handler attribute {attr_local}= detected.")

            if _UNSAFE_URI_RE.search(val_str):
                add_finding("error", "SVG_UNSAFE_URI", f"Unsafe script URI in attribute {attr_local}=.")

            if attr_local in _URI_ATTRIBUTES or lname in _EXTERNAL_RISK_TAGS:
                if attr_local in _URI_ATTRIBUTES and _EXTERNAL_URL_RE.search(val_str):
                    add_finding(
                        "error",
                        "SVG_EXTERNAL_RESOURCE",
                        f"External resource URL in <{lname} {attr_local}={val_str!r}> violates Camo/CSP hygiene.",
                    )
            if attr_local == "style" and (_CSS_IMPORT_RE.search(val_str) or _CSS_URL_EXTERNAL_RE.search(val_str)):
                add_finding("error", "SVG_EXTERNAL_RESOURCE", "External URL in inline style= attribute.")

    return findings


def _check_svg_accessibility(root: ET.Element, rel_name: str) -> list[Finding]:
    """Check role='img', accessible name (<title> or aria-label), and reduced-motion CSS."""
    findings: list[Finding] = []

    if root.attrib.get("role") != "img":
        findings.append(
            Finding("error", "SVG_MISSING_ROLE", rel_name, "Root <svg> element must declare role='img'.")
        )

    aria_label = (root.attrib.get("aria-label") or "").strip()
    title_text = ""
    desc_text = ""
    style_chunks: list[str] = []

    for elem in root:
        lname = _local_name(elem.tag).lower()
        if lname == "title" and not title_text:
            title_text = "".join(elem.itertext()).strip()
        elif lname == "desc" and not desc_text:
            desc_text = "".join(elem.itertext()).strip()

    for elem in root.iter():
        if _local_name(elem.tag).lower() == "style" and elem.text:
            style_chunks.append(elem.text)

    if not aria_label and not title_text:
        findings.append(
            Finding(
                "error",
                "SVG_MISSING_ACCESSIBLE_NAME",
                rel_name,
                "Root <svg> must provide non-empty aria-label or child <title>.",
            )
        )

    if not desc_text:
        findings.append(
            Finding(
                "info",
                "SVG_MISSING_DESC",
                rel_name,
                "Consider adding a <desc> child element for richer screen-reader context.",
            )
        )

    combined_css = "\n".join(style_chunks)
    if not _REDUCED_MOTION_RE.search(combined_css):
        findings.append(
            Finding(
                "error",
                "SVG_MISSING_REDUCED_MOTION",
                rel_name,
                "SVG <style> must include '@media (prefers-reduced-motion: reduce)' rule.",
            )
        )

    return findings


def audit_svg_file(
    path: Path,
    max_bytes: int = DEFAULT_MAX_SVG_BYTES,
    budget_bytes: int = DEFAULT_BUDGET_SVG_BYTES,
    rel_root: Path | None = None,
) -> tuple[list[Finding], dict[str, Any]]:
    """Audit a single SVG file for XML well-formedness, security, a11y, size, and contrast."""
    rel_name = str(path.relative_to(rel_root)) if rel_root else path.name
    raw_bytes = path.read_bytes()
    size_bytes = len(raw_bytes)
    stats: dict[str, Any] = {"file": rel_name, "bytes": size_bytes}
    findings: list[Finding] = []

    if size_bytes > max_bytes:
        findings.append(
            Finding(
                "error",
                "SVG_MAX_SIZE_EXCEEDED",
                rel_name,
                f"SVG size {size_bytes} bytes exceeds hard Camo limit ({max_bytes} bytes).",
            )
        )
    elif size_bytes > budget_bytes:
        findings.append(
            Finding(
                "warning",
                "SVG_BUDGET_EXCEEDED",
                rel_name,
                f"SVG size {size_bytes} bytes exceeds tight target budget ({budget_bytes} bytes).",
            )
        )

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        findings.append(Finding("error", "SVG_INVALID_ENCODING", rel_name, f"Non-UTF-8 SVG file: {exc}"))
        return findings, stats

    if _DTD_RE.search(text):
        findings.append(
            Finding(
                "error",
                "SVG_UNSAFE_DTD",
                rel_name,
                "DTD/ENTITY declarations (<!DOCTYPE / <!ENTITY) are forbidden to prevent XXE/expansion.",
            )
        )
        return findings, stats

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        findings.append(Finding("error", "SVG_INVALID_XML", rel_name, f"Malformed XML/SVG: {exc}"))
        return findings, stats

    if _local_name(root.tag).lower() != "svg":
        findings.append(Finding("error", "SVG_INVALID_ROOT", rel_name, f"Expected <svg> root, found <{root.tag}>."))
        return findings, stats

    if not (root.attrib.get("viewBox") or "").strip():
        findings.append(Finding("error", "SVG_MISSING_VIEWBOX", rel_name, "Root <svg> must declare viewBox."))

    findings.extend(_check_svg_security(root, rel_name))
    findings.extend(_check_svg_accessibility(root, rel_name))
    findings.extend(_collect_contrast_data(root, rel_name))
    return findings, stats


class _ReadmeHtmlParser(HTMLParser):
    """Lightweight HTML parser extracting <picture>, <img>, <a>, and <table> structure."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.pictures: list[dict[str, Any]] = []
        self.standalone_imgs: list[dict[str, str]] = []
        self.links: list[str] = []
        self.table_count = 0
        self._current_picture: dict[str, Any] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}

        if t == "table":
            self.table_count += 1
        elif t == "a" and "href" in attr_map:
            self.links.append(attr_map["href"])
        elif t == "picture":
            self._current_picture = {"sources": [], "imgs": []}
        elif t == "source" and self._current_picture is not None:
            self._current_picture["sources"].append(attr_map)
        elif t == "img":
            if self._current_picture is not None:
                self._current_picture["imgs"].append(attr_map)
            else:
                self.standalone_imgs.append(attr_map)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "picture" and self._current_picture is not None:
            self.pictures.append(self._current_picture)
            self._current_picture = None


def _is_external_or_special_uri(uri: str) -> bool:
    stripped = uri.strip()
    if not stripped or stripped.startswith("#"):
        return True
    parsed = urlparse(stripped)
    return parsed.scheme.lower() in {"http", "https", "mailto", "tel", "data"}


def _extract_srcset_urls(srcset: str) -> list[str]:
    urls: list[str] = []
    for entry in srcset.split(","):
        candidate = entry.strip().split()
        if candidate:
            urls.append(candidate[0])
    return urls


def _validate_relative_path(root: Path, raw_uri: str, findings: list[Finding], rel_readme: str) -> None:
    stripped = raw_uri.strip()
    if not stripped:
        return
    if stripped.lower().startswith("http://"):
        findings.append(
            Finding("warning", "README_INSECURE_HTTP", rel_readme, f"Insecure http:// URL {stripped!r}; prefer https://.")
        )
        return
    if _is_external_or_special_uri(stripped):
        return

    clean_path = stripped.split("#", 1)[0].split("?", 1)[0]
    if not clean_path:
        return

    root_resolved = root.resolve()
    target = (root_resolved / clean_path).resolve()
    if not target.is_relative_to(root_resolved):
        findings.append(
            Finding("error", "README_PATH_TRAVERSAL", rel_readme, f"Relative path {stripped!r} escapes repository root.")
        )
        return
    if not target.exists():
        findings.append(
            Finding("error", "README_BROKEN_LINK", rel_readme, f"Referenced relative path does not exist: {stripped!r}.")
        )


def _theme_stem(uri: str, suffix: str) -> str | None:
    clean = uri.strip().split("#", 1)[0].split("?", 1)[0]
    if clean.endswith(suffix):
        return clean[: -len(suffix)]
    return None


def audit_readme(root: Path, readme_name: str = "README.md") -> list[Finding]:
    """Validate README.md dark/light <picture> parity, relative asset paths, and layout hygiene."""
    readme_path = root / readme_name
    if not readme_path.exists():
        return [Finding("error", "README_MISSING", readme_name, f"{readme_name} not found in {root}.")]

    content = readme_path.read_text(encoding="utf-8")
    parser = _ReadmeHtmlParser()
    parser.feed(content)
    parser.close()

    findings: list[Finding] = []
    referenced_local_paths: set[Path] = set()
    root_resolved = root.resolve()

    def track_uri(raw_uri: str) -> None:
        _validate_relative_path(root, raw_uri, findings, readme_name)
        if not _is_external_or_special_uri(raw_uri):
            clean = raw_uri.strip().split("#", 1)[0].split("?", 1)[0]
            if clean:
                referenced_local_paths.add((root_resolved / clean).resolve())

    for link in parser.links:
        track_uri(link)

    for match in _MD_LINK_RE.finditer(content):
        md_target = match.group(1) or match.group(2)
        if md_target:
            track_uri(md_target)

    for img in parser.standalone_imgs:
        src = img.get("src", "")
        track_uri(src)
        if "alt" not in img:
            findings.append(Finding("error", "README_MISSING_ALT", readme_name, f"<img> for {src!r} lacks alt attribute."))
        if src.endswith("-dark.svg") or src.endswith("-light.svg"):
            findings.append(
                Finding(
                    "error",
                    "README_UNPAIRED_THEME_IMAGE",
                    readme_name,
                    f"Theme-specific image {src!r} must be wrapped in <picture> with both dark & light <source>.",
                )
            )

    for idx, pic in enumerate(parser.pictures, start=1):
        dark_urls: list[str] = []
        light_urls: list[str] = []

        for src_tag in pic["sources"]:
            media = src_tag.get("media", "").lower()
            urls = _extract_srcset_urls(src_tag.get("srcset", ""))
            for u in urls:
                track_uri(u)
            if "prefers-color-scheme" in media and "dark" in media:
                dark_urls.extend(urls)
            elif "prefers-color-scheme" in media and "light" in media:
                light_urls.extend(urls)

        for img in pic["imgs"]:
            src = img.get("src", "")
            track_uri(src)
            if "alt" not in img:
                findings.append(
                    Finding("error", "README_MISSING_ALT", readme_name, f"<picture> #{idx} fallback <img> lacks alt attribute.")
                )

        if not dark_urls or not light_urls:
            findings.append(
                Finding(
                    "error",
                    "README_THEME_PARITY_MISSING",
                    readme_name,
                    f"<picture> #{idx} must define both dark and light prefers-color-scheme <source> tags.",
                )
            )
            continue

        for d_url in dark_urls:
            d_stem = _theme_stem(d_url, "-dark.svg")
            if d_stem and not _is_external_or_special_uri(d_url):
                expected_light = f"{d_stem}-light.svg"
                if not any(l_url.split("#", 1)[0].split("?", 1)[0] == expected_light for l_url in light_urls):
                    findings.append(
                        Finding(
                            "error",
                            "README_THEME_PAIR_MISMATCH",
                            readme_name,
                            f"<picture> #{idx} pairs {d_url!r} without matching {expected_light!r}.",
                        )
                    )

    if parser.table_count > 0:
        findings.append(
            Finding(
                "info",
                "README_LAYOUT_TABLE",
                readme_name,
                f"Detected {parser.table_count} HTML <table> element(s); GFM renders borders and squishes mobile cards.",
            )
        )

    assets_dir = root / "assets"
    if assets_dir.is_dir():
        for svg_file in sorted(assets_dir.glob("*.svg")):
            if svg_file.resolve() not in referenced_local_paths:
                findings.append(
                    Finding(
                        "info",
                        "README_ORPHANED_ASSET",
                        str(svg_file.relative_to(root)),
                        f"SVG asset {svg_file.name!r} is not referenced in {readme_name}.",
                    )
                )

    return findings


def audit_profile(
    root: Path,
    max_bytes: int = DEFAULT_MAX_SVG_BYTES,
    budget_bytes: int = DEFAULT_BUDGET_SVG_BYTES,
) -> AuditReport:
    """Run full SVG + README audit across a GitHub profile repository root."""
    root_path = Path(root).resolve()
    svg_files = sorted(p for p in root_path.rglob("*.svg") if ".git" not in p.parts)
    findings: list[Finding] = []
    svg_stats: list[dict[str, Any]] = []

    for svg_path in svg_files:
        svg_findings, stats = audit_svg_file(
            svg_path,
            max_bytes=max_bytes,
            budget_bytes=budget_bytes,
            rel_root=root_path,
        )
        findings.extend(svg_findings)
        svg_stats.append(stats)

    findings.extend(audit_readme(root_path))

    total_bytes = sum(item["bytes"] for item in svg_stats)
    max_observed = max((item["bytes"] for item in svg_stats), default=0)
    summary_stats = {
        "svg_count": len(svg_files),
        "total_svg_bytes": total_bytes,
        "max_svg_bytes": max_observed,
        "files": svg_stats,
    }
    return AuditReport(root=root_path, svg_files=svg_files, findings=findings, stats=summary_stats)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for running the profile audit gate."""
    parser = argparse.ArgumentParser(description="Audit GitHub profile README and SVG assets.")
    parser.add_argument("--root", type=Path, default=Path("."), help="Profile repository root directory.")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_SVG_BYTES, help="Hard per-SVG byte cap.")
    parser.add_argument("--budget-bytes", type=int, default=DEFAULT_BUDGET_SVG_BYTES, help="Target per-SVG byte budget.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as errors (non-zero exit).")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    args = parser.parse_args(argv)

    report = audit_profile(args.root, max_bytes=args.max_bytes, budget_bytes=args.budget_bytes)
    failed = len(report.errors) > 0 or (args.strict and len(report.warnings) > 0)

    if args.json:
        payload = {
            "root": str(report.root),
            "passed": not failed,
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
            "info_count": len(report.infos),
            "stats": report.stats,
            "findings": [asdict(f) for f in report.findings],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"Profile Audit: {report.root} | SVGs: {report.stats['svg_count']} "
            f"| Total: {report.stats['total_svg_bytes']} B | Max: {report.stats['max_svg_bytes']} B"
        )
        for item in report.findings:
            print(f"[{item.level.upper():7s}] {item.code} ({item.file}): {item.message}")
        status = "FAILED" if failed else "PASSED"
        print(
            f"Result: {status} "
            f"(errors={len(report.errors)}, warnings={len(report.warnings)}, infos={len(report.infos)})"
        )

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
