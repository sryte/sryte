"""Tests for scripts/build_assets.py static monochrome SVG generator."""

from __future__ import annotations

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts import audit_profile as ap  # noqa: E402
from scripts import build_assets as ba  # noqa: E402


class TestBuildAssets(unittest.TestCase):
    def test_build_all_assets_produces_34_valid_wcag_compliant_svgs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "assets"
            paths = ba.build_all_assets(out)
            self.assertEqual(len(paths), 34)

            dark = {p.name.removesuffix("-dark.svg") for p in paths if p.name.endswith("-dark.svg")}
            light = {p.name.removesuffix("-light.svg") for p in paths if p.name.endswith("-light.svg")}
            self.assertEqual(dark, light)
            self.assertEqual(len(dark), 17)

            for svg_path in paths:
                ET.fromstring(svg_path.read_text(encoding="utf-8"))
                findings, _ = ap.audit_svg_file(
                    svg_path,
                    max_bytes=ap.DEFAULT_MAX_SVG_BYTES,
                    budget_bytes=16 * 1024,
                    rel_root=out,
                )
                errors_or_warnings = [f for f in findings if f.level in {"error", "warning"}]
                self.assertEqual(errors_or_warnings, [], msg=f"{svg_path.name}: {errors_or_warnings}")

    def test_hero_wordmark_does_not_rely_on_gradient_mask_that_clips_in_rasterizers(self) -> None:
        for theme in ("dark", "light"):
            svg = ba.build_hero_svg(theme)
            self.assertIn(">sryte</text>", svg)
            self.assertNotIn("<mask ", svg)
            self.assertNotIn("<animate ", svg)


if __name__ == "__main__":
    unittest.main()
