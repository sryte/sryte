#!/usr/bin/env python3
"""Generate all static dark/light monochrome SVG assets for the sryte GitHub profile.

Synthesizes:
- Concept 1: Living Blueprint Hero, 3-axis gyroscope + ESP32 die core, and bespoke
  animated miniature schematics inside all 4 repository cards.
- Concept 3: Editorial identity grounding (Rithin V Suneesh), active-voice zero-fluff
  card copy, hairline section eyebrows, and clickable footer navigation pills.
- Concept 4: Split-pane ttyUSB0 terminal + L0->L3 signal bus, 2x5 QFN pinout matrix
  with vector glyphs for all 10 technologies, oscilloscope snake arena bezel, and
  Kochi coordinates + ITU Morse (SRYTE) signature divider.
- Concept 5: Borderless 434px card geometry, WCAG 2.1 AA+ calibrated contrast tokens,
  <title>/<desc>/role="img" accessibility, pure CSS motion (zero SMIL), and universal
  @media (prefers-reduced-motion: reduce) overrides.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import xml.etree.ElementTree as ET


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT_DIR / "assets"

SANS_FONT = "-apple-system, BlinkMacSystemFont, 'Inter', 'SF Pro Display', 'Segoe UI', Helvetica, Arial, sans-serif"
MONO_FONT = "ui-monospace, 'SFMono-Regular', 'JetBrains Mono', Menlo, Consolas, monospace"

REDUCED_MOTION_CSS = (
    "@media (prefers-reduced-motion: reduce) { "
    "*, *::before, *::after { animation: none !important; transition: none !important; } "
    "}"
)

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#09090B",
        "surface": "#0D0D10",
        "well": "#111116",
        "pill_bg": "#141418",
        "border": "#22222A",
        "border_strong": "#363644",
        "grid": "#17171E",
        "dot": "#262630",
        "text_primary": "#FAFAFA",
        "text_secondary": "#C4C4CC",
        "text_muted": "#92929C",
        "accent": "#FAFAFA",
        "beam": "#E4E4E7",
        "track": "#1C1C22",
        "bar_muted": "#525263",
        "pin_lead": "#464655",
        "spot": "#FFFFFF",
        "spot_peak": "0.08",
        "spot_mid": "0.022",
        "sheen_mid": "#92929C",
    },
    "light": {
        "canvas": "#FFFFFF",
        "surface": "#FAFAFA",
        "well": "#F4F4F7",
        "pill_bg": "#F1F1F4",
        "border": "#E2E2E8",
        "border_strong": "#B4B4C0",
        "grid": "#EFEFF4",
        "dot": "#D6D6E0",
        "text_primary": "#09090B",
        "text_secondary": "#3F3F46",
        "text_muted": "#595962",
        "accent": "#09090B",
        "beam": "#18181B",
        "track": "#E4E4E9",
        "bar_muted": "#A1A1AA",
        "pin_lead": "#A1A1AA",
        "spot": "#09090B",
        "spot_peak": "0.045",
        "spot_mid": "0.015",
        "sheen_mid": "#595962",
    },
}


def qfn_pins_group(pin_color: str, half: float, span: int = 3) -> str:
    """Return top/bottom/left/right QFN package lead lines around (0, 0)."""
    offsets = [-(span * 2), 0, span * 2]
    if span == 4:
        offsets = [-9, -3, 3, 9]
    lines: list[str] = []
    outer = half + 3.5
    for off in offsets:
        lines.append(f'<line x1="{off}" y1="{-half}" x2="{off}" y2="{-outer}" stroke="{pin_color}" stroke-width="1.1"/>')
        lines.append(f'<line x1="{off}" y1="{half}" x2="{off}" y2="{outer}" stroke="{pin_color}" stroke-width="1.1"/>')
        lines.append(f'<line x1="{-half}" y1="{off}" x2="{-outer}" y2="{off}" stroke="{pin_color}" stroke-width="1.1"/>')
        lines.append(f'<line x1="{half}" y1="{off}" x2="{outer}" y2="{off}" stroke="{pin_color}" stroke-width="1.1"/>')
    return "\n        ".join(lines)


def build_hero_svg(theme_name: str) -> str:
    """Build the 880x292 Living Blueprint hero banner with CSS-only motion."""
    t = THEMES[theme_name]
    ticks_a: list[str] = []
    for i in range(24):
        ang = math.radians(i * 15)
        r_in = 80 if i % 6 == 0 else 80.5
        r_out = 88 if i % 6 == 0 else 83.5
        stroke = t["pin_lead"] if i % 6 == 0 else t["border"]
        sw = "1.1" if i % 6 == 0 else "0.7"
        x1, y1 = r_in * math.cos(ang), r_in * math.sin(ang)
        x2, y2 = r_out * math.cos(ang), r_out * math.sin(ang)
        ticks_a.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>'
        )
    dial_ticks = "\n      ".join(ticks_a)

    return f"""<svg width="880" height="292" viewBox="0 0 880 292" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Rithin V Suneesh — sryte: software, systems and hardware">
  <title>sryte — Rithin V Suneesh | software, systems &amp; hardware</title>
  <desc>Living Blueprint monochrome header featuring Rithin V Suneesh (sryte) in Kochi, India, domain chips (Flutter, Python, C/C++, ESP32), oscilloscope PCB traces, and a 3-axis kinetic gyroscope surrounding an ESP32 silicon die.</desc>
  <defs>
    <pattern id="grid-{theme_name}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{t['grid']}" stroke-width="0.75"/>
    </pattern>
    <pattern id="dots-{theme_name}" width="16" height="16" patternUnits="userSpaceOnUse">
      <circle cx="8" cy="8" r="0.65" fill="{t['dot']}"/>
    </pattern>
    <pattern id="rulerTop-{theme_name}" x="208" y="12" width="64" height="6" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="6" stroke="{t['pin_lead']}" stroke-width="0.8"/>
      <line x1="16" y1="0" x2="16" y2="3" stroke="{t['border']}" stroke-width="0.8"/>
      <line x1="32" y1="0" x2="32" y2="3" stroke="{t['border']}" stroke-width="0.8"/>
      <line x1="48" y1="0" x2="48" y2="3" stroke="{t['border']}" stroke-width="0.8"/>
    </pattern>
    <pattern id="rulerBot-{theme_name}" x="208" y="274" width="64" height="6" patternUnits="userSpaceOnUse">
      <line x1="0" y1="6" x2="0" y2="0" stroke="{t['pin_lead']}" stroke-width="0.8"/>
      <line x1="16" y1="6" x2="16" y2="3" stroke="{t['border']}" stroke-width="0.8"/>
      <line x1="32" y1="6" x2="32" y2="3" stroke="{t['border']}" stroke-width="0.8"/>
      <line x1="48" y1="6" x2="48" y2="3" stroke="{t['border']}" stroke-width="0.8"/>
    </pattern>
    <radialGradient id="spot-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['spot']}" stop-opacity="{t['spot_peak']}"/>
      <stop offset="60%" stop-color="{t['spot']}" stop-opacity="{t['spot_mid']}"/>
      <stop offset="100%" stop-color="{t['spot']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="edgeBeam-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['beam']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['beam']}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{t['beam']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="orbitGrad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['beam']}" stop-opacity="0.6"/>
      <stop offset="50%" stop-color="{t['text_muted']}" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="{t['beam']}" stop-opacity="0.45"/>
    </linearGradient>
    <clipPath id="heroClip-{theme_name}">
      <rect x="1" y="1" width="878" height="290" rx="18"/>
    </clipPath>
    <style>
      .sans {{ font-family: {SANS_FONT}; }}
      .mono {{ font-family: {MONO_FONT}; }}
      .beam-top {{ animation: slideBeam 7s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      .beam-bot {{ animation: slideBeamRev 9s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      .spot-drift {{ animation: drift 12s ease-in-out infinite; }}
      .spin-a {{ animation: spinCW 26s linear infinite; }}
      .spin-b {{ animation: spinCCW 19s linear infinite; }}
      .spin-c {{ animation: spinCW 36s linear infinite; }}
      .trace-1 {{ stroke-dasharray: 54 320; animation: traceFlow 5.4s linear infinite; }}
      .trace-2 {{ stroke-dasharray: 42 260; animation: traceFlowRev 6.8s linear infinite; }}
      .bus-trace {{ stroke-dasharray: 18 110; animation: busFlow 3.4s linear infinite; }}
      .osc-wave {{ stroke-dasharray: 28 84; animation: oscSweep 3.2s linear infinite; }}
      .wordmark-glow {{ animation: wordmarkPulse 6s ease-in-out infinite; }}
      .breathe {{ animation: breathe 3.6s ease-in-out infinite; }}
      .ping {{ animation: pingRing 3.6s ease-out infinite; }}
      @keyframes slideBeam {{
        0% {{ transform: translateX(-260px); opacity: 0; }}
        15%, 85% {{ opacity: 1; }}
        100% {{ transform: translateX(920px); opacity: 0; }}
      }}
      @keyframes slideBeamRev {{
        0% {{ transform: translateX(920px); opacity: 0; }}
        15%, 85% {{ opacity: 0.7; }}
        100% {{ transform: translateX(-260px); opacity: 0; }}
      }}
      @keyframes drift {{
        0%, 100% {{ transform: translate(0px, 0px); }}
        50% {{ transform: translate(42px, -16px); }}
      }}
      @keyframes spinCW {{
        from {{ transform: rotate(0deg); }}
        to {{ transform: rotate(360deg); }}
      }}
      @keyframes spinCCW {{
        from {{ transform: rotate(360deg); }}
        to {{ transform: rotate(0deg); }}
      }}
      @keyframes traceFlow {{
        from {{ stroke-dashoffset: 374; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes traceFlowRev {{
        from {{ stroke-dashoffset: 0; }}
        to {{ stroke-dashoffset: 302; }}
      }}
      @keyframes busFlow {{
        from {{ stroke-dashoffset: 128; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes oscSweep {{
        from {{ stroke-dashoffset: 112; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes wordmarkPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.84; }}
      }}
      @keyframes breathe {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes pingRing {{
        0% {{ transform: scale(0.8); opacity: 0.7; }}
        80%, 100% {{ transform: scale(2.4); opacity: 0; }}
      }}
      {REDUCED_MOTION_CSS}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="291" rx="18" fill="{t['canvas']}" stroke="{t['border']}"/>

  <g clip-path="url(#heroClip-{theme_name})">
    <rect x="0" y="0" width="880" height="292" fill="url(#grid-{theme_name})" opacity="0.72"/>
    <rect x="0" y="0" width="880" height="292" fill="url(#dots-{theme_name})" opacity="0.55"/>

    <ellipse cx="260" cy="128" rx="340" ry="185" fill="url(#spot-{theme_name})" class="spot-drift"/>
    <ellipse cx="692" cy="148" rx="220" ry="160" fill="url(#spot-{theme_name})"/>

    <!-- Top & bottom specular edge glints -->
    <rect x="0" y="0.5" width="220" height="1.5" fill="url(#edgeBeam-{theme_name})" class="beam-top"/>
    <rect x="0" y="290" width="180" height="1.2" fill="url(#edgeBeam-{theme_name})" class="beam-bot"/>

    <!-- Corner drafting reticles & ruler scales -->
    <path d="M 16 24 V 16 H 24 M 856 16 H 864 V 24 M 16 268 V 276 H 24 M 856 276 H 864 V 268" stroke="{t['border_strong']}" stroke-width="1"/>
    <rect x="208" y="12" width="465" height="6" fill="url(#rulerTop-{theme_name})"/>
    <rect x="208" y="274" width="465" height="6" fill="url(#rulerBot-{theme_name})"/>

    <!-- Coordinate HUD Header -->
    <text x="832" y="42" text-anchor="end" fill="{t['text_muted']}" font-size="10" letter-spacing="1.6" class="mono">10.0°N 76.3°E  ·  KOCHI</text>

    <!-- PCB Bus Traces & Oscilloscope Pulse connecting typography to silicon core -->
    <path d="M 52 246 H 416 L 426 246 L 430 236 L 436 256 L 440 246 H 452 L 456 240 L 460 251 L 464 246 H 526 L 568 182 H 613" stroke="{t['border']}" stroke-width="0.9"/>
    <path d="M 52 246 H 416 L 426 246 L 430 236 L 436 256 L 440 246 H 452 L 456 240 L 460 251 L 464 246 H 526 L 568 182 H 613" stroke="{t['beam']}" stroke-width="1.2" stroke-linecap="round" class="bus-trace" opacity="0.85"/>
    <path d="M 416 246 L 426 246 L 430 236 L 436 256 L 440 246 H 452 L 456 240 L 460 251 L 464 246 H 478" stroke="{t['accent']}" stroke-width="1.2" stroke-linecap="round" class="osc-wave"/>
    <circle cx="526" cy="246" r="2.2" fill="{t['canvas']}" stroke="{t['border_strong']}" stroke-width="1"/>
    <circle cx="568" cy="182" r="2.2" fill="{t['canvas']}" stroke="{t['border_strong']}" stroke-width="1"/>

    <!-- Right-side 3-Axis Kinetic Gyroscope & ESP32 QFN Core -->
    <g transform="translate(692, 146)">
      <circle cx="0" cy="0" r="86" stroke="{t['border']}" stroke-width="0.9"/>
      {dial_ticks}
      <line x1="-98" y1="0" x2="-30" y2="0" stroke="{t['border']}" stroke-width="0.75" stroke-dasharray="2 4"/>
      <line x1="30" y1="0" x2="98" y2="0" stroke="{t['border']}" stroke-width="0.75" stroke-dasharray="2 4"/>
      <line x1="0" y1="-98" x2="0" y2="-30" stroke="{t['border']}" stroke-width="0.75" stroke-dasharray="2 4"/>
      <line x1="0" y1="30" x2="0" y2="98" stroke="{t['border']}" stroke-width="0.75" stroke-dasharray="2 4"/>

      <g class="spin-a">
        <g transform="rotate(-24)">
          <ellipse cx="0" cy="0" rx="88" ry="33" stroke="url(#orbitGrad-{theme_name})" stroke-width="1"/>
          <ellipse cx="0" cy="0" rx="88" ry="33" stroke="{t['beam']}" stroke-width="1.4" stroke-linecap="round" class="trace-1"/>
          <circle cx="88" cy="0" r="2.5" fill="{t['accent']}"/>
        </g>
      </g>
      <g class="spin-b">
        <g transform="rotate(34)">
          <ellipse cx="0" cy="0" rx="71" ry="26" stroke="url(#orbitGrad-{theme_name})" stroke-width="0.95"/>
          <ellipse cx="0" cy="0" rx="71" ry="26" stroke="{t['beam']}" stroke-width="1.3" stroke-linecap="round" class="trace-2"/>
          <circle cx="-71" cy="0" r="2.2" fill="{t['accent']}"/>
        </g>
      </g>
      <g class="spin-c">
        <circle cx="0" cy="0" r="48" stroke="{t['pin_lead']}" stroke-width="0.85" stroke-dasharray="2 6"/>
      </g>

      <circle cx="0" cy="0" r="23" stroke="{t['border_strong']}" stroke-width="0.8" class="ping"/>
      <g>
        {qfn_pins_group(t['pin_lead'], half=13, span=3)}
        <rect x="-13" y="-13" width="26" height="26" rx="4.5" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="1"/>
        <circle cx="-8" cy="-8" r="1.2" fill="{t['text_muted']}"/>
        <circle cx="0" cy="0" r="3.2" fill="{t['accent']}" class="breathe"/>
      </g>
    </g>

    <text x="832" y="266" text-anchor="end" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1.4" class="mono">SYS_CLK  //  NOMINAL</text>

    <!-- Left-side Identity & Domain Chips -->
    <g transform="translate(52, 0)">
      <g transform="translate(4, 38)">
        <circle cx="0" cy="0" r="3" fill="none" stroke="{t['accent']}" stroke-width="0.8" class="ping"/>
        <circle cx="0" cy="0" r="2.4" fill="{t['accent']}" class="breathe"/>
      </g>
      <text x="18" y="42" fill="{t['text_muted']}" font-size="10.5" letter-spacing="2" class="mono">RITHIN V SUNEESH  ·  SRYTE</text>

      <text x="-2" y="130" fill="{t['text_primary']}" font-size="74" font-weight="600" letter-spacing="-3.2" class="sans wordmark-glow">sryte</text>
      <text x="2" y="166" fill="{t['text_secondary']}" font-size="16" font-weight="400" letter-spacing="-0.1" class="sans">software, systems &amp; hardware.</text>

      <!-- Domain Micro-Chips -->
      <rect x="0" y="190" width="76" height="24" rx="6" fill="{t['pill_bg']}" stroke="{t['border_strong']}"/>
      <text x="38" y="205.5" text-anchor="middle" fill="{t['text_muted']}" font-size="10" letter-spacing="0.8" class="mono">FLUTTER</text>

      <rect x="84" y="190" width="70" height="24" rx="6" fill="{t['pill_bg']}" stroke="{t['border_strong']}"/>
      <text x="119" y="205.5" text-anchor="middle" fill="{t['text_muted']}" font-size="10" letter-spacing="0.8" class="mono">PYTHON</text>

      <rect x="162" y="190" width="74" height="24" rx="6" fill="{t['pill_bg']}" stroke="{t['border_strong']}"/>
      <text x="199" y="205.5" text-anchor="middle" fill="{t['text_muted']}" font-size="10" letter-spacing="0.8" class="mono">C / C++</text>

      <rect x="244" y="190" width="64" height="24" rx="6" fill="{t['pill_bg']}" stroke="{t['border_strong']}"/>
      <text x="276" y="205.5" text-anchor="middle" fill="{t['text_muted']}" font-size="10" letter-spacing="0.8" class="mono">ESP32</text>

      <text x="2" y="266" fill="{t['text_muted']}" font-size="10.5" letter-spacing="1.1" class="mono">kochi, in  ·  local-first engineering</text>
    </g>
  </g>
</svg>"""


def build_section_svg(key: str, left_label: str, right_label: str, theme_name: str) -> str:
    """Build an 880x32 hairline Swiss section eyebrow header."""
    from xml.sax.saxutils import escape as _xml_escape
    t = THEMES[theme_name]
    left_label = _xml_escape(left_label, {'"': '&quot;', "'": '&apos;'})
    right_label = _xml_escape(right_label, {'"': '&quot;', "'": '&apos;'})
    return f"""<svg width="880" height="32" viewBox="0 0 880 32" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{left_label}">
  <title>{left_label}</title>
  <desc>Section header for {left_label} ({right_label}).</desc>
  <defs>
    <style>
      .mono {{ font-family: {MONO_FONT}; }}
      {REDUCED_MOTION_CSS}
    </style>
  </defs>
  <rect x="0" y="9" width="2.5" height="10" rx="1.25" fill="{t['accent']}"/>
  <text x="12" y="18" fill="{t['text_secondary']}" font-size="10.5" letter-spacing="1.8" class="mono">{left_label}</text>
  <text x="880" y="18" text-anchor="end" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1.2" class="mono">{right_label}</text>
  <line x1="0" y1="29" x2="880" y2="29" stroke="{t['border']}" stroke-width="0.8"/>
</svg>"""


def build_project_card_svg(slug: str, theme_name: str) -> str:
    """Build 434x192 borderless Bento project card with bespoke animated schematic bay."""
    t = THEMES[theme_name]
    specs = {
        "padikkam": {
            "title": "padikkam",
            "desc_title": "padikkam — Free KEAM exam prep app",
            "desc_full": "Project card for padikkam showing an animated OMR exam sheet syncing offline JSON banks into Isar.",
            "pill": "OPEN SOURCE",
            "pill_w": 94.0,
            "lines": (
                "Free KEAM exam prep app",
                "storing offline PYQs for",
                "students without coaching.",
            ),
            "stack": "FLUTTER · ISAR · JSON",
            "delay": "0s",
            "bay_label": "ISAR // OFFLINE",
            "icon": f"""
              <rect x="7" y="8" width="14" height="2.2" rx="1.1" fill="{t['accent']}" class="pulse-soft"/>
              <rect x="7" y="13" width="10" height="2.2" rx="1.1" fill="{t['bar_muted']}"/>
              <rect x="7" y="18" width="12" height="2.2" rx="1.1" fill="{t['bar_muted']}"/>""",
            "extra_css": """
              .omr-1 { animation: omrPulse 3.6s ease-in-out 0s infinite; }
              .omr-2 { animation: omrPulse 3.6s ease-in-out 1.2s infinite; }
              .omr-3 { animation: omrPulse 3.6s ease-in-out 2.4s infinite; }
              .pkt-slide { animation: pktSlide 2.6s ease-in-out infinite; }
              @keyframes omrPulse { 0%, 100% { opacity: 0.28; } 35%, 55% { opacity: 1; } }
              @keyframes pktSlide { 0%, 100% { transform: translateX(-14px); opacity: 0.25; } 50% { transform: translateX(14px); opacity: 1; } }""",
            "bay_body": f"""
              <rect x="10" y="26" width="38" height="48" rx="4" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="0.9"/>
              <circle cx="17" cy="36" r="2.2" fill="{t['accent']}" class="omr-1"/>
              <rect x="23" y="34.8" width="18" height="2.4" rx="1.2" fill="{t['bar_muted']}"/>
              <circle cx="17" cy="46" r="2.2" fill="{t['accent']}" class="omr-2"/>
              <rect x="23" y="44.8" width="14" height="2.4" rx="1.2" fill="{t['bar_muted']}"/>
              <circle cx="17" cy="56" r="2.2" fill="{t['accent']}" class="omr-3"/>
              <rect x="23" y="54.8" width="16" height="2.4" rx="1.2" fill="{t['bar_muted']}"/>
              <rect x="14" y="65" width="30" height="2.5" rx="1.2" fill="{t['border_strong']}"/>
              <rect x="14" y="65" width="22" height="2.5" rx="1.2" fill="{t['accent']}" class="pulse-soft"/>
              <path d="M 50 50 H 86" stroke="{t['border_strong']}" stroke-width="0.9"/>
              <path d="M 50 50 H 86" stroke="{t['accent']}" stroke-width="1.4" stroke-linecap="round" class="dash-flow"/>
              <circle cx="68" cy="50" r="2" fill="{t['accent']}" class="pkt-slide"/>
              <rect x="88" y="29" width="44" height="42" rx="5" fill="{t['surface']}" stroke="{t['border_strong']}" stroke-width="0.9"/>
              <ellipse cx="110" cy="39" rx="11" ry="3.5" fill="{t['well']}" stroke="{t['accent']}" stroke-width="0.9"/>
              <path d="M 99 39 V 50 C 99 52 121 52 121 50 V 39" stroke="{t['border_strong']}" stroke-width="0.9" fill="none"/>
              <text x="110" y="64.5" text-anchor="middle" fill="{t['text_muted']}" font-size="8" letter-spacing="0.4" class="mono">{{JSON}}</text>""",
        },
        "lockin": {
            "title": "lockin",
            "desc_title": "lockin — Campus attendance &amp; internal marks tracker",
            "desc_full": "Project card for lockin showing an 82% attendance arc gauge with 75% threshold marker and shortfall projection bars.",
            "pill": "OPEN-SOURCING SOON",
            "pill_w": 138.0,
            "lines": (
                "Tracks campus attendance &amp;",
                "internal marks with shortfall",
                "projections &amp; HOD exports.",
            ),
            "stack": "FLUTTER · SUPABASE · HIVE",
            "delay": "1.6s",
            "bay_label": "PROJ // 75% GATE",
            "icon": f"""
              <rect x="7" y="15" width="3" height="6" rx="1" fill="{t['bar_muted']}"/>
              <rect x="12.5" y="11" width="3" height="10" rx="1" fill="{t['bar_muted']}"/>
              <rect x="18" y="7" width="3" height="14" rx="1" fill="{t['accent']}" class="pulse-soft"/>""",
            "extra_css": """
              .gauge-sweep { stroke-dasharray: 69 132; animation: gaugeSweep 4.2s ease-in-out infinite; }
              .bar-1 { animation: barPulse 4s ease-in-out 0s infinite; }
              .bar-2 { animation: barPulse 4s ease-in-out 0.6s infinite; }
              .bar-3 { animation: barPulse 4s ease-in-out 1.2s infinite; }
              .bar-4 { animation: barPulse 4s ease-in-out 1.8s infinite; }
              @keyframes gaugeSweep { 0%, 100% { stroke-dashoffset: 0; } 50% { stroke-dashoffset: -7; } }
              @keyframes barPulse { 0%, 100% { transform: scaleY(1); } 50% { transform: scaleY(0.82); } }""",
            "bay_body": f"""
              <!-- 240-deg Gauge centered at (39, 47) leaving clean room below for 75% MIN -->
              <g transform="translate(39, 47)">
                <circle cx="0" cy="0" r="18" stroke="{t['border_strong']}" stroke-width="2.8" stroke-dasharray="75.4 120" stroke-linecap="round" transform="rotate(150)"/>
                <circle cx="0" cy="0" r="18" stroke="{t['accent']}" stroke-width="2.8" stroke-linecap="round" transform="rotate(150)" class="gauge-sweep"/>
                <line x1="13.0" y1="-7.5" x2="19.5" y2="-11.3" stroke="{t['text_muted']}" stroke-width="1.3"/>
                <text x="0" y="3.5" text-anchor="middle" fill="{t['text_primary']}" font-size="9" font-weight="600" class="mono">82%</text>
                <text x="0" y="27" text-anchor="middle" fill="{t['text_muted']}" font-size="7" letter-spacing="0.5" class="mono">75% MIN</text>
              </g>
              <line x1="74" y1="44" x2="134" y2="44" stroke="{t['text_muted']}" stroke-width="0.9" stroke-dasharray="2.5 2.5"/>
              <line x1="74" y1="73" x2="134" y2="73" stroke="{t['border_strong']}" stroke-width="0.8"/>
              <g transform="translate(80, 73)"><rect x="0" y="-26" width="8" height="26" rx="1.5" fill="{t['bar_muted']}" class="bar-1"/></g>
              <g transform="translate(94, 73)"><rect x="0" y="-36" width="8" height="36" rx="1.5" fill="{t['accent']}" class="bar-2"/></g>
              <g transform="translate(108, 73)"><rect x="0" y="-32" width="8" height="32" rx="1.5" fill="{t['bar_muted']}" class="bar-3"/></g>
              <g transform="translate(122, 73)"><rect x="0" y="-42" width="8" height="42" rx="1.5" fill="{t['accent']}" class="bar-4"/></g>""",
        },
        "obsidian": {
            "title": "obsidian",
            "desc_title": "obsidian — Windows tray distraction blocker",
            "desc_full": "Project card for obsidian showing an animated guard radar sweep, lock core, and allow/block process enforcement channels.",
            "pill": "DESKTOP",
            "pill_w": 78.0,
            "lines": (
                "Windows tray blocker enforcing",
                "app whitelists, site blocks &amp;",
                "password/timer/schedule locks.",
            ),
            "stack": "PYTHON · NUITKA · PSUTIL",
            "delay": "3.2s",
            "bay_label": "GUARD // TRAY",
            "icon": f"""
              <circle cx="14" cy="14" r="6.5" stroke="{t['bar_muted']}" stroke-width="1.2"/>
              <circle cx="14" cy="14" r="6.5" stroke="{t['accent']}" stroke-width="1.3" stroke-linecap="round" class="dash-flow"/>
              <circle cx="14" cy="14" r="2" fill="{t['accent']}" class="pulse-soft"/>""",
            "extra_css": """
              .radar-spin { animation: radarSpin 4.4s linear infinite; }
              .block-ping { animation: blockPing 2.4s ease-out infinite; }
              @keyframes radarSpin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
              @keyframes blockPing { 0% { transform: scale(0.7); opacity: 0.9; } 100% { transform: scale(1.8); opacity: 0; } }""",
            "bay_body": f"""
              <g transform="translate(38, 52)">
                <circle cx="0" cy="0" r="24" stroke="{t['border_strong']}" stroke-width="0.9"/>
                <circle cx="0" cy="0" r="15" stroke="{t['border']}" stroke-width="0.8"/>
                <line x1="-24" y1="0" x2="24" y2="0" stroke="{t['border']}" stroke-width="0.7"/>
                <line x1="0" y1="-24" x2="0" y2="24" stroke="{t['border']}" stroke-width="0.7"/>
                <g class="radar-spin">
                  <path d="M 0 0 L 23.5 0 A 23.5 23.5 0 0 1 11.8 20.3 Z" fill="{t['accent']}" fill-opacity="0.16"/>
                  <line x1="0" y1="0" x2="23.5" y2="0" stroke="{t['accent']}" stroke-width="1.2"/>
                </g>
                <rect x="-6" y="-5" width="12" height="10" rx="2.5" fill="{t['surface']}" stroke="{t['accent']}" stroke-width="1.1"/>
                <circle cx="0" cy="0" r="1.8" fill="{t['accent']}"/>
              </g>
              <text x="74" y="40" fill="{t['text_muted']}" font-size="8" class="mono">ALLOW</text>
              <line x1="74" y1="45" x2="128" y2="45" stroke="{t['border_strong']}" stroke-width="0.9"/>
              <line x1="74" y1="45" x2="128" y2="45" stroke="{t['accent']}" stroke-width="1.3" stroke-linecap="round" class="dash-flow"/>
              <circle cx="131" cy="45" r="2.3" fill="{t['accent']}"/>
              <text x="74" y="61" fill="{t['text_muted']}" font-size="8" class="mono">BLOCK</text>
              <line x1="74" y1="67" x2="112" y2="67" stroke="{t['border_strong']}" stroke-width="0.9" stroke-dasharray="2.5 2.5"/>
              <line x1="114" y1="60" x2="114" y2="74" stroke="{t['accent']}" stroke-width="1.8" stroke-linecap="round"/>
              <g transform="translate(114, 67)"><circle cx="0" cy="0" r="4.5" stroke="{t['accent']}" stroke-width="0.9" class="block-ping"/></g>""",
        },
        "zenith": {
            "title": "zenith",
            "desc_title": "zenith — 3D browser helicopter flight game",
            "desc_full": "Project card for zenith showing a perspective WebGL wireframe horizon grid and hovering helicopter with spinning rotor.",
            "pill": "FIRST REPO",
            "pill_w": 86.0,
            "lines": (
                "3D browser helicopter flight",
                "game running directly on",
                "HTML5 Canvas &amp; WebGL.",
            ),
            "stack": "JAVASCRIPT · WEBGL",
            "delay": "4.8s",
            "bay_label": "WEBGL // 3D",
            "icon": f"""
              <path d="M7 18 L14 8 L21 18 Z" stroke="{t['accent']}" stroke-width="1.3" stroke-linejoin="round" fill="none" class="pulse-soft"/>
              <line x1="9" y1="20.5" x2="19" y2="20.5" stroke="{t['bar_muted']}" stroke-width="1"/>""",
            "extra_css": """
              .heli-hover { animation: heliHover 3.4s ease-in-out infinite; }
              .rotor-spin { animation: rotorSpin 0.45s linear infinite; }
              .scan-1 { animation: scanPulse 2.4s ease-in-out 0s infinite; }
              .scan-2 { animation: scanPulse 2.4s ease-in-out 0.6s infinite; }
              .scan-3 { animation: scanPulse 2.4s ease-in-out 1.2s infinite; }
              @keyframes heliHover { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-2.5px); } }
              @keyframes rotorSpin { 0%, 100% { transform: scaleX(1); } 50% { transform: scaleX(0.14); } }
              @keyframes scanPulse { 0%, 100% { opacity: 0.35; } 50% { opacity: 0.95; } }""",
            "bay_body": f"""
              <g>
                <line x1="8" y1="50" x2="136" y2="50" stroke="{t['border_strong']}" stroke-width="0.85"/>
                <line x1="48" y1="50" x2="14" y2="79" stroke="{t['border_strong']}" stroke-width="0.75"/>
                <line x1="60" y1="50" x2="42" y2="79" stroke="{t['border_strong']}" stroke-width="0.75"/>
                <line x1="72" y1="50" x2="72" y2="79" stroke="{t['border_strong']}" stroke-width="0.75"/>
                <line x1="84" y1="50" x2="102" y2="79" stroke="{t['border_strong']}" stroke-width="0.75"/>
                <line x1="96" y1="50" x2="130" y2="79" stroke="{t['border_strong']}" stroke-width="0.75"/>
                <line x1="36" y1="56" x2="108" y2="56" stroke="{t['border']}" stroke-width="0.75" class="scan-1"/>
                <line x1="25" y1="63" x2="119" y2="63" stroke="{t['border_strong']}" stroke-width="0.8" class="scan-2"/>
                <line x1="16" y1="71" x2="128" y2="71" stroke="{t['accent']}" stroke-width="0.9" class="scan-3"/>
              </g>
              <g class="heli-hover">
                <g transform="translate(72, 36)">
                  <path d="M -12 2 C -12 -3 -5 -6 4 -5 L 11 0 L 4 5 C -5 6 -12 5 -12 2 Z" fill="{t['surface']}" stroke="{t['accent']}" stroke-width="1.1"/>
                  <line x1="-12" y1="1" x2="-26" y2="-1" stroke="{t['accent']}" stroke-width="1.1"/>
                  <line x1="-26" y1="-4" x2="-26" y2="2" stroke="{t['bar_muted']}" stroke-width="1.2"/>
                  <line x1="-6" y1="5" x2="-8" y2="8" stroke="{t['bar_muted']}" stroke-width="0.9"/>
                  <line x1="4" y1="5" x2="6" y2="8" stroke="{t['bar_muted']}" stroke-width="0.9"/>
                  <line x1="-11" y1="8" x2="10" y2="8" stroke="{t['accent']}" stroke-width="1"/>
                  <line x1="0" y1="-5" x2="0" y2="-9" stroke="{t['accent']}" stroke-width="1"/>
                  <g transform="translate(0, -9)">
                    <g class="rotor-spin">
                      <line x1="-22" y1="0" x2="22" y2="0" stroke="{t['accent']}" stroke-width="1.4" stroke-linecap="round"/>
                      <circle cx="0" cy="0" r="1.6" fill="{t['accent']}"/>
                    </g>
                  </g>
                </g>
              </g>""",
        },
    }[slug]

    pill_x = 412.0 - specs["pill_w"]
    pill_cx = pill_x + specs["pill_w"] / 2.0
    l1, l2, l3 = specs["lines"]

    return f"""<svg width="434" height="192" viewBox="0 0 434 192" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{specs['desc_title']}">
  <title>{specs['desc_title']}</title>
  <desc>{specs['desc_full']}</desc>
  <defs>
    <linearGradient id="glint-{slug}-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['beam']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['beam']}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="{t['beam']}" stop-opacity="0"/>
    </linearGradient>
    <pattern id="bayDots-{slug}-{theme_name}" width="8" height="8" patternUnits="userSpaceOnUse">
      <circle cx="4" cy="4" r="0.55" fill="{t['dot']}"/>
    </pattern>
    <clipPath id="clip-{slug}-{theme_name}">
      <rect x="1" y="1" width="432" height="190" rx="14"/>
    </clipPath>
    <style>
      .sans {{ font-family: {SANS_FONT}; }}
      .mono {{ font-family: {MONO_FONT}; }}
      .glint {{ animation: cardGlint 7.5s cubic-bezier(0.4, 0, 0.2, 1) {specs['delay']} infinite; }}
      .pulse-soft {{ animation: pulseSoft 3.6s ease-in-out {specs['delay']} infinite; }}
      .dash-flow {{ stroke-dasharray: 16 40; animation: dashMove 3.8s linear infinite; }}
      @keyframes cardGlint {{
        0% {{ transform: translateX(-160px); opacity: 0; }}
        20%, 80% {{ opacity: 0.9; }}
        100% {{ transform: translateX(464px); opacity: 0; }}
      }}
      @keyframes pulseSoft {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes dashMove {{
        from {{ stroke-dashoffset: 56; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      {specs['extra_css']}
      {REDUCED_MOTION_CSS}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="433" height="191" rx="14" fill="{t['surface']}" stroke="{t['border']}"/>

  <g clip-path="url(#clip-{slug}-{theme_name})">
    <rect x="0" y="0.5" width="140" height="1.2" fill="url(#glint-{slug}-{theme_name})" class="glint"/>

    <g transform="translate(22, 20)">
      <rect x="0" y="0" width="28" height="28" rx="7" fill="{t['well']}" stroke="{t['border_strong']}" stroke-width="0.9"/>
      {specs['icon']}
    </g>

    <rect x="{pill_x:.1f}" y="22.5" width="{specs['pill_w']:.1f}" height="21" rx="10.5" fill="{t['pill_bg']}" stroke="{t['border']}"/>
    <text x="{pill_cx:.1f}" y="36" text-anchor="middle" fill="{t['text_muted']}" font-size="9" letter-spacing="0.9" class="mono">{specs['pill']}</text>

    <text x="60" y="39" fill="{t['text_primary']}" font-size="16.5" font-weight="600" letter-spacing="-0.3" class="sans">{specs['title']}</text>

    <text x="22" y="76" fill="{t['text_secondary']}" font-size="12.2" class="sans">{l1}</text>
    <text x="22" y="95" fill="{t['text_secondary']}" font-size="12.2" class="sans">{l2}</text>
    <text x="22" y="114" fill="{t['text_secondary']}" font-size="12.2" class="sans">{l3}</text>

    <g transform="translate(268, 58)">
      <rect x="0" y="0" width="144" height="84" rx="9" fill="{t['well']}" stroke="{t['border']}" stroke-width="0.85"/>
      <rect x="0" y="0" width="144" height="84" rx="9" fill="url(#bayDots-{slug}-{theme_name})" opacity="0.55"/>
      <circle cx="10" cy="11" r="1.8" fill="{t['accent']}" class="pulse-soft"/>
      <text x="16" y="13.5" fill="{t['text_muted']}" font-size="7.5" letter-spacing="0.8" class="mono">{specs['bay_label']}</text>
      <line x1="8" y1="20" x2="136" y2="20" stroke="{t['border']}" stroke-width="0.7"/>
      {specs['bay_body']}
    </g>

    <line x1="22" y1="156" x2="412" y2="156" stroke="{t['border']}" stroke-width="0.8"/>
    <text x="22" y="177" fill="{t['text_muted']}" font-size="10.5" letter-spacing="0.6" class="mono">{specs['stack']}</text>
    <text x="412" y="177" text-anchor="end" fill="{t['text_muted']}" font-size="11" class="mono">↗</text>
  </g>
</svg>"""


def build_terminal_svg(theme_name: str) -> str:
    """Build 880x308 split-pane animated terminal & L0->L3 bus with 100% static legibility."""
    t = THEMES[theme_name]

    cli_rows = [
        ("L0·SILICON", "ESP32 · Xtensa LX6 · C / C++ · UART", 99, 0.0),
        ("L1·NATIVE", "Python · Nuitka AOT · psutil · Win32", 129, 0.45),
        ("L2·MOBILE", "Flutter · Dart · Isar · Hive · Supabase", 159, 0.90),
        ("L3·RENDER", "JavaScript · HTML5 Canvas · WebGL", 189, 1.35),
        ("DEPLOYED", "padikkam · lockin · obsidian · zenith", 219, 1.80),
    ]
    rows_svg: list[str] = []
    for idx, (tag, val, y, delay) in enumerate(cli_rows, start=1):
        rows_svg.append(
            f'<g style="animation: rowScan 10s ease-in-out {delay:.2f}s infinite;" class="row-scan">'
            f'<rect x="26" y="{y}" width="98" height="16" rx="3.5" fill="{t["well"]}" stroke="{t["border"]}" stroke-width="0.8"/>'
            f'<text x="75" y="{y + 11}" text-anchor="middle" fill="{t["text_muted"]}" font-size="9.5" letter-spacing="0.6" class="mono">{tag}</text>'
            f'<text x="138" y="{y + 11}" fill="{t["text_primary"]}" font-size="11.2" letter-spacing="0.2" class="mono">{val}</text>'
            f"</g>"
        )

    bus_nodes = [
        ("L3", "RENDER", "WEBGL / JS", 92, 0.0),
        ("L2", "CLIENT", "FLUTTER", 134, 0.6),
        ("L1", "SYSTEM", "PY / NUITKA", 176, 1.2),
        ("L0", "SILICON", "ESP32 / C++", 218, 1.8),
    ]
    bus_svg: list[str] = []
    for lvl, name, tech, y, delay in bus_nodes:
        bus_svg.append(
            f'<circle cx="584" cy="{y}" r="3.5" fill="{t["canvas"]}" stroke="{t["border_strong"]}" stroke-width="1"/>'
            f'<circle cx="584" cy="{y}" r="1.6" fill="{t["accent"]}" style="animation: nodePulse 2.4s ease-in-out {delay:.1f}s infinite;" class="node-dot"/>'
            f'<line x1="587.5" y1="{y}" x2="600" y2="{y}" stroke="{t["border_strong"]}" stroke-width="1"/>'
            f'<rect x="600" y="{y - 14}" width="250" height="28" rx="6" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="0.9"/>'
            f'<text x="612" y="{y + 3.5}" fill="{t["text_muted"]}" font-size="9" letter-spacing="0.8" class="mono">{lvl}</text>'
            f'<text x="636" y="{y + 3.5}" fill="{t["text_primary"]}" font-size="10" font-weight="600" letter-spacing="0.8" class="mono">{name}</text>'
            f'<text x="838" y="{y + 3.5}" text-anchor="end" fill="{t["text_muted"]}" font-size="9" letter-spacing="0.5" class="mono">{tech}</text>'
        )

    return f"""<svg width="880" height="308" viewBox="0 0 880 308" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="sryte system architecture terminal">
  <title>sryte — ttyUSB0 System Architecture Terminal</title>
  <desc>Split-pane monochrome terminal showing stack layers from ESP32 silicon up to WebGL rendering alongside a live L0-to-L3 signal bus and 240MHz clock waveform.</desc>
  <defs>
    <clipPath id="termOuter-{theme_name}">
      <rect x="1" y="1" width="878" height="306" rx="14"/>
    </clipPath>
    <style>
      .mono {{ font-family: {MONO_FONT}; }}
      .sans {{ font-family: {SANS_FONT}; }}
      .idle-cursor {{ animation: blink 1.05s step-end infinite; }}
      .tx-led {{ animation: uartTx 1.4s step-end infinite; }}
      .rx-led {{ animation: uartRx 1.9s step-end infinite; }}
      .bus-up {{ stroke-dasharray: 14 112; animation: busUp 2.8s linear infinite; }}
      .clk-sweep {{ stroke-dasharray: 36 140; animation: clkSweep 2.6s linear infinite; }}
      .breathe {{ animation: breathe 3.4s ease-in-out infinite; }}
      @keyframes rowScan {{
        0%, 100% {{ opacity: 0.78; }}
        12%, 28% {{ opacity: 1; }}
      }}
      @keyframes blink {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      @keyframes uartTx {{
        0%, 20%, 45%, 70%, 100% {{ opacity: 0.25; }}
        10%, 30%, 60% {{ opacity: 1; }}
      }}
      @keyframes uartRx {{
        0%, 35%, 65%, 100% {{ opacity: 0.25; }}
        15%, 50%, 82% {{ opacity: 1; }}
      }}
      @keyframes busUp {{
        from {{ stroke-dashoffset: 0; }}
        to {{ stroke-dashoffset: 126; }}
      }}
      @keyframes clkSweep {{
        from {{ stroke-dashoffset: 176; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes nodePulse {{
        0%, 100% {{ opacity: 0.28; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes breathe {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.35; }}
      }}
      {REDUCED_MOTION_CSS}
      @media (prefers-reduced-motion: reduce) {{
        .row-scan, .node-dot {{ opacity: 1 !important; }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="307" rx="14" fill="{t['canvas']}" stroke="{t['border']}"/>

  <g clip-path="url(#termOuter-{theme_name})">
    <rect x="0" y="0" width="880" height="38" fill="{t['surface']}"/>
    <line x1="0" y1="38.5" x2="880" y2="38.5" stroke="{t['border']}" stroke-width="0.9"/>

    <circle cx="22" cy="19" r="4.2" fill="{t['border']}"/>
    <circle cx="36" cy="19" r="4.2" fill="{t['border_strong']}"/>
    <circle cx="50" cy="19" r="4.2" fill="{t['accent']}" class="breathe"/>
    <text x="440" y="22.5" text-anchor="middle" fill="{t['text_muted']}" font-size="10.5" letter-spacing="0.6" class="mono">sryte@kochi: ~/sys  —  zsh · ttyUSB0</text>

    <g transform="translate(716, 10.5)">
      <rect x="0" y="0" width="144" height="17" rx="8.5" fill="{t['pill_bg']}" stroke="{t['border']}" stroke-width="0.8"/>
      <rect x="10" y="6.5" width="4" height="4" rx="1" fill="{t['accent']}" class="tx-led"/>
      <text x="17" y="11.5" fill="{t['text_muted']}" font-size="7.8" letter-spacing="0.5" class="mono">TX</text>
      <rect x="33" y="6.5" width="4" height="4" rx="1" fill="{t['accent']}" class="rx-led"/>
      <text x="40" y="11.5" fill="{t['text_muted']}" font-size="7.8" letter-spacing="0.5" class="mono">RX</text>
      <line x1="58" y1="3.5" x2="58" y2="13.5" stroke="{t['border']}" stroke-width="0.8"/>
      <text x="65" y="11.5" fill="{t['text_secondary']}" font-size="7.8" letter-spacing="0.6" class="mono">115200 BAUD</text>
    </g>

    <!-- Left Pane: Always-Readable Annotated CLI Session -->
    <text x="26" y="76" fill="{t['text_muted']}" font-size="11.5" class="mono">~$</text>
    <text x="52" y="76" fill="{t['text_primary']}" font-size="11.5" font-weight="600" letter-spacing="0.2" class="mono">cat /etc/sryte.conf --layers</text>
    <line x1="26" y1="90" x2="528" y2="90" stroke="{t['border']}" stroke-width="0.8"/>
    {"".join(rows_svg)}

    <text x="26" y="272" fill="{t['text_muted']}" font-size="11.5" class="mono">~$</text>
    <text x="52" y="272" fill="{t['text_secondary']}" font-size="11" letter-spacing="0.4" class="mono">ready // local-first hardware &amp; apps</text>
    <rect x="302" y="260.5" width="7" height="14" rx="1" fill="{t['accent']}" class="idle-cursor"/>

    <line x1="548" y1="52" x2="548" y2="292" stroke="{t['border']}" stroke-width="0.9"/>

    <!-- Right Pane: Signal Bus & Bounded Clock Oscilloscope -->
    <text x="570" y="66" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1.4" class="mono">SIGNAL BUS // L0 → L3</text>
    <g>
      <line x1="584" y1="92" x2="584" y2="218" stroke="{t['border_strong']}" stroke-width="1.2"/>
      <line x1="584" y1="218" x2="584" y2="92" stroke="{t['accent']}" stroke-width="1.4" stroke-linecap="round" class="bus-up"/>
      {"".join(bus_svg)}
    </g>

    <!-- Bounded 240MHz Clock Oscilloscope Strip (fits strictly inside x=580..750) -->
    <g>
      <rect x="570" y="247" width="280" height="40" rx="8" fill="{t['well']}" stroke="{t['border']}" stroke-width="0.9"/>
      <g transform="translate(580, 250)">
        <line x1="0" y1="24" x2="170" y2="24" stroke="{t['border']}" stroke-width="0.6" stroke-dasharray="2 3"/>
        <path d="M0 24 H12 V11 H28 V24 H44 V16 H56 V24 H70 L76 8 L82 26 L88 18 H100 V11 H116 V24 H134 V13 H148 V24 H168" stroke="{t['border_strong']}" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <path d="M0 24 H12 V11 H28 V24 H44 V16 H56 V24 H70 L76 8 L82 26 L88 18 H100 V11 H116 V24 H134 V13 H148 V24 H168" stroke="{t['accent']}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" fill="none" class="clk-sweep"/>
      </g>
      <line x1="762" y1="254" x2="762" y2="280" stroke="{t['border']}" stroke-width="0.8"/>
      <text x="806" y="265" text-anchor="middle" fill="{t['text_primary']}" font-size="10" font-weight="600" letter-spacing="0.6" class="mono">240MHz</text>
      <text x="806" y="277" text-anchor="middle" fill="{t['text_muted']}" font-size="7.8" letter-spacing="1" class="mono">CLK SYNC</text>
    </g>
  </g>
</svg>"""


def build_stack_pinout_svg(theme_name: str) -> str:
    """Build 880x164 2x5 QFN Hardware Pinout Matrix using <use> pin leads for low byte size."""
    t = THEMES[theme_name]
    accent = t["accent"]
    muted = t["text_muted"]
    sub = t["bar_muted"]
    canvas = t["canvas"]

    modules = [
        ("P01", "FLUTTER", "UI ENGINE", f'<path d="M15.5 6.5 L8 14 L10.3 16.3 L20.1 6.5 Z" fill="{accent}"/><path d="M15.5 13.7 L11.5 17.7 L15.5 21.7 L20.1 21.7 L16.1 17.7 L20.1 13.7 Z" fill="{sub}"/>'),
        ("P02", "PYTHON", "SYSTEMS", f'<path d="M13.5 6.5 H11 C9.6 6.5 9 7.3 9 8.7 V11.5 H14 V12.5 H8.5 C7.3 12.5 6.5 13.3 6.5 14.7 V16.8 C6.5 18 7.3 18.8 8.5 18.8 H10 V16.2 C10 14.8 11 13.8 12.4 13.8 H15.8 C17 13.8 17.8 13 17.8 11.8 V8.7 C17.8 7.3 16.8 6.5 15.2 6.5 Z" fill="{accent}"/><path d="M14.5 21.5 H17 C18.4 21.5 19 20.7 19 19.3 V16.5 H14 V15.5 H19.5 C20.7 15.5 21.5 14.7 21.5 13.3 V11.2 C21.5 10 20.7 9.2 19.5 9.2 H18 V11.8 C18 13.2 17 14.2 15.6 14.2 H12.2 C11 14.2 10.2 15 10.2 16.2 V19.3 C10.2 20.7 11.2 21.5 12.8 21.5 Z" fill="{sub}"/><circle cx="11.2" cy="8.7" r="0.9" fill="{canvas}"/><circle cx="16.8" cy="19.3" r="0.9" fill="{canvas}"/>'),
        ("P03", "C / C++", "BARE METAL", f'<polygon points="14,5.8 21,9.9 21,18.1 14,22.2 7,18.1 7,9.9" stroke="{sub}" stroke-width="1.2" fill="none" stroke-linejoin="round"/><path d="M13.6 11.4 A3.2 3.2 0 1 0 13.6 16.6" stroke="{accent}" stroke-width="1.5" stroke-linecap="round" fill="none"/><path d="M14.7 14 H16.9 M15.8 12.9 V15.1 M17.7 14 H19.9 M18.8 12.9 V15.1" stroke="{accent}" stroke-width="1.05" stroke-linecap="round"/>'),
        ("P04", "ESP32", "MCU · WIFI", f'<path d="M9.5 9.2 A6.4 6.4 0 0 1 18.5 9.2" stroke="{accent}" stroke-width="1.25" stroke-linecap="round" fill="none"/><path d="M11.3 11.1 A3.9 3.9 0 0 1 16.7 11.1" stroke="{sub}" stroke-width="1.2" stroke-linecap="round" fill="none"/><rect x="9.5" y="13" width="9" height="8" rx="1.4" stroke="{accent}" stroke-width="1.25" fill="none"/><path d="M7.2 15.2 H9.5 M7.2 18.4 H9.5 M18.5 15.2 H20.8 M18.5 18.4 H20.8 M12.2 21 V23 M15.8 21 V23" stroke="{sub}" stroke-width="1.1" stroke-linecap="round"/>'),
        ("P05", "JAVASCRIPT", "RUNTIME", f'<rect x="6.8" y="6.8" width="14.4" height="14.4" rx="2.6" stroke="{sub}" stroke-width="1.2" fill="none"/><path d="M12.5 11.5 V16.2 C12.5 17.4 11.7 18 10.6 18 C9.9 18 9.4 17.7 9.1 17.3" stroke="{accent}" stroke-width="1.35" stroke-linecap="round" fill="none"/><path d="M18.3 12.3 C18 11.8 17.3 11.5 16.6 11.5 C15.6 11.5 14.9 12.1 14.9 12.9 C14.9 13.7 15.6 14.1 16.7 14.4 C17.8 14.7 18.5 15.1 18.5 16.1 C18.5 17.2 17.7 17.9 16.5 17.9 C15.6 17.9 14.9 17.5 14.5 16.9" stroke="{accent}" stroke-width="1.35" stroke-linecap="round" fill="none"/>'),
        ("P06", "WEBGL", "3D SHADERS", f'<polygon points="14,6 20.8,9.9 20.8,18.1 14,22 7.2,18.1 7.2,9.9" stroke="{accent}" stroke-width="1.25" fill="none" stroke-linejoin="round"/><path d="M7.2 9.9 L14 13.8 L20.8 9.9 M14 13.8 V22" stroke="{sub}" stroke-width="1.15" stroke-linejoin="round"/><circle cx="14" cy="13.8" r="1.4" fill="{accent}"/>'),
        ("P07", "SUPABASE", "PG · AUTH", f'<path d="M14.7 6.2 L8.3 14.8 H14 L13.3 21.8 L19.7 13.2 H14 Z" fill="{accent}"/><path d="M14.7 6.2 L8.3 14.8 H14 Z" fill="{muted}" opacity="0.55"/>'),
        ("P08", "NUITKA", "AOT BINARY", f'<polygon points="14,6 20.5,9.8 20.5,18.2 14,22 7.5,18.2 7.5,9.8" stroke="{sub}" stroke-width="1.15" fill="none" stroke-linejoin="round"/><path d="M10.4 11.5 L13.8 14 L10.4 16.5" stroke="{accent}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" fill="none"/><line x1="15" y1="16.5" x2="18.2" y2="16.5" stroke="{accent}" stroke-width="1.4" stroke-linecap="round"/>'),
        ("P09", "ISAR", "LOCAL DB", f'<ellipse cx="14" cy="9.2" rx="6" ry="2.2" stroke="{accent}" stroke-width="1.2" fill="none"/><path d="M8 9.2 V18.2 C8 19.4 10.7 20.4 14 20.4 C17.3 20.4 20 19.4 20 18.2 V9.2" stroke="{sub}" stroke-width="1.15" fill="none"/><path d="M8 13.7 C8 14.9 10.7 15.9 14 15.9 C17.3 15.9 20 14.9 20 13.7" stroke="{accent}" stroke-width="1.15" fill="none"/>'),
        ("P10", "HIVE", "KV STORE", f'<polygon points="14,6.4 17.2,8.2 17.2,11.8 14,13.6 10.8,11.8 10.8,8.2" stroke="{accent}" stroke-width="1.2" fill="none" stroke-linejoin="round"/><polygon points="10.4,12.6 13.6,14.4 13.6,18 10.4,19.8 7.2,18 7.2,14.4" stroke="{sub}" stroke-width="1.2" fill="none" stroke-linejoin="round"/><polygon points="17.6,12.6 20.8,14.4 20.8,18 17.6,19.8 14.4,18 14.4,14.4" stroke="{accent}" stroke-width="1.2" fill="none" stroke-linejoin="round"/>'),
    ]

    pin_def_rects = "".join(
        f'<rect x="{x}" y="-2.2" width="6" height="2.2" rx="0.6" fill="{t["pin_lead"]}"/>'
        f'<rect x="{x}" y="44" width="6" height="2.2" rx="0.6" fill="{t["pin_lead"]}"/>'
        for x in (22, 49, 76, 103, 130)
    )
    vias = "".join(
        f'<circle cx="{vx}" cy="68" r="2" fill="{t["surface"]}" stroke="{t["border_strong"]}" stroke-width="0.9"/>'
        f'<circle cx="{vx}" cy="126" r="2" fill="{t["surface"]}" stroke="{t["border_strong"]}" stroke-width="0.9"/>'
        for vx in (185, 355, 525, 695)
    )

    cards: list[str] = []
    for idx, (pin, name, sublabel, glyph) in enumerate(modules):
        col = idx % 5
        row = idx // 5
        tx = 21 + col * 170
        ty = 46 + row * 58
        delay = idx * 0.35
        cards.append(
            f'<g transform="translate({tx}, {ty})">'
            f'<use href="#qfn-chip-{theme_name}"/>'
            f'<g transform="translate(8, 8)">{glyph}</g>'
            f'<circle cx="127.5" cy="11" r="1.4" fill="{accent}" style="animation: pinScan 3.5s ease-in-out {delay:.2f}s infinite;" class="pin-led"/>'
            f'<text x="150" y="13.5" text-anchor="end" fill="{muted}" font-size="7.5" letter-spacing="0.5" class="mono">{pin}</text>'
            f'<text x="43" y="20" fill="{t["text_primary"]}" font-size="9.6" font-weight="600" letter-spacing="0.4" class="mono">{name}</text>'
            f'<text x="43" y="33.5" fill="{muted}" font-size="7.6" letter-spacing="0.5" class="mono">{sublabel}</text>'
            f'</g>'
        )

    return f"""<svg width="880" height="164" viewBox="0 0 880 164" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="hardware pinout and vector tech stack matrix">
  <title>sryte — Hardware Pinout Tech Stack Matrix</title>
  <desc>2x5 QFN module matrix P01 through P10 depicting Flutter, Python, C/C++, ESP32, JavaScript, WebGL, Supabase, Nuitka, Isar, and Hive along an active SPI bus.</desc>
  <defs>
    <clipPath id="stackClip-{theme_name}">
      <rect x="1" y="1" width="878" height="162" rx="14"/>
    </clipPath>
    <g id="qfn-chip-{theme_name}">
      {pin_def_rects}
      <rect x="0" y="0" width="158" height="44" rx="7" fill="{t['well']}" stroke="{t['border']}" stroke-width="0.9"/>
      <rect x="8" y="8" width="28" height="28" rx="5.5" fill="{t['canvas']}" stroke="{t['border']}" stroke-width="0.8"/>
    </g>
    <style>
      .mono {{ font-family: {MONO_FONT}; }}
      .bus-trace {{ stroke-dasharray: 42 260; animation: traceBus 6s linear infinite; }}
      .breathe {{ animation: breathe 3.4s ease-in-out infinite; }}
      @keyframes traceBus {{ from {{ stroke-dashoffset: 302; }} to {{ stroke-dashoffset: 0; }} }}
      @keyframes pinScan {{ 0%, 100% {{ opacity: 0.25; }} 25% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
      @keyframes breathe {{ 0%, 100% {{ opacity: 0.95; }} 50% {{ opacity: 0.35; }} }}
      {REDUCED_MOTION_CSS}
      @media (prefers-reduced-motion: reduce) {{ .pin-led {{ opacity: 0.85 !important; }} }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="163" rx="14" fill="{t['surface']}" stroke="{t['border']}"/>

  <g clip-path="url(#stackClip-{theme_name})">
    <circle cx="24" cy="18.5" r="2.2" fill="{accent}" class="breathe"/>
    <text x="34" y="21.5" fill="{muted}" font-size="9.5" letter-spacing="1.4" class="mono">SILICON &amp; STACK // HARDWARE PINOUT MATRIX</text>
    <text x="858" y="21.5" text-anchor="end" fill="{muted}" font-size="9" letter-spacing="1.1" class="mono">10 MODULES · SPI BUS ACTIVE</text>
    <line x1="20" y1="32" x2="860" y2="32" stroke="{t['border']}" stroke-width="0.8"/>

    <path d="M 21 68 H 859 L 869 78 V 116 L 859 126 H 21" stroke="{t['border']}" stroke-width="1.2" fill="none" stroke-linejoin="round"/>
    <path d="M 21 68 H 859 L 869 78 V 116 L 859 126 H 21" stroke="{t['beam']}" stroke-width="1.4" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity="0.65" class="bus-trace"/>
    {vias}
    {"".join(cards)}
  </g>
</svg>"""


def build_snake_header_svg(theme_name: str) -> str:
    """Build 880x44 oscilloscope frame top bezel with bounded trigger sweep."""
    t = THEMES[theme_name]
    return f"""<svg width="880" height="44" viewBox="0 0 880 44" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="04 contribution arena oscilloscope frame header">
  <title>04 // Contribution Arena Header</title>
  <desc>Monochrome oscilloscope top bezel framing the daily Platane/snk contribution snake graph.</desc>
  <defs>
    <style>
      .mono {{ font-family: {MONO_FONT}; }}
      .rec-dot {{ animation: recBlink 2.2s ease-in-out infinite; }}
      .trig-sweep {{ stroke-dasharray: 22 48; animation: trigSweep 2.4s linear infinite; }}
      @keyframes recBlink {{ 0%, 100% {{ opacity: 0.95; }} 50% {{ opacity: 0.25; }} }}
      @keyframes trigSweep {{ from {{ stroke-dashoffset: 70; }} to {{ stroke-dashoffset: 0; }} }}
      {REDUCED_MOTION_CSS}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="41" rx="11" fill="{t['surface']}" stroke="{t['border']}"/>
  <path d="M0.5 34 V44 M879.5 34 V44" stroke="{t['border_strong']}" stroke-width="1"/>

  <circle cx="22" cy="21" r="3" fill="{t['accent']}" class="rec-dot"/>
  <text x="33" y="24.5" fill="{t['text_secondary']}" font-size="10" letter-spacing="1.2" class="mono">04 // CONTRIBUTION ARENA</text>

  <rect x="462" y="10" width="78" height="22" rx="5" fill="{t['well']}" stroke="{t['border']}" stroke-width="0.8"/>
  <g transform="translate(466, 11)">
    <path d="M0 10 L10 10 L13 3 L16 16 L19 7 L22 10 L38 10 L42 10 L45 4 L48 15 L51 8 L54 10 L70 10" stroke="{t['border_strong']}" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    <path d="M0 10 L10 10 L13 3 L16 16 L19 7 L22 10 L38 10 L42 10 L45 4 L48 15 L51 8 L54 10 L70 10" stroke="{t['accent']}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" fill="none" class="trig-sweep"/>
  </g>

  <text x="858" y="24.5" text-anchor="end" fill="{t['text_muted']}" font-size="9.5" letter-spacing="1" class="mono">CH1: COMMITS  ·  52W × 7D  ·  TRIG: AUTO</text>
</svg>"""


def build_snake_footer_svg(theme_name: str) -> str:
    """Build 880x40 oscilloscope contribution arena telemetry footer."""
    t = THEMES[theme_name]
    swatches = (
        ("#141418", "#27272A", "#52525B", "#A1A1AA", "#FAFAFA")
        if theme_name == "dark"
        else ("#F4F4F5", "#D4D4D8", "#A1A1AA", "#52525B", "#18181B")
    )
    swatch_rects = "".join(
        f'<rect x="{408 + i * 13}" y="15.5" width="9.5" height="9.5" rx="2" fill="{col}" stroke="{t["border"]}" stroke-width="0.6"/>'
        for i, col in enumerate(swatches)
    )
    return f"""<svg width="880" height="40" viewBox="0 0 880 40" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="contribution snake telemetry console footer">
  <title>Contribution Arena Telemetry Footer</title>
  <desc>Sync schedule, activity intensity legend, and Platane/snk engine identifier.</desc>
  <defs>
    <clipPath id="scanClip-{theme_name}">
      <rect x="132" y="19" width="46" height="3.5" rx="1.75"/>
    </clipPath>
    <style>
      .mono {{ font-family: {MONO_FONT}; }}
      .scan-bar {{ animation: scanSweep 3.2s ease-in-out infinite; }}
      @keyframes scanSweep {{ 0% {{ transform: translateX(-16px); }} 50% {{ transform: translateX(36px); }} 100% {{ transform: translateX(-16px); }} }}
      {REDUCED_MOTION_CSS}
      @media (prefers-reduced-motion: reduce) {{ .scan-bar {{ transform: translateX(12px) !important; }} }}
    </style>
  </defs>

  <path d="M0.5 0 V10 M879.5 0 V10" stroke="{t['border_strong']}" stroke-width="1"/>
  <rect x="0.5" y="2.5" width="879" height="37" rx="11" fill="{t['surface']}" stroke="{t['border']}"/>

  <text x="20" y="24" fill="{t['text_muted']}" font-size="9" letter-spacing="1" class="mono">SYNC: 00:00 UTC</text>
  <rect x="132" y="19" width="46" height="3.5" rx="1.75" fill="{t['well']}" stroke="{t['border']}" stroke-width="0.6"/>
  <g clip-path="url(#scanClip-{theme_name})">
    <rect x="132" y="19" width="16" height="3.5" rx="1.75" fill="{t['accent']}" class="scan-bar"/>
  </g>

  <text x="401" y="23.5" text-anchor="end" fill="{t['text_muted']}" font-size="8.2" letter-spacing="0.8" class="mono">IDLE</text>
  {swatch_rects}
  <text x="477" y="23.5" fill="{t['text_muted']}" font-size="8.2" letter-spacing="0.8" class="mono">PEAK</text>

  <text x="858" y="24" text-anchor="end" fill="{t['text_muted']}" font-size="9" letter-spacing="1" class="mono">SNAKE_OS · PLATANE/SNK</text>
</svg>"""


def build_divider_svg(theme_name: str) -> str:
    """Build 880x28 Kochi coordinate divider with ITU Morse signature for SRYTE."""
    t = THEMES[theme_name]
    morse_map = {
        "S": "...",
        "R": ".-.",
        "Y": "-.--",
        "T": "-",
        "E": ".",
    }
    x = 365.5
    morse_shapes: list[str] = []
    for ch in "SRYTE":
        for sym in morse_map[ch]:
            w = 4.0 if sym == "." else 12.0
            morse_shapes.append(
                f'<rect x="{x:.1f}" y="14.9" width="{w:.1f}" height="2.2" rx="1.1" fill="{t["bar_muted"]}"/>'
            )
            x += w + 3.0
        x += 7.0

    return f"""<svg width="880" height="28" viewBox="0 0 880 28" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Kochi coordinate and ITU Morse SRYTE divider">
  <title>Kochi Coordinate &amp; SRYTE Morse Divider</title>
  <desc>Monochrome photon divider displaying Kochi geographic coordinates and ITU Morse code spelling SRYTE.</desc>
  <defs>
    <linearGradient id="photon-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['beam']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['beam']}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{t['beam']}" stop-opacity="0"/>
    </linearGradient>
    <style>
      .mono {{ font-family: {MONO_FONT}; }}
      .photon {{ animation: glide 6s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      @keyframes glide {{
        0% {{ transform: translateX(-180px); opacity: 0; }}
        15%, 85% {{ opacity: 1; }}
        100% {{ transform: translateX(900px); opacity: 0; }}
      }}
      {REDUCED_MOTION_CSS}
      @media (prefers-reduced-motion: reduce) {{ .photon {{ opacity: 0 !important; }} }}
    </style>
  </defs>

  <line x1="0" y1="16" x2="346" y2="16" stroke="{t['border']}" stroke-width="0.9"/>
  <line x1="534" y1="16" x2="880" y2="16" stroke="{t['border']}" stroke-width="0.9"/>
  <rect x="352" y="9" width="176" height="14" rx="7" fill="{t['surface']}" stroke="{t['border']}" stroke-width="0.8"/>

  <g>{"".join(morse_shapes)}</g>

  <text x="6" y="10" fill="{t['text_muted']}" font-size="8.2" letter-spacing="1.1" class="mono">09.9312°N · 76.2673°E</text>
  <text x="874" y="10" text-anchor="end" fill="{t['text_muted']}" font-size="8.2" letter-spacing="1.1" class="mono">SYS // EOF</text>

  <rect x="0" y="15.2" width="160" height="1.6" fill="url(#photon-{theme_name})" class="photon"/>
</svg>"""


def build_pill_svg(slug: str, label: str, theme_name: str) -> str:
    """Build 176x36 monochrome clickable footer pill SVG."""
    t = THEMES[theme_name]
    return f"""<svg width="176" height="36" viewBox="0 0 176 36" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{label}">
  <title>{label}</title>
  <desc>Monochrome action pill linking to {label}.</desc>
  <defs>
    <style>
      .mono {{ font-family: {MONO_FONT}; }}
      {REDUCED_MOTION_CSS}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="175" height="35" rx="9" fill="{t['surface']}" stroke="{t['border_strong']}"/>
  <circle cx="19" cy="18" r="2.2" fill="{t['accent']}"/>
  <text x="96" y="21.5" text-anchor="middle" fill="{t['text_secondary']}" font-size="10" letter-spacing="1.2" class="mono">{label}</text>
</svg>"""


def build_all_assets(out_dir: Path) -> list[Path]:
    """Generate and XML-validate all static SVG assets under out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    sections = (
        ("section-work", "01 // SELECTED WORK", "MOBILE · DESKTOP · GRAPHICS"),
        ("section-telemetry", "02 // LIVE TELEMETRY", "GITHUB REST API · KOCHI IST"),
        ("section-systems", "03 // SYSTEMS & HARDWARE", "L0 SILICON → L3 RENDER"),
    )
    pills = (
        ("pill-repos", "REPOSITORIES ↗"),
        ("pill-padikkam", "PADIKKAM ↗"),
        ("pill-docs", "ARCHITECTURE ↗"),
        ("pill-email", "EMAIL ↗"),
    )

    for theme_name in ("dark", "light"):
        items: list[tuple[str, str]] = [
            (f"hero-{theme_name}.svg", build_hero_svg(theme_name)),
            (f"terminal-{theme_name}.svg", build_terminal_svg(theme_name)),
            (f"stack-{theme_name}.svg", build_stack_pinout_svg(theme_name)),
            (f"snake-header-{theme_name}.svg", build_snake_header_svg(theme_name)),
            (f"snake-footer-{theme_name}.svg", build_snake_footer_svg(theme_name)),
            (f"divider-{theme_name}.svg", build_divider_svg(theme_name)),
        ]
        for slug in ("padikkam", "lockin", "obsidian", "zenith"):
            items.append((f"card-{slug}-{theme_name}.svg", build_project_card_svg(slug, theme_name)))
        for sec_slug, left_lbl, right_lbl in sections:
            items.append((f"{sec_slug}-{theme_name}.svg", build_section_svg(sec_slug, left_lbl, right_lbl, theme_name)))
        for pill_slug, pill_lbl in pills:
            items.append((f"{pill_slug}-{theme_name}.svg", build_pill_svg(pill_slug, pill_lbl, theme_name)))

        for filename, svg_content in items:
            ET.fromstring(svg_content)
            dest = out_dir / filename
            dest.write_text(svg_content, encoding="utf-8")
            written.append(dest)

    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Build monochrome dual-theme SVG assets for sryte profile.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()
    paths = build_all_assets(args.out_dir)
    total_bytes = sum(p.stat().st_size for p in paths)
    print(f"Built {len(paths)} SVGs in {args.out_dir} ({total_bytes} bytes total).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
