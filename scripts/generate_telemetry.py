"""Generate monochrome dual-theme GitHub profile telemetry and activity pulse SVGs.

Uses Python standard library only. Supports live GitHub REST API fetching,
deterministic offline snapshot mode (--offline), honest pre-sync standby mode
(--standby), and local JSON fixture mode (--fixture).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, TextIO
from xml.sax.saxutils import escape as _xml_escape

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = ROOT_DIR / "assets"
IST_TZ = timezone(timedelta(hours=5, minutes=30))

USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
BIDI_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")
SECRET_PATTERNS = (
    re.compile(r"gh[pousr]_[A-Za-z0-9_]+"),
    re.compile(r"github_pat_[A-Za-z0-9_]+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]+"),
)

FEATURED_REPOS: dict[str, dict[str, str]] = {
    "padikkam": {
        "name": "padikkam",
        "description": "Free, open-source KEAM exam prep app built for students without coaching access.",
        "language": "Dart",
    },
    "lockin": {
        "name": "lockin",
        "description": "Campus attendance and internal marks tracker with shortfall projections and HOD exports.",
        "language": "Dart",
    },
    "obsidian": {
        "name": "obsidian",
        "description": "Windows tray distraction blocker enforcing app whitelists, site blocks, and schedule locks.",
        "language": "Python",
    },
    "zenith": {
        "name": "zenith",
        "description": "Lightweight 3D browser helicopter flight game rendered directly on HTML5 Canvas & WebGL.",
        "language": "JavaScript",
    },
}

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#09090B",
        "surface": "#141418",
        "border": "#22222A",
        "border_strong": "#2E2E38",
        "grid": "#18181E",
        "track": "#1C1C22",
        "accent": "#FAFAFA",
        "beam": "#E4E4E7",
        "text_primary": "#FAFAFA",
        "text_secondary": "#C4C4CC",
        "text_muted": "#92929C",
        "bar_muted": "#525263",
        "lang_shades": ("#FAFAFA", "#B4B4BE", "#80808C", "#525263", "#383844"),
    },
    "light": {
        "bg": "#FFFFFF",
        "surface": "#F1F1F4",
        "border": "#E2E2E8",
        "border_strong": "#D4D4D8",
        "grid": "#EFEFF4",
        "track": "#E4E4E9",
        "accent": "#09090B",
        "beam": "#18181B",
        "text_primary": "#09090B",
        "text_secondary": "#3F3F46",
        "text_muted": "#595962",
        "bar_muted": "#A1A1AA",
        "lang_shades": ("#09090B", "#3F3F46", "#71717A", "#A1A1AA", "#D4D4D8"),
    },
}


def validate_username(username: str) -> str:
    """Validate a GitHub username strictly to prevent URL/path injection."""
    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        raise ValueError(f"Invalid GitHub username: {username!r}")
    return username


def assert_safe_github_url(url: str) -> str:
    """Allow only HTTPS requests to api.github.com without embedded credentials."""
    if not isinstance(url, str) or not url:
        raise ValueError("URL must be a non-empty string.")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Insecure or unsupported URL scheme: {parsed.scheme!r}")
    if parsed.hostname != "api.github.com":
        raise ValueError(f"Disallowed host: {parsed.hostname!r}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Credentials in URL are prohibited.")
    if parsed.port not in (None, 443):
        raise ValueError(f"Disallowed port: {parsed.port!r}")
    return url


def sanitize_text(value: object, max_len: int = 120) -> str:
    """Strip ANSI, control, and bidi characters, collapse whitespace, and bound length."""
    if value is None:
        return ""
    text = str(value)
    text = ANSI_RE.sub("", text)
    text = BIDI_RE.sub("", text)
    text = CONTROL_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if max_len > 0 and len(text) > max_len:
        if max_len > 1:
            text = text[: max_len - 1].rstrip() + "…"
        else:
            text = text[:max_len]
    return text


def xml_text(value: object, max_len: int = 120) -> str:
    """Truncate raw text before XML escaping so entities are never split."""
    cleaned = sanitize_text(value, max_len=max_len)
    return _xml_escape(cleaned, {'"': "&quot;", "'": "&apos;"})


def classify_ist_window(utc_dt: datetime) -> tuple[str, str]:
    """Convert UTC datetime to Kochi IST time string and circadian window label."""
    if utc_dt.tzinfo is None:
        utc_dt = utc_dt.replace(tzinfo=timezone.utc)
    ist_dt = utc_dt.astimezone(IST_TZ)
    time_str = ist_dt.strftime("%H:%M IST")
    hour = ist_dt.hour
    if 5 <= hour < 12:
        window = "MORNING"
    elif 12 <= hour < 17:
        window = "AFTERNOON"
    elif 17 <= hour < 21:
        window = "EVENING"
    else:
        window = "NIGHT"
    return time_str, window


def _parse_iso_utc(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _clamp_int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return max(0, value)
    if isinstance(value, float):
        return max(0, int(value))
    if isinstance(value, str):
        try:
            return max(0, int(value.strip()))
        except ValueError:
            return default
    return default


def _format_age(now_utc: datetime, latest_utc: datetime | None) -> str:
    if latest_utc is None:
        return "IDLE"
    delta_secs = max(0, int((now_utc - latest_utc).total_seconds()))
    if delta_secs < 3600:
        mins = max(1, delta_secs // 60)
        return f"{mins}M AGO"
    if delta_secs < 86400:
        return f"{delta_secs // 3600}H AGO"
    return f"{delta_secs // 86400}D AGO"


class StructuredLogger:
    """Minimal JSON-lines logger with automatic secret redaction."""

    def __init__(
        self,
        stream: TextIO | None = None,
        run_id: str = "local",
        secrets: tuple[str, ...] = (),
    ) -> None:
        self._stream = stream if stream is not None else sys.stderr
        self.run_id = sanitize_text(run_id, max_len=64) or "local"
        self._secrets: list[str] = [s for s in secrets if s]

    def register_secret(self, secret: str | None) -> None:
        if secret and secret not in self._secrets:
            self._secrets.append(secret)

    def _redact(self, text: str) -> str:
        out = text
        for secret in self._secrets:
            out = out.replace(secret, "[REDACTED]")
        for pattern in SECRET_PATTERNS:
            out = pattern.sub("[REDACTED]", out)
        return out

    def log(self, level: str, event: str, **fields: Any) -> None:
        payload = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "level": level.upper(),
            "run_id": self.run_id,
            "event": event,
            **fields,
        }
        line = self._redact(json.dumps(payload, default=str))
        self._stream.write(line + "\n")
        self._stream.flush()


class GitHubClient:
    """Bounded, SSRF-checked GitHub REST API client using stdlib urllib."""

    def __init__(
        self,
        token: str | None = None,
        logger: StructuredLogger | None = None,
        opener: Callable[..., Any] | None = None,
        timeout: float = 10.0,
        max_bytes: int = 2_000_000,
    ) -> None:
        self._token = token.strip() if isinstance(token, str) and token.strip() else None
        self._logger = logger or StructuredLogger()
        if self._token:
            self._logger.register_secret(self._token)
        self._opener = opener if opener is not None else urllib.request.urlopen
        self._timeout = timeout
        self._max_bytes = max(1, int(max_bytes))

    def get_json(self, url: str, *, allow_not_found: bool = False) -> tuple[int, Any]:
        safe_url = assert_safe_github_url(url)
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "sryte-profile-telemetry/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        req = urllib.request.Request(safe_url, headers=headers, method="GET")
        try:
            with self._opener(req, timeout=self._timeout) as resp:
                status = int(getattr(resp, "status", 200))
                raw = resp.read(self._max_bytes + 1)
                if len(raw) > self._max_bytes:
                    self._logger.log("ERROR", "response_too_large", url=safe_url, max_bytes=self._max_bytes)
                    raise ValueError(f"Response from {safe_url} exceeds max_bytes={self._max_bytes}")
                data = json.loads(raw.decode("utf-8"))
                self._logger.log("INFO", "github_api_ok", url=safe_url, status=status, bytes=len(raw))
                return status, data
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and allow_not_found:
                self._logger.log("INFO", "github_api_not_found", url=safe_url, status=404)
                return 404, None
            self._logger.log("ERROR", "github_api_http_error", url=safe_url, status=exc.code)
            raise


@dataclass(frozen=True)
class TelemetrySnapshot:
    username: str
    mode: str
    sync_status: str
    run_id: str
    generated_at: str
    ist_time: str
    ist_window: str
    ist_date: str
    public_repos_count: int
    total_stars: int
    total_forks: int
    total_events_window: int
    latest_activity_age: str
    latest_repo: str
    daily_counts: list[int]
    languages: list[dict[str, Any]]
    featured_repos: list[dict[str, Any]]
    featured_public_count: int
    featured_private_count: int


def normalize_github_payload(
    username: str,
    user_data: Any,
    repos_data: Any,
    events_data: Any,
    *,
    featured_probe: dict[str, tuple[int, Any]] | None = None,
    now_utc: datetime | None = None,
    run_id: str = "local",
    mode: str = "live",
    sync_status: str = "LIVE",
) -> TelemetrySnapshot:
    """Normalize raw GitHub API payloads into a sanitized, bounded TelemetrySnapshot."""
    clean_user = validate_username(username)
    now = now_utc if now_utc is not None else datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)

    ist_time, ist_window = classify_ist_window(now)
    ist_date = now.astimezone(IST_TZ).strftime("%Y-%m-%d")

    user_dict = user_data if isinstance(user_data, dict) else {}
    raw_repos = [r for r in repos_data if isinstance(r, dict)] if isinstance(repos_data, list) else []
    raw_events = [e for e in events_data if isinstance(e, dict)] if isinstance(events_data, list) else []

    if "public_repos" in user_dict and not isinstance(user_dict.get("public_repos"), bool):
        public_repos_count = _clamp_int(user_dict.get("public_repos"), default=len(raw_repos))
    else:
        public_repos_count = len(raw_repos)

    owned_repos = [r for r in raw_repos if not bool(r.get("fork", False))]
    total_stars = sum(_clamp_int(r.get("stargazers_count"), 0) for r in owned_repos)
    total_forks = sum(_clamp_int(r.get("forks_count"), 0) for r in owned_repos)

    # Language mix (owned non-fork repos only, weighted by repo size >= 1)
    lang_weights: dict[str, int] = {}
    for repo in owned_repos:
        raw_lang = repo.get("language")
        if isinstance(raw_lang, str) and raw_lang.strip():
            lang_name = sanitize_text(raw_lang, max_len=24)
            if lang_name:
                weight = max(1, _clamp_int(repo.get("size"), 1))
                lang_weights[lang_name] = lang_weights.get(lang_name, 0) + weight

    total_weight = sum(lang_weights.values())
    languages: list[dict[str, Any]] = []
    if total_weight > 0:
        sorted_langs = sorted(lang_weights.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
        sub_total = sum(w for _, w in sorted_langs)
        for lang_name, weight in sorted_langs:
            pct = round((weight / sub_total) * 100.0, 1)
            languages.append({"name": lang_name, "percent": pct, "weight": weight})
        # Adjust first item so percentages sum to 100.0
        if languages:
            diff = round(100.0 - sum(item["percent"] for item in languages), 1)
            languages[0]["percent"] = round(languages[0]["percent"] + diff, 1)

    # 21-day activity cadence ending on now (UTC dates)
    end_day = now.date()
    start_day = end_day - timedelta(days=20)
    daily_counts = [0] * 21
    latest_event_dt: datetime | None = None
    latest_repo = ""
    total_events_window = 0

    for ev in raw_events:
        ev_dt = _parse_iso_utc(ev.get("created_at"))
        if ev_dt is None:
            continue
        ev_day = ev_dt.date()
        if start_day <= ev_day <= end_day:
            idx = (ev_day - start_day).days
            daily_counts[idx] += 1
            total_events_window += 1
        if latest_event_dt is None or ev_dt > latest_event_dt:
            latest_event_dt = ev_dt
            repo_obj = ev.get("repo")
            if isinstance(repo_obj, dict) and isinstance(repo_obj.get("name"), str):
                repo_full = sanitize_text(repo_obj["name"], max_len=48)
                latest_repo = repo_full.split("/")[-1] if "/" in repo_full else repo_full

    latest_activity_age = _format_age(now, latest_event_dt)

    # Featured repositories with private/curated fallback
    repos_by_lower: dict[str, dict[str, Any]] = {}
    for repo in raw_repos:
        rname = repo.get("name")
        if isinstance(rname, str) and rname.strip():
            repos_by_lower[rname.strip().lower()] = repo

    probe = featured_probe or {}
    featured_repos: list[dict[str, Any]] = []
    featured_public_count = 0
    featured_private_count = 0

    for slug, curated in FEATURED_REPOS.items():
        api_repo = repos_by_lower.get(slug)
        if api_repo is None and slug in probe:
            status_code, probed_data = probe[slug]
            if status_code == 200 and isinstance(probed_data, dict):
                api_repo = probed_data

        if api_repo is not None:
            featured_public_count += 1
            api_desc = sanitize_text(api_repo.get("description"), max_len=140)
            api_lang = sanitize_text(api_repo.get("language"), max_len=24)
            featured_repos.append(
                {
                    "name": slug,
                    "visibility": "public",
                    "description": api_desc if api_desc else curated["description"],
                    "language": api_lang if api_lang else curated["language"],
                    "stars": _clamp_int(api_repo.get("stargazers_count"), 0),
                    "forks": _clamp_int(api_repo.get("forks_count"), 0),
                }
            )
        else:
            featured_private_count += 1
            featured_repos.append(
                {
                    "name": slug,
                    "visibility": "private_curated",
                    "description": curated["description"],
                    "language": curated["language"],
                    "stars": 0,
                    "forks": 0,
                }
            )

    return TelemetrySnapshot(
        username=clean_user,
        mode=sanitize_text(mode, max_len=24) or "live",
        sync_status=sanitize_text(sync_status, max_len=24).upper() or "LIVE",
        run_id=sanitize_text(run_id, max_len=64) or "local",
        generated_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        ist_time=ist_time,
        ist_window=ist_window,
        ist_date=ist_date,
        public_repos_count=public_repos_count,
        total_stars=total_stars,
        total_forks=total_forks,
        total_events_window=total_events_window,
        latest_activity_age=latest_activity_age,
        latest_repo=latest_repo,
        daily_counts=daily_counts,
        languages=languages,
        featured_repos=featured_repos,
        featured_public_count=featured_public_count,
        featured_private_count=featured_private_count,
    )


def _offline_fixture_data() -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministic curated snapshot for --offline verification runs."""
    user = {
        "login": "sryte",
        "name": "Rithin V Suneesh",
        "location": "kochi, in",
        "public_repos": 2,
        "followers": 12,
        "following": 10,
    }
    repos = [
        {
            "name": "padikkam",
            "full_name": "sryte/padikkam",
            "description": FEATURED_REPOS["padikkam"]["description"],
            "language": "Dart",
            "stargazers_count": 14,
            "forks_count": 3,
            "size": 1200,
            "pushed_at": "2026-11-28T16:10:00Z",
            "fork": False,
        },
        {
            "name": "zenith",
            "full_name": "sryte/zenith",
            "description": FEATURED_REPOS["zenith"]["description"],
            "language": "JavaScript",
            "stargazers_count": 6,
            "forks_count": 1,
            "size": 450,
            "pushed_at": "2026-11-24T09:00:00Z",
            "fork": False,
        },
    ]
    events = [
        {
            "type": "PushEvent",
            "created_at": "2026-11-29T06:15:00Z",
            "repo": {"name": "sryte/padikkam"},
            "payload": {"size": 2},
        },
        {
            "type": "PushEvent",
            "created_at": "2026-11-26T14:20:00Z",
            "repo": {"name": "sryte/zenith"},
            "payload": {"size": 1},
        },
    ]
    return user, repos, events


def build_telemetry_svg(snapshot: TelemetrySnapshot, theme: str) -> str:
    """Build 880x176 monochrome live telemetry card SVG."""
    if theme not in THEMES:
        raise ValueError(f"Unsupported theme: {theme!r}. Expected 'dark' or 'light'.")
    t = THEMES[theme]
    is_standby = snapshot.sync_status == "STANDBY"

    status_label = xml_text(snapshot.sync_status, max_len=20)
    ist_badge = xml_text(f"KOCHI · {snapshot.ist_time}", max_len=24)
    user_upper = xml_text(snapshot.username.upper(), max_len=24)

    if is_standby:
        repos_val = "—"
        repos_sub = f"{len(snapshot.featured_repos)} FEATURED · PUSH TO SYNC"
        stars_val = "—"
        stars_sub = "GITHUB REST API"
        act_val = "PENDING"
        act_sub = "TELEMETRY.YML"
        footer_left = "AWAITING LIVE GITHUB ACTIONS TELEMETRY SYNC"
        footer_right = f"{user_upper} · AWAITING ACTIONS SYNC"
    else:
        repos_val = str(snapshot.public_repos_count)
        repos_sub = (
            "NO PUBLIC REPOS"
            if snapshot.public_repos_count == 0
            else f"{snapshot.featured_public_count} PUBLIC · {snapshot.featured_private_count} PRIVATE"
        )
        stars_val = str(snapshot.total_stars)
        stars_sub = f"{snapshot.total_forks} FORKS · OWNED REPOS"
        act_val = xml_text(snapshot.latest_activity_age, max_len=16)
        act_sub = (
            xml_text(snapshot.latest_repo.upper(), max_len=22)
            if snapshot.latest_repo
            else f"{snapshot.total_events_window} EVENTS (21D)"
        )
        if snapshot.languages:
            legend_parts = [
                f"{xml_text(item['name'], max_len=14)} {item['percent']:.0f}%"
                for item in snapshot.languages[:4]
            ]
            footer_left = "  ·  ".join(legend_parts)
        elif snapshot.public_repos_count == 0:
            footer_left = "NO PUBLIC REPOS · WAITING FOR FIRST PUSH"
        else:
            footer_left = "LANGUAGE METRICS UNAVAILABLE"
        footer_right = f"{user_upper} · {status_label}"

    # Build language bar segments
    bar_width = 832.0
    segments: list[str] = []
    if is_standby or not snapshot.languages:
        segments.append(f'<rect x="24.0" y="132" width="{bar_width:.1f}" height="6" fill="{t["bar_muted"]}"/>')
    else:
        cursor = 24.0
        shades = t["lang_shades"]
        for idx, item in enumerate(snapshot.languages):
            w = round((float(item["percent"]) / 100.0) * bar_width, 2)
            if idx == len(snapshot.languages) - 1:
                w = max(0.0, round(24.0 + bar_width - cursor, 2))
            if w > 0:
                fill = shades[min(idx, len(shades) - 1)]
                segments.append(f'<rect x="{cursor:.2f}" y="132" width="{w:.2f}" height="6" fill="{fill}"/>')
                cursor += w

    safe_user = xml_text(snapshot.username, max_len=39)
    window_val = xml_text(snapshot.ist_window, max_len=16)
    window_sub = xml_text(f"UTC+05:30 · {snapshot.ist_date}", max_len=28)

    svg = f"""<svg width="880" height="176" viewBox="0 0 880 176" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{safe_user} live systems telemetry">
  <title>{safe_user} live systems telemetry</title>
  <desc>Automated GitHub telemetry card displaying public repos, stars, latest activity, Kochi IST window, and language breakdown.</desc>
  <defs>
    <linearGradient id="telBeam-{theme}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['beam']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['beam']}" stop-opacity="0.8"/>
      <stop offset="100%" stop-color="{t['beam']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="telClip-{theme}">
      <rect x="1" y="1" width="878" height="174" rx="14"/>
    </clipPath>
    <clipPath id="langBarClip-{theme}">
      <rect x="24" y="132" width="832" height="6" rx="3"/>
    </clipPath>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'SF Pro Display', 'Segoe UI', Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', 'JetBrains Mono', Menlo, Consolas, monospace; }}
      .beam {{ animation: telSlide 8s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      .breathe {{ animation: telBreathe 3.6s ease-in-out infinite; }}
      @keyframes telSlide {{
        0% {{ transform: translateX(-200px); opacity: 0; }}
        20% {{ opacity: 0.9; }}
        80% {{ opacity: 0.9; }}
        100% {{ transform: translateX(920px); opacity: 0; }}
      }}
      @keyframes telBreathe {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.3; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{ animation: none !important; transition: none !important; }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="175" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>

  <g clip-path="url(#telClip-{theme})">
    <rect x="0" y="0.5" width="180" height="1.3" fill="url(#telBeam-{theme})" class="beam"/>

    <circle cx="28" cy="23" r="2.6" fill="{t['accent']}" class="breathe"/>
    <text x="40" y="26.5" fill="{t['text_muted']}" font-size="10" letter-spacing="1.8" class="mono">SYSTEM TELEMETRY  ·  {status_label}</text>

    <rect x="720.0" y="12.5" width="136.0" height="21" rx="10.5" fill="{t['surface']}" stroke="{t['border_strong']}"/>
    <text x="788.0" y="26" text-anchor="middle" fill="{t['text_muted']}" font-size="9" letter-spacing="0.9" class="mono">{ist_badge}</text>

    <line x1="24" y1="44" x2="856" y2="44" stroke="{t['border']}" stroke-width="0.8"/>

    <!-- 4-Column KPI Strip -->
    <g>
      <text x="24" y="64" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1.4" class="mono">PUBLIC REPOS</text>
      <text x="24" y="91" fill="{t['text_primary']}" font-size="22" font-weight="600" letter-spacing="-0.6" class="sans">{repos_val}</text>
      <text x="24" y="107" fill="{t['text_secondary']}" font-size="9.5" letter-spacing="0.5" class="mono">{repos_sub}</text>

      <line x1="232" y1="54" x2="232" y2="108" stroke="{t['border']}" stroke-width="0.8"/>
      <text x="252" y="64" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1.4" class="mono">PUBLIC STARS</text>
      <text x="252" y="91" fill="{t['text_primary']}" font-size="22" font-weight="600" letter-spacing="-0.6" class="sans">{stars_val}</text>
      <text x="252" y="107" fill="{t['text_secondary']}" font-size="9.5" letter-spacing="0.5" class="mono">{stars_sub}</text>

      <line x1="440" y1="54" x2="440" y2="108" stroke="{t['border']}" stroke-width="0.8"/>
      <text x="460" y="64" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1.4" class="mono">LATEST ACTIVITY</text>
      <text x="460" y="91" fill="{t['text_primary']}" font-size="22" font-weight="600" letter-spacing="-0.6" class="sans">{act_val}</text>
      <text x="460" y="107" fill="{t['text_secondary']}" font-size="9.5" letter-spacing="0.5" class="mono">{act_sub}</text>

      <line x1="648" y1="54" x2="648" y2="108" stroke="{t['border']}" stroke-width="0.8"/>
      <text x="668" y="64" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1.4" class="mono">LOCAL WINDOW</text>
      <text x="668" y="91" fill="{t['text_primary']}" font-size="22" font-weight="600" letter-spacing="-0.6" class="sans">{window_val}</text>
      <text x="668" y="107" fill="{t['text_secondary']}" font-size="9.5" letter-spacing="0.5" class="mono">{window_sub}</text>
    </g>

    <line x1="24" y1="118" x2="856" y2="118" stroke="{t['border']}" stroke-width="0.8"/>

    <!-- Stacked Monochrome Language Distribution -->
    <rect x="24" y="132" width="832" height="6" rx="3" fill="{t['track']}"/>
    <g clip-path="url(#langBarClip-{theme})">
      {''.join(segments)}
    </g>

    <!-- Legend & Mode Footer -->
    <text x="24" y="155.5" fill="{t['text_muted']}" font-size="10" letter-spacing="0.6" class="mono">{footer_left}</text>
    <text x="856" y="155.5" text-anchor="end" fill="{t['text_muted']}" font-size="9.5" letter-spacing="0.8" class="mono">{footer_right}</text>
  </g>
</svg>
"""
    ET.fromstring(svg)
    return svg


def build_pulse_svg(snapshot: TelemetrySnapshot, theme: str) -> str:
    """Build 880x156 monochrome 21-day activity cadence and language mix SVG."""
    if theme not in THEMES:
        raise ValueError(f"Unsupported theme: {theme!r}. Expected 'dark' or 'light'.")
    t = THEMES[theme]
    is_standby = snapshot.sync_status == "STANDBY"
    safe_user = xml_text(snapshot.username, max_len=39)

    counts = list(snapshot.daily_counts[:21])
    while len(counts) < 21:
        counts.append(0)

    max_count = max(counts) if counts else 0
    baseline_y = 118.0
    max_bar_h = 58.0
    step_x = (540.0 - 24.0) / 20.0

    bars: list[str] = []
    pts: list[tuple[float, float]] = []
    for i, c in enumerate(counts):
        cx = round(24.0 + i * step_x, 1)
        if max_count > 0 and c > 0 and not is_standby:
            h = round(max(4.0, (c / max_count) * max_bar_h), 1)
            y = round(baseline_y - h, 1)
            fill = t["accent"] if c == max_count else t["bar_muted"]
            opacity = "0.85" if c == max_count else "0.55"
        else:
            h = 2.0
            y = round(baseline_y - h, 1)
            fill = t["bar_muted"]
            opacity = "0.42"
        bars.append(f'<rect x="{cx - 4.0:.1f}" y="{y:.1f}" width="8" height="{h:.1f}" rx="2" fill="{fill}" opacity="{opacity}"/>')
        py = round(baseline_y - ((c / max_count) * max_bar_h if (max_count > 0 and not is_standby) else 0.0), 1)
        pts.append((cx, py))

    path_d = " ".join(f"{'M' if idx == 0 else 'L'} {px:.1f} {py:.1f}" for idx, (px, py) in enumerate(pts))
    end_x, end_y = pts[-1]

    if is_standby:
        pill_text = "STANDBY · AWAITING SYNC"
        right_axis_label = "RUN TELEMETRY.YML"
    elif snapshot.total_events_window == 0:
        pill_text = "STANDBY · 0 EVENTS"
        right_axis_label = "TODAY"
    else:
        pill_text = f"{snapshot.total_events_window} EVENTS · {xml_text(snapshot.sync_status, max_len=12)}"
        right_axis_label = "TODAY"

    pill_w = round(max(132.0, len(pill_text) * 6.5 + 24.0), 1)
    pill_x = round(856.0 - pill_w, 1)
    pill_cx = round(pill_x + pill_w / 2.0, 1)

    # Right panel: top languages
    lang_rows: list[str] = []
    if is_standby or not snapshot.languages:
        empty_msg = "STANDBY · NO LANGUAGE DATA" if is_standby else "STANDBY · NO PUBLIC LANGUAGES"
        lang_rows.append(
            f'<text x="721" y="98" text-anchor="middle" fill="{t["text_muted"]}" font-size="9.5" letter-spacing="0.8" class="mono">{empty_msg}</text>'
        )
    else:
        shades = t["lang_shades"]
        for idx, item in enumerate(snapshot.languages[:4]):
            row_y = 75 + idx * 18
            lname = xml_text(item["name"], max_len=14)
            pct = float(item["percent"])
            bar_w = round(max(2.0, (pct / 100.0) * 118.0), 1)
            fill = shades[min(idx, len(shades) - 1)]
            lang_rows.append(
                f'<text x="586" y="{row_y}" fill="{t["text_secondary"]}" font-size="9.5" class="mono">{lname}</text>'
                f'<rect x="692" y="{row_y - 7}" width="118" height="5" rx="2.5" fill="{t["track"]}"/>'
                f'<rect x="692" y="{row_y - 7}" width="{bar_w:.1f}" height="5" rx="2.5" fill="{fill}"/>'
                f'<text x="856" y="{row_y}" text-anchor="end" fill="{t["text_muted"]}" font-size="9" class="mono">{pct:.0f}%</text>'
            )

    svg = f"""<svg width="880" height="156" viewBox="0 0 880 156" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{safe_user} activity pulse and language mix">
  <title>{safe_user} activity pulse and language mix</title>
  <desc>21-day GitHub activity cadence bars, waveform sparkline, and top programming language distribution.</desc>
  <defs>
    <linearGradient id="pulseBeam-{theme}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['beam']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['beam']}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="{t['beam']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="pulseClip-{theme}">
      <rect x="1" y="1" width="878" height="154" rx="14"/>
    </clipPath>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', 'JetBrains Mono', Menlo, Consolas, monospace; }}
      .beam {{ animation: pulseSlide 9s cubic-bezier(0.4, 0, 0.2, 1) 1.2s infinite; }}
      .pulse-dot {{ animation: dotBeat 2.8s ease-in-out infinite; }}
      .beacon-ring {{ animation: ringPing 2.8s ease-out infinite; transform-origin: {end_x:.1f}px {end_y:.1f}px; }}
      @keyframes pulseSlide {{
        0% {{ transform: translateX(-200px); opacity: 0; }}
        20% {{ opacity: 0.85; }}
        80% {{ opacity: 0.85; }}
        100% {{ transform: translateX(920px); opacity: 0; }}
      }}
      @keyframes dotBeat {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes ringPing {{
        0% {{ transform: scale(0.7); opacity: 0.7; }}
        100% {{ transform: scale(2.1); opacity: 0; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{ animation: none !important; transition: none !important; }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="155" rx="14" fill="{t['bg']}" stroke="{t['border']}"/>

  <g clip-path="url(#pulseClip-{theme})">
    <rect x="0" y="0.5" width="160" height="1.2" fill="url(#pulseBeam-{theme})" class="beam"/>

    <circle cx="28" cy="21" r="2.6" fill="{t['accent']}" class="pulse-dot"/>
    <text x="40" y="24.5" fill="{t['text_muted']}" font-size="10" letter-spacing="1.8" class="mono">ACTIVITY PULSE  ·  21D CADENCE</text>

    <rect x="{pill_x:.1f}" y="10.5" width="{pill_w:.1f}" height="21" rx="10.5" fill="{t['surface']}" stroke="{t['border_strong']}"/>
    <text x="{pill_cx:.1f}" y="24" text-anchor="middle" fill="{t['text_muted']}" font-size="9" letter-spacing="0.9" class="mono">{pill_text}</text>

    <line x1="24" y1="40" x2="856" y2="40" stroke="{t['border']}" stroke-width="0.8"/>

    <!-- Left Panel: 21-Day Cadence Bars + Sparkline -->
    <line x1="24" y1="56" x2="540" y2="56" stroke="{t['grid']}" stroke-width="0.7"/>
    <line x1="24" y1="87" x2="540" y2="87" stroke="{t['grid']}" stroke-width="0.7" stroke-dasharray="2 4"/>
    <line x1="24" y1="118" x2="540" y2="118" stroke="{t['border']}" stroke-width="0.8"/>

    <g>{''.join(bars)}</g>
    <path d="{path_d}" stroke="{t['accent']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    <circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="4.5" stroke="{t['accent']}" stroke-width="1" fill="none" class="beacon-ring"/>
    <circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="2.6" fill="{t['accent']}" class="pulse-dot"/>

    <text x="24" y="135" fill="{t['text_muted']}" font-size="8.5" letter-spacing="0.8" class="mono">-20D</text>
    <text x="282" y="135" text-anchor="middle" fill="{t['text_muted']}" font-size="8.5" letter-spacing="0.8" class="mono">-10D</text>
    <text x="540" y="135" text-anchor="end" fill="{t['text_muted']}" font-size="8.5" letter-spacing="0.8" class="mono">{right_axis_label}</text>

    <!-- Vertical Divider -->
    <line x1="564" y1="50" x2="564" y2="138" stroke="{t['border']}" stroke-width="0.8"/>

    <!-- Right Panel: Language Mix -->
    <text x="586" y="57" fill="{t['text_muted']}" font-size="9" letter-spacing="1.5" class="mono">LANGUAGE MIX</text>
    <g>{''.join(lang_rows)}</g>
  </g>
</svg>
"""
    ET.fromstring(svg)
    return svg


def _write_step_summary(snapshot: TelemetrySnapshot) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if not summary_path:
        return
    lines = [
        f"### Profile Telemetry Sync — `{snapshot.username}`",
        "",
        f"- **Mode**: `{snapshot.mode}` (`{snapshot.sync_status}`)",
        f"- **Generated (UTC)**: `{snapshot.generated_at}` (`{snapshot.ist_time}`)",
        f"- **Public Repos / Stars / Events (21d)**: `{snapshot.public_repos_count}` / `{snapshot.total_stars}` / `{snapshot.total_events_window}`",
        "",
        "| Featured Repo | Visibility | Language | Stars |",
        "| :--- | :--- | :--- | ---: |",
    ]
    for repo in snapshot.featured_repos:
        lines.append(
            f"| `{repo['name']}` | `{repo['visibility']}` | {repo['language']} | {repo['stars']} |"
        )
    lines.append("")
    Path(summary_path).parent.mkdir(parents=True, exist_ok=True)
    with Path(summary_path).open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate live GitHub telemetry and pulse SVGs.")
    parser.add_argument("--username", default="sryte", help="GitHub username")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for SVGs")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path for observability JSON summary")
    parser.add_argument("--run-id", default="local", help="Workflow or local run identifier")
    parser.add_argument("--now", default=None, help="Optional ISO-8601 UTC timestamp for deterministic runs")
    parser.add_argument("--offline", action="store_true", help="Run in deterministic offline snapshot mode")
    parser.add_argument("--standby", action="store_true", help="Render honest pre-sync standby placeholders")
    parser.add_argument("--fixture", type=Path, default=None, help="Load GitHub payload from a local JSON fixture")
    args = parser.parse_args(argv)

    username = validate_username(args.username)
    now_utc = _parse_iso_utc(args.now) if args.now else datetime.now(timezone.utc)
    if args.now and now_utc is None:
        raise ValueError(f"Invalid --now ISO timestamp: {args.now!r}")

    token = os.environ.get("GITHUB_TOKEN")
    logger = StructuredLogger(run_id=args.run_id)
    if token:
        logger.register_secret(token)

    featured_probe: dict[str, tuple[int, Any]] = {}
    if args.standby:
        snapshot = normalize_github_payload(
            username,
            {"login": username, "public_repos": 0},
            [],
            [],
            now_utc=now_utc,
            run_id=args.run_id,
            mode="standby",
            sync_status="STANDBY",
        )
    elif args.offline:
        user_data, repos_data, events_data = _offline_fixture_data()
        snapshot = normalize_github_payload(
            username,
            user_data,
            repos_data,
            events_data,
            now_utc=now_utc,
            run_id=args.run_id,
            mode="offline",
            sync_status="SNAPSHOT",
        )
    elif args.fixture is not None:
        payload = json.loads(args.fixture.read_text(encoding="utf-8"))
        snapshot = normalize_github_payload(
            username,
            payload.get("user", {}),
            payload.get("repos", []),
            payload.get("events", []),
            now_utc=now_utc,
            run_id=args.run_id,
            mode="fixture",
            sync_status="FIXTURE",
        )
    else:
        client = GitHubClient(token=token, logger=logger)
        _, user_data = client.get_json(f"https://api.github.com/users/{username}")
        _, repos_data = client.get_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated"
        )
        _, events_data = client.get_json(
            f"https://api.github.com/users/{username}/events/public?per_page=100"
        )
        known_names = {
            r.get("name", "").lower()
            for r in (repos_data if isinstance(repos_data, list) else [])
            if isinstance(r, dict)
        }
        for slug in FEATURED_REPOS:
            if slug not in known_names:
                featured_probe[slug] = client.get_json(
                    f"https://api.github.com/repos/{username}/{slug}",
                    allow_not_found=True,
                )
        snapshot = normalize_github_payload(
            username,
            user_data,
            repos_data,
            events_data,
            featured_probe=featured_probe,
            now_utc=now_utc,
            run_id=args.run_id,
            mode="live",
            sync_status="LIVE",
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "telemetry-dark.svg": build_telemetry_svg(snapshot, "dark"),
        "telemetry-light.svg": build_telemetry_svg(snapshot, "light"),
        "pulse-dark.svg": build_pulse_svg(snapshot, "dark"),
        "pulse-light.svg": build_pulse_svg(snapshot, "light"),
    }
    for fname, content in outputs.items():
        (args.out_dir / fname).write_text(content, encoding="utf-8")

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(asdict(snapshot), indent=2) + "\n", encoding="utf-8")

    _write_step_summary(snapshot)
    logger.log("INFO", "telemetry_generated", out_dir=str(args.out_dir), mode=snapshot.mode, sync_status=snapshot.sync_status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
