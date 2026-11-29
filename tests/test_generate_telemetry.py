"""Unit and integration tests for scripts/generate_telemetry.py."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import generate_telemetry as gt  # noqa: E402


FIXED_NOW = datetime(2026, 11, 29, 10, 57, 58, tzinfo=timezone.utc)


def _sample_user(public_repos: int = 4) -> dict:
    return {
        "login": "sryte",
        "name": "Rithin V Suneesh",
        "location": "kochi, in",
        "public_repos": public_repos,
        "followers": 19,
        "following": 14,
    }


def _sample_repos() -> list[dict]:
    return [
        {
            "name": "padikkam",
            "full_name": "sryte/padikkam",
            "description": "Free, open-source KEAM exam prep app built for students without coaching access.",
            "language": "Dart",
            "stargazers_count": 24,
            "forks_count": 5,
            "size": 1420,
            "pushed_at": "2026-11-28T16:10:00Z",
            "fork": False,
            "archived": False,
        },
        {
            "name": "zenith",
            "full_name": "sryte/zenith",
            "description": "Lightweight 3D browser helicopter flight game rendered directly on HTML5 Canvas & WebGL.",
            "language": "JavaScript",
            "stargazers_count": 9,
            "forks_count": 2,
            "size": 480,
            "pushed_at": "2026-11-20T09:00:00Z",
            "fork": False,
            "archived": False,
        },
        {
            "name": "esp32-telemetry-node",
            "full_name": "sryte/esp32-telemetry-node",
            "description": "Low-power sensor node firmware.",
            "language": "C++",
            "stargazers_count": 6,
            "forks_count": 1,
            "size": 310,
            "pushed_at": "2026-11-24T12:00:00Z",
            "fork": False,
            "archived": False,
        },
        {
            "name": "forked-demo",
            "full_name": "sryte/forked-demo",
            "description": "Forked reference repo.",
            "language": "Rust",
            "stargazers_count": 100,
            "forks_count": 50,
            "size": 9999,
            "pushed_at": "2026-11-01T00:00:00Z",
            "fork": True,
            "archived": False,
        },
    ]


def _sample_events() -> list[dict]:
    return [
        {
            "type": "PushEvent",
            "created_at": "2026-11-29T06:15:00Z",
            "repo": {"name": "sryte/padikkam"},
            "payload": {
                "size": 3,
                "commits": [
                    {"message": "feat(mock): refine physics weightage"},
                    {"message": "chore: update question bank"},
                    {"message": "fix: offline cache lookup"},
                ],
            },
        },
        {
            "type": "PushEvent",
            "created_at": "2026-11-27T14:20:00Z",
            "repo": {"name": "sryte/esp32-telemetry-node"},
            "payload": {"size": 2, "commits": [{"message": "tune sleep duty cycle"}]},
        },
        {
            "type": "CreateEvent",
            "created_at": "2026-11-25T10:00:00Z",
            "repo": {"name": "sryte/zenith"},
            "payload": {"ref_type": "branch"},
        },
    ]


class TestSecurityBoundaries(unittest.TestCase):
    def test_validate_username_accepts_valid_github_handles(self) -> None:
        self.assertEqual(gt.validate_username("sryte"), "sryte")
        self.assertEqual(gt.validate_username("rithin-v9"), "rithin-v9")
        self.assertEqual(gt.validate_username("a"), "a")

    def test_validate_username_rejects_injection_and_malformed_handles(self) -> None:
        bad_handles = [
            "",
            "../etc/passwd",
            "sryte?tab=repos",
            "sryte#frag",
            "-leading",
            "trailing-",
            "two--hyphens",
            "bad user",
            "a" * 40,
        ]
        for handle in bad_handles:
            with self.subTest(handle=handle):
                with self.assertRaises(ValueError):
                    gt.validate_username(handle)

    def test_assert_safe_github_url_blocks_ssrf_and_insecure_schemes(self) -> None:
        self.assertEqual(
            gt.assert_safe_github_url("https://api.github.com/users/sryte"),
            "https://api.github.com/users/sryte",
        )
        unsafe_urls = [
            "http://api.github.com/users/sryte",
            "https://evil.example.com/users/sryte",
            "https://169.254.169.254/latest/meta-data",
            "https://127.0.0.1/users/sryte",
            "https://user:pass@api.github.com/users/sryte",
            "file:///etc/passwd",
        ]
        for url in unsafe_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    gt.assert_safe_github_url(url)

    def test_xml_text_truncates_before_escaping_so_entities_never_split(self) -> None:
        raw = "Alpha & Beta <script> \"quote\" 'single'"
        escaped = gt.xml_text(raw, max_len=12)
        self.assertFalse(escaped.endswith("&am"))
        self.assertFalse(escaped.endswith("&"))
        wrapped = ET.fromstring(f"<svg xmlns='http://www.w3.org/2000/svg'><text>{escaped}</text></svg>")
        self.assertIsNotNone(wrapped.find("{http://www.w3.org/2000/svg}text"))

    def test_sanitize_text_strips_control_and_bidi_characters(self) -> None:
        dirty = "padikkam\x00\x1b[31m\u202e\n\t  demo"
        clean = gt.sanitize_text(dirty, max_len=64)
        self.assertNotIn("\x00", clean)
        self.assertNotIn("\x1b", clean)
        self.assertNotIn("\u202e", clean)
        self.assertNotIn("\n", clean)


class TestXmlXssEscaping(unittest.TestCase):
    def test_malicious_repo_and_commit_strings_are_safely_escaped_in_all_svgs(self) -> None:
        repos = [
            {
                "name": 'evil<script>alert("xss")</script>',
                "full_name": "sryte/evil<script>",
                "description": "O'Reilly & Co ]]> <image href='https://evil.test/x'/>",
                "language": "Python<svg onload=alert(1)>",
                "stargazers_count": 3,
                "forks_count": 1,
                "size": 100,
                "pushed_at": "2026-11-29T09:00:00Z",
                "fork": False,
                "archived": False,
            }
        ]
        events = [
            {
                "type": "PushEvent",
                "created_at": "2026-11-29T09:30:00Z",
                "repo": {"name": 'sryte/bad"repo&<tag>'},
                "payload": {"size": 1, "commits": [{"message": "<script>steal()</script>"}]},
            }
        ]
        snapshot = gt.normalize_github_payload(
            "sryte",
            _sample_user(public_repos=1),
            repos,
            events,
            now_utc=FIXED_NOW,
            run_id="xss-test",
        )
        for theme in ("dark", "light"):
            tel_svg = gt.build_telemetry_svg(snapshot, theme)
            pulse_svg = gt.build_pulse_svg(snapshot, theme)
            for name, svg in (("telemetry", tel_svg), ("pulse", pulse_svg)):
                with self.subTest(theme=theme, svg=name):
                    self.assertNotIn("<script>", svg)
                    self.assertNotIn("onload=", svg)
                    self.assertNotIn("<image", svg)
                    root = ET.fromstring(svg)
                    self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")


class TestPrivateAndFallbackRepos(unittest.TestCase):
    def test_missing_private_featured_repos_keep_curated_metadata(self) -> None:
        public_only_repos = [r for r in _sample_repos() if r["name"] in {"padikkam", "zenith"}]
        featured_probe = {
            "lockin": (404, None),
            "obsidian": (404, None),
        }
        snapshot = gt.normalize_github_payload(
            "sryte",
            _sample_user(public_repos=2),
            public_only_repos,
            _sample_events(),
            featured_probe=featured_probe,
            now_utc=FIXED_NOW,
            run_id="priv-test",
        )
        self.assertEqual(snapshot.public_repos_count, 2)
        self.assertEqual(snapshot.featured_public_count, 2)
        self.assertEqual(snapshot.featured_private_count, 2)

        by_name = {repo["name"]: repo for repo in snapshot.featured_repos}
        self.assertEqual(by_name["lockin"]["visibility"], "private_curated")
        self.assertIn("attendance", by_name["lockin"]["description"].lower())
        self.assertEqual(by_name["obsidian"]["visibility"], "private_curated")
        self.assertEqual(by_name["obsidian"]["description"], gt.FEATURED_REPOS["obsidian"]["description"])
        self.assertEqual(by_name["padikkam"]["visibility"], "public")
        self.assertEqual(by_name["padikkam"]["stars"], 24)

    def test_blank_api_description_never_overwrites_curated_description(self) -> None:
        repos = [
            {
                "name": "padikkam",
                "full_name": "sryte/padikkam",
                "description": "   ",
                "language": None,
                "stargazers_count": 12,
                "forks_count": 2,
                "size": 500,
                "pushed_at": "2026-11-28T10:00:00Z",
                "fork": False,
                "archived": False,
            }
        ]
        snapshot = gt.normalize_github_payload(
            "sryte",
            _sample_user(public_repos=1),
            repos,
            [],
            now_utc=FIXED_NOW,
            run_id="blank-desc-test",
        )
        by_name = {repo["name"]: repo for repo in snapshot.featured_repos}
        self.assertEqual(
            by_name["padikkam"]["description"],
            gt.FEATURED_REPOS["padikkam"]["description"],
        )
        self.assertEqual(by_name["padikkam"]["language"], "Dart")
        self.assertEqual(by_name["padikkam"]["stars"], 12)


class TestEdgeCases(unittest.TestCase):
    def test_zero_repos_and_zero_events_render_valid_svgs_without_division_by_zero(self) -> None:
        snapshot = gt.normalize_github_payload(
            "sryte",
            {"login": "sryte", "public_repos": 0},
            [],
            [],
            now_utc=FIXED_NOW,
            run_id="zero-test",
        )
        self.assertEqual(snapshot.public_repos_count, 0)
        self.assertEqual(snapshot.total_stars, 0)
        self.assertEqual(snapshot.total_forks, 0)
        self.assertEqual(snapshot.languages, [])
        self.assertEqual(snapshot.total_events_window, 0)
        self.assertEqual(snapshot.latest_activity_age, "IDLE")

        for theme in ("dark", "light"):
            tel_svg = gt.build_telemetry_svg(snapshot, theme)
            pulse_svg = gt.build_pulse_svg(snapshot, theme)
            self.assertNotIn("NaN", tel_svg)
            self.assertNotIn("NaN", pulse_svg)
            self.assertNotIn("Infinity", pulse_svg)
            self.assertIn("NO PUBLIC REPOS", tel_svg)
            self.assertIn("STANDBY", pulse_svg)
            ET.fromstring(tel_svg)
            ET.fromstring(pulse_svg)

    def test_malformed_api_items_and_negative_numbers_are_safely_clamped(self) -> None:
        repos = [
            "not-a-dict",
            None,
            {
                "name": "weird-repo",
                "stargazers_count": -42,
                "forks_count": "not-an-int",
                "size": -10,
                "pushed_at": "invalid-date",
                "language": None,
                "fork": False,
            },
        ]
        events = [
            "broken",
            {"type": None, "created_at": "not-iso", "repo": "bad"},
        ]
        snapshot = gt.normalize_github_payload(
            "sryte",
            "not-a-dict",
            repos,
            events,
            now_utc=FIXED_NOW,
            run_id="malformed-test",
        )
        self.assertEqual(snapshot.public_repos_count, 1)
        self.assertEqual(snapshot.total_stars, 0)
        self.assertEqual(snapshot.total_forks, 0)
        self.assertEqual(snapshot.total_events_window, 0)


class TestMetricsMath(unittest.TestCase):
    def test_ist_window_classification_across_24h_cycle(self) -> None:
        cases = [
            (datetime(2026, 11, 29, 0, 0, tzinfo=timezone.utc), "05:30 IST", "MORNING"),
            (datetime(2026, 11, 29, 6, 0, tzinfo=timezone.utc), "11:30 IST", "MORNING"),
            (datetime(2026, 11, 29, 10, 57, tzinfo=timezone.utc), "16:27 IST", "AFTERNOON"),
            (datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc), "17:30 IST", "EVENING"),
            (datetime(2026, 11, 29, 18, 0, tzinfo=timezone.utc), "23:30 IST", "NIGHT"),
        ]
        for utc_dt, expected_time, expected_window in cases:
            with self.subTest(utc_dt=utc_dt.isoformat()):
                ist_str, window = gt.classify_ist_window(utc_dt)
                self.assertEqual(ist_str, expected_time)
                self.assertEqual(window, expected_window)

    def test_forks_are_excluded_from_star_sum_and_language_mix(self) -> None:
        snapshot = gt.normalize_github_payload(
            "sryte",
            _sample_user(public_repos=4),
            _sample_repos(),
            _sample_events(),
            now_utc=FIXED_NOW,
            run_id="math-test",
        )
        self.assertEqual(snapshot.total_stars, 39)
        self.assertEqual(snapshot.total_forks, 8)
        lang_names = [entry["name"] for entry in snapshot.languages]
        self.assertNotIn("Rust", lang_names)
        self.assertEqual(lang_names[0], "Dart")
        total_pct = sum(entry["percent"] for entry in snapshot.languages)
        self.assertAlmostEqual(total_pct, 100.0, delta=0.5)


class TestSvgRendering(unittest.TestCase):
    def test_both_themes_render_distinct_palettes_and_valid_svg_xml(self) -> None:
        snapshot = gt.normalize_github_payload(
            "sryte",
            _sample_user(),
            _sample_repos(),
            _sample_events(),
            now_utc=FIXED_NOW,
            run_id="svg-theme-test",
        )
        tel_dark = gt.build_telemetry_svg(snapshot, "dark")
        tel_light = gt.build_telemetry_svg(snapshot, "light")
        pulse_dark = gt.build_pulse_svg(snapshot, "dark")
        pulse_light = gt.build_pulse_svg(snapshot, "light")

        self.assertIn("#09090B", tel_dark)
        self.assertIn("#FFFFFF", tel_light)
        self.assertIn("#09090B", pulse_dark)
        self.assertIn("#FFFFFF", pulse_light)

        for label, content in (
            ("telemetry-dark", tel_dark),
            ("telemetry-light", tel_light),
            ("pulse-dark", pulse_dark),
            ("pulse-light", pulse_light),
        ):
            with self.subTest(svg=label):
                root = ET.fromstring(content)
                self.assertEqual(root.attrib.get("role"), "img")
                self.assertTrue(root.attrib.get("viewBox", "").startswith("0 0 880 "))

    def test_invalid_theme_raises_value_error(self) -> None:
        snapshot = gt.normalize_github_payload(
            "sryte", _sample_user(), _sample_repos(), _sample_events(), now_utc=FIXED_NOW
        )
        with self.assertRaises(ValueError):
            gt.build_telemetry_svg(snapshot, "neon")
        with self.assertRaises(ValueError):
            gt.build_pulse_svg(snapshot, "sepia")


class TestGitHubClientAndObservability(unittest.TestCase):
    def test_client_sends_token_and_never_leaks_secret_on_error_or_logs(self) -> None:
        secret_token = "ghp_super_secret_token_value_12345"
        captured_headers: dict[str, str] = {}
        log_buf = io.StringIO()
        logger = gt.StructuredLogger(stream=log_buf, run_id="obs-test")

        class _FakeResponse:
            def __init__(self, status: int, body: bytes) -> None:
                self.status = status
                self._body = body

            def read(self, _amt: int = -1) -> bytes:
                return self._body

            def __enter__(self) -> "_FakeResponse":
                return self

            def __exit__(self, *args: object) -> None:
                return None

        def fake_opener(req, timeout: float = 10.0):  # noqa: ANN001
            for k, v in req.header_items():
                captured_headers[k.lower()] = v
            if req.full_url.endswith("/repos/sryte/lockin"):
                raise urllib.error.HTTPError(
                    req.full_url, 404, "Not Found", hdrs=None, fp=io.BytesIO(b'{"message":"Not Found"}')
                )
            return _FakeResponse(200, json.dumps(_sample_user()).encode("utf-8"))

        client = gt.GitHubClient(token=secret_token, logger=logger, opener=fake_opener)
        status_user, user_data = client.get_json("https://api.github.com/users/sryte")
        status_lockin, lockin_data = client.get_json("https://api.github.com/repos/sryte/lockin", allow_not_found=True)

        self.assertEqual(status_user, 200)
        self.assertEqual(user_data["login"], "sryte")
        self.assertEqual(status_lockin, 404)
        self.assertIsNone(lockin_data)
        self.assertEqual(captured_headers.get("authorization"), f"Bearer {secret_token}")
        self.assertNotIn(secret_token, log_buf.getvalue())

    def test_client_enforces_max_response_bytes(self) -> None:
        log_buf = io.StringIO()
        logger = gt.StructuredLogger(stream=log_buf, run_id="size-test")

        class _OversizedResponse:
            status = 200

            def read(self, amt: int = -1) -> bytes:
                return b"x" * (amt if amt > 0 else 1024)

            def __enter__(self) -> "_OversizedResponse":
                return self

            def __exit__(self, *args: object) -> None:
                return None

        client = gt.GitHubClient(logger=logger, opener=lambda _req, timeout=10: _OversizedResponse(), max_bytes=64)
        with self.assertRaises(ValueError):
            client.get_json("https://api.github.com/users/sryte")


class TestCliAndOfflineDeterminism(unittest.TestCase):
    def test_offline_cli_is_deterministic_and_writes_json_and_step_summary(self) -> None:
        script = SCRIPTS_DIR / "generate_telemetry.py"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out1 = tmp_path / "run1"
            out2 = tmp_path / "run2"
            summary_md = tmp_path / "step_summary.md"
            json_out = tmp_path / "telemetry-summary.json"

            env = dict(os.environ)
            env["GITHUB_STEP_SUMMARY"] = str(summary_md)
            env["GITHUB_TOKEN"] = "ghp_should_never_appear_anywhere"

            common_args = [
                sys.executable,
                str(script),
                "--offline",
                "--now",
                "2026-11-29T10:57:58Z",
                "--run-id",
                "deterministic-test",
            ]
            res1 = subprocess.run(
                [*common_args, "--out-dir", str(out1), "--json-out", str(json_out)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res1.returncode, 0, msg=res1.stderr)

            res2 = subprocess.run(
                [*common_args, "--out-dir", str(out2)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res2.returncode, 0, msg=res2.stderr)

            for fname in (
                "telemetry-dark.svg",
                "telemetry-light.svg",
                "pulse-dark.svg",
                "pulse-light.svg",
            ):
                b1 = (out1 / fname).read_text(encoding="utf-8")
                b2 = (out2 / fname).read_text(encoding="utf-8")
                self.assertEqual(b1, b2, msg=f"{fname} was not deterministic across offline runs")
                ET.fromstring(b1)

            summary_data = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(summary_data["username"], "sryte")
            self.assertEqual(summary_data["mode"], "offline")
            self.assertEqual(summary_data["sync_status"], "SNAPSHOT")
            self.assertEqual(len(summary_data["featured_repos"]), 4)
            self.assertNotIn("ghp_should_never_appear_anywhere", json_out.read_text(encoding="utf-8"))
            self.assertNotIn("ghp_should_never_appear_anywhere", res1.stderr)

            md_text = summary_md.read_text(encoding="utf-8")
            self.assertIn("sryte", md_text)
            self.assertIn("SNAPSHOT", md_text)
            self.assertIn("padikkam", md_text)

    def test_fixture_cli_runs_end_to_end(self) -> None:
        script = SCRIPTS_DIR / "generate_telemetry.py"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fixture_path = tmp_path / "fixture.json"
            out_dir = tmp_path / "assets"
            fixture_path.write_text(
                json.dumps(
                    {
                        "user": _sample_user(public_repos=3),
                        "repos": _sample_repos(),
                        "events": _sample_events(),
                    }
                ),
                encoding="utf-8",
            )
            res = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--fixture",
                    str(fixture_path),
                    "--out-dir",
                    str(out_dir),
                    "--now",
                    "2026-11-29T10:57:58Z",
                    "--run-id",
                    "fixture-test",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("39", (out_dir / "telemetry-dark.svg").read_text(encoding="utf-8"))
            self.assertIn("Dart", (out_dir / "pulse-light.svg").read_text(encoding="utf-8"))

    def test_standby_cli_renders_honest_pre_sync_placeholders(self) -> None:
        script = SCRIPTS_DIR / "generate_telemetry.py"
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "assets"
            res = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--standby",
                    "--out-dir",
                    str(out_dir),
                    "--now",
                    "2026-11-29T10:57:58Z",
                    "--run-id",
                    "standby-test",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            tel_dark = (out_dir / "telemetry-dark.svg").read_text(encoding="utf-8")
            pulse_dark = (out_dir / "pulse-dark.svg").read_text(encoding="utf-8")
            self.assertIn("AWAITING LIVE GITHUB ACTIONS TELEMETRY SYNC", tel_dark)
            self.assertIn("STANDBY · AWAITING SYNC", pulse_dark)


if __name__ == "__main__":
    unittest.main()
