"""Unit and integration tests for the GitHub Profile Audit Suite.

Written following TDD (RED -> GREEN -> REFACTOR): these tests define the exact
contract for XML well-formedness, Camo/CSP SVG security, dark/light <picture>
parity, accessibility attributes, byte budgets, and WCAG contrast verification.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.audit_profile import (  # noqa: E402
    DEFAULT_BUDGET_SVG_BYTES,
    DEFAULT_MAX_SVG_BYTES,
    audit_profile,
    audit_readme,
    audit_svg_file,
    check_wcag_aa,
    contrast_ratio,
    parse_hex_color,
    relative_luminance,
)


VALID_DARK_SVG = """<svg width="430" height="164" viewBox="0 0 430 164" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="sample card">
  <title>Sample Card (Dark)</title>
  <desc>Clean accessible dark card fixture.</desc>
  <defs>
    <style>
      .sans { font-family: -apple-system, BlinkMacSystemFont, sans-serif; }
      .pulse { animation: pulse 3s ease-in-out infinite; }
      @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
      @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after { animation: none !important; transition: none !important; }
      }
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="429" height="163" rx="12" fill="#0D0D10" stroke="#27272A"/>
  <text x="24" y="42" fill="#FAFAFA" font-size="16" font-weight="600" class="sans">padikkam</text>
  <text x="24" y="76" fill="#A1A1AA" font-size="12.5" class="sans">Accessible body copy on dark surface.</text>
</svg>
"""

VALID_LIGHT_SVG = VALID_DARK_SVG.replace("#0D0D10", "#FAFAFA").replace("#27272A", "#E4E4E7").replace("#FAFAFA\"", "#09090B\"").replace("#A1A1AA", "#52525B").replace("Dark", "Light")
# Fix the double replacement of #FAFAFA if rect fill was affected:
VALID_LIGHT_SVG = """<svg width="430" height="164" viewBox="0 0 430 164" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="sample card">
  <title>Sample Card (Light)</title>
  <desc>Clean accessible light card fixture.</desc>
  <defs>
    <style>
      .sans { font-family: -apple-system, BlinkMacSystemFont, sans-serif; }
      .pulse { animation: pulse 3s ease-in-out infinite; }
      @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
      @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after { animation: none !important; transition: none !important; }
      }
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="429" height="163" rx="12" fill="#FAFAFA" stroke="#E4E4E7"/>
  <text x="24" y="42" fill="#09090B" font-size="16" font-weight="600" class="sans">padikkam</text>
  <text x="24" y="76" fill="#52525B" font-size="12.5" class="sans">Accessible body copy on light surface.</text>
</svg>
"""


class TestWcagContrastHelpers(unittest.TestCase):
    def test_parse_hex_color_supports_short_and_full_hex(self) -> None:
        self.assertEqual(parse_hex_color("#fff"), (255, 255, 255))
        self.assertEqual(parse_hex_color("#09090B"), (9, 9, 11))

    def test_parse_hex_color_rejects_invalid_strings(self) -> None:
        with self.assertRaises(ValueError):
            parse_hex_color("not-a-color")

    def test_relative_luminance_extremes(self) -> None:
        self.assertAlmostEqual(relative_luminance("#000000"), 0.0, places=5)
        self.assertAlmostEqual(relative_luminance("#FFFFFF"), 1.0, places=5)

    def test_contrast_ratio_black_on_white_is_21(self) -> None:
        self.assertAlmostEqual(contrast_ratio("#000000", "#FFFFFF"), 21.0, places=2)

    def test_check_wcag_aa_rejects_low_contrast_zinc_pair(self) -> None:
        passes, ratio, required = check_wcag_aa("#52525B", "#09090B", font_size_px=11.0)
        self.assertFalse(passes)
        self.assertLess(ratio, 3.0)
        self.assertEqual(required, 4.5)

    def test_check_wcag_aa_accepts_accessible_swiss_pair(self) -> None:
        passes, ratio, required = check_wcag_aa("#8E8E98", "#09090B", font_size_px=11.0)
        self.assertTrue(passes)
        self.assertGreater(ratio, 6.0)
        self.assertEqual(required, 4.5)

    def test_check_wcag_aa_uses_lower_threshold_for_large_text(self) -> None:
        passes, ratio, required = check_wcag_aa("#767676", "#000000", font_size_px=24.0)
        self.assertTrue(passes)
        self.assertGreaterEqual(ratio, 3.0)
        self.assertEqual(required, 3.0)


class TestSvgAudit(unittest.TestCase):
    def _write_svg(self, directory: Path, name: str, content: str) -> Path:
        path = directory / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_valid_svg_passes_all_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "card-dark.svg", VALID_DARK_SVG)
            findings, stats = audit_svg_file(svg_path)
            errors = [f for f in findings if f.level == "error"]
            self.assertEqual(errors, [])
            self.assertGreater(stats["bytes"], 0)

    def test_malformed_xml_fails_with_invalid_xml_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "broken.svg", "<svg><rect></svg>")
            findings, _ = audit_svg_file(svg_path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_INVALID_XML", codes)

    def test_rejects_doctype_and_entity_declarations(self) -> None:
        payload = '<!DOCTYPE svg [<!ENTITY x "boom">]>' + VALID_DARK_SVG
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "xxe.svg", payload)
            findings, _ = audit_svg_file(svg_path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_UNSAFE_DTD", codes)

    def test_rejects_script_tag_and_event_handlers(self) -> None:
        xss_svg = VALID_DARK_SVG.replace(
            "</defs>",
            "</defs><script>alert(1)</script><rect onload=\"alert(2)\" width=\"10\" height=\"10\"/>",
        )
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "xss.svg", xss_svg)
            findings, _ = audit_svg_file(svg_path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_FORBIDDEN_TAG", codes)
            self.assertIn("SVG_EVENT_HANDLER", codes)

    def test_rejects_external_http_image_and_css_import(self) -> None:
        ext_svg = VALID_DARK_SVG.replace(
            "@keyframes pulse",
            "@import url('https://evil.example/font.css'); @keyframes pulse",
        ).replace(
            "</svg>",
            '<image href="https://tracker.example/pixel.png" width="1" height="1"/></svg>',
        )
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "external.svg", ext_svg)
            findings, _ = audit_svg_file(svg_path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_EXTERNAL_RESOURCE", codes)

    def test_rejects_javascript_uri(self) -> None:
        js_svg = VALID_DARK_SVG.replace(
            "</svg>",
            '<a href="javascript:alert(1)"><text x="10" y="20" fill="#FAFAFA">click</text></a></svg>',
        )
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "js-uri.svg", js_svg)
            findings, _ = audit_svg_file(svg_path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_UNSAFE_URI", codes)

    def test_requires_role_img_accessible_name_and_reduced_motion(self) -> None:
        inaccessible = """<svg width="100" height="50" viewBox="0 0 100 50" xmlns="http://www.w3.org/2000/svg">
          <rect width="100" height="50" fill="#09090B"/>
        </svg>"""
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "inaccessible.svg", inaccessible)
            findings, _ = audit_svg_file(svg_path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_MISSING_ROLE", codes)
            self.assertIn("SVG_MISSING_ACCESSIBLE_NAME", codes)
            self.assertIn("SVG_MISSING_REDUCED_MOTION", codes)

    def test_accepts_title_element_as_accessible_name_without_aria_label(self) -> None:
        title_only = VALID_DARK_SVG.replace(' aria-label="sample card"', "")
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "title-only.svg", title_only)
            findings, _ = audit_svg_file(svg_path)
            errors = [f for f in findings if f.level == "error"]
            self.assertEqual(errors, [])

    def test_flags_oversized_svg_budget_and_hard_limit(self) -> None:
        bloated_comment = "<!-- " + ("x" * 11000) + " -->"
        bloated = VALID_DARK_SVG.replace("</svg>", bloated_comment + "</svg>")
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "bloated.svg", bloated)
            findings, _ = audit_svg_file(svg_path, max_bytes=DEFAULT_MAX_SVG_BYTES, budget_bytes=DEFAULT_BUDGET_SVG_BYTES)
            warn_codes = {f.code for f in findings if f.level == "warning"}
            self.assertIn("SVG_BUDGET_EXCEEDED", warn_codes)

            findings_hard, _ = audit_svg_file(svg_path, max_bytes=10240, budget_bytes=8192)
            err_codes = {f.code for f in findings_hard if f.level == "error"}
            self.assertIn("SVG_MAX_SIZE_EXCEEDED", err_codes)

    def test_detects_low_contrast_text_against_card_background(self) -> None:
        low_contrast = VALID_DARK_SVG.replace(
            "#A1A1AA", "#52525B"
        )
        with tempfile.TemporaryDirectory() as tmp:
            svg_path = self._write_svg(Path(tmp), "low-contrast.svg", low_contrast)
            findings, _ = audit_svg_file(svg_path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_LOW_CONTRAST", codes)


class TestReadmeParityAudit(unittest.TestCase):
    def _create_repo(self, root: Path, readme_content: str, create_light: bool = True) -> None:
        assets = root / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        (assets / "card-sample-dark.svg").write_text(VALID_DARK_SVG, encoding="utf-8")
        if create_light:
            (assets / "card-sample-light.svg").write_text(VALID_LIGHT_SVG, encoding="utf-8")
        (root / "README.md").write_text(readme_content, encoding="utf-8")

    def test_valid_picture_dark_light_pair_passes(self) -> None:
        readme = """
<p align="center">
  <a href="https://github.com/sryte/padikkam">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/card-sample-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/card-sample-light.svg" />
      <img alt="padikkam" src="./assets/card-sample-dark.svg" width="49%" />
    </picture>
  </a>
</p>
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_repo(root, readme, create_light=True)
            findings = audit_readme(root)
            errors = [f for f in findings if f.level == "error"]
            self.assertEqual(errors, [])

    def test_missing_light_source_or_missing_file_fails(self) -> None:
        readme = """
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/card-sample-dark.svg" />
  <img alt="sample" src="./assets/card-sample-dark.svg" />
</picture>
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_repo(root, readme, create_light=False)
            findings = audit_readme(root)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("README_THEME_PARITY_MISSING", codes)

    def test_broken_relative_path_fails(self) -> None:
        readme = """
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/missing-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/missing-light.svg" />
  <img alt="missing" src="./assets/missing-dark.svg" />
</picture>
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_repo(root, readme, create_light=True)
            findings = audit_readme(root)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("README_BROKEN_LINK", codes)

    def test_unpaired_dark_svg_outside_picture_fails(self) -> None:
        readme = '<img alt="solo" src="./assets/card-sample-dark.svg" />'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._create_repo(root, readme, create_light=True)
            findings = audit_readme(root)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("README_UNPAIRED_THEME_IMAGE", codes)


class TestFullProfileAuditAndCli(unittest.TestCase):
    def test_end_to_end_audit_and_cli_json_output(self) -> None:
        readme = """
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/card-sample-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/card-sample-light.svg" />
    <img alt="sample" src="./assets/card-sample-dark.svg" width="100%" />
  </picture>
</p>
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "assets"
            assets.mkdir()
            (assets / "card-sample-dark.svg").write_text(VALID_DARK_SVG, encoding="utf-8")
            (assets / "card-sample-light.svg").write_text(VALID_LIGHT_SVG, encoding="utf-8")
            (root / "README.md").write_text(readme, encoding="utf-8")

            report = audit_profile(root)
            self.assertTrue(report.passed)
            self.assertEqual(len(report.svg_files), 2)

            proc = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "scripts" / "audit_profile.py"), "--root", str(root), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["passed"])
            self.assertEqual(payload["error_count"], 0)

    def test_rejects_foreign_object_and_pill_low_contrast(self) -> None:
        bad_svg = VALID_DARK_SVG.replace(
            "</svg>",
            '<foreignObject x="0" y="0" width="10" height="10"/>'
            '<rect x="200" y="20" width="120" height="24" fill="#F4F4F5"/>'
            '<text x="260" y="36" fill="#71717A" font-size="10">BAD PILL</text></svg>',
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.svg"
            path.write_text(bad_svg, encoding="utf-8")
            findings, _ = audit_svg_file(path)
            codes = {f.code for f in findings if f.level == "error"}
            self.assertIn("SVG_FORBIDDEN_TAG", codes)
            self.assertIn("SVG_LOW_CONTRAST", codes)

    def test_strict_mode_fails_on_warnings(self) -> None:
        smil_svg = VALID_DARK_SVG.replace(
            "</defs>",
            '<linearGradient id="g"><animate attributeName="x1" values="0;1" dur="2s"/></linearGradient></defs>',
        )
        readme = """
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/card-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/card-light.svg" />
  <img alt="card" src="./assets/card-dark.svg" />
</picture>
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "assets"
            assets.mkdir()
            (assets / "card-dark.svg").write_text(smil_svg, encoding="utf-8")
            (assets / "card-light.svg").write_text(VALID_LIGHT_SVG, encoding="utf-8")
            (root / "README.md").write_text(readme, encoding="utf-8")

            proc_default = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "scripts" / "audit_profile.py"), "--root", str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_default.returncode, 0, msg=proc_default.stdout)

            proc_strict = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "scripts" / "audit_profile.py"), "--root", str(root), "--strict"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_strict.returncode, 1, msg=proc_strict.stdout)

    def test_detects_layout_table_and_orphaned_asset(self) -> None:
        readme = """
<table><tr><td>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/card-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/card-light.svg" />
  <img alt="card" src="./assets/card-dark.svg" />
</picture>
</td></tr></table>
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "assets"
            assets.mkdir()
            (assets / "card-dark.svg").write_text(VALID_DARK_SVG, encoding="utf-8")
            (assets / "card-light.svg").write_text(VALID_LIGHT_SVG, encoding="utf-8")
            (assets / "unused-dark.svg").write_text(VALID_DARK_SVG, encoding="utf-8")
            (root / "README.md").write_text(readme, encoding="utf-8")
            findings = audit_readme(root)
            codes = {f.code for f in findings}
            self.assertIn("README_LAYOUT_TABLE", codes)
            self.assertIn("README_ORPHANED_ASSET", codes)

    def test_current_repository_passes_strict_audit(self) -> None:
        if not (PROJECT_ROOT / "README.md").exists():
            self.skipTest("Standalone test run without README.md")
        report = audit_profile(PROJECT_ROOT, budget_bytes=16 * 1024)
        self.assertEqual(report.errors, [], msg=f"Unexpected errors: {report.errors}")
        self.assertEqual(report.warnings, [], msg=f"Unexpected warnings: {report.warnings}")
        self.assertEqual(report.infos, [], msg=f"Unexpected infos: {report.infos}")


if __name__ == "__main__":
    unittest.main()
