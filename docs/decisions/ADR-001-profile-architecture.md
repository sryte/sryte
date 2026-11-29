# ADR-001: Monochrome SVG architecture, self-hosted telemetry, and automated QA

## Status

Accepted

## Date

2026-11-29

## Context

The `sryte` GitHub profile spans embedded hardware (`ESP32`, `C / C++`), compiled Windows tooling (`Python`, `Nuitka`, `psutil`), cross-platform mobile apps (`Flutter`, `Isar`, `Hive`, `Supabase`), and browser graphics (`JavaScript`, `WebGL`). An earlier static profile delivered clean dark/light monochrome visuals, yet left several engineering and UX gaps:

- Rithin V Suneesh's identity and the link between bare-metal hardware and user-facing apps were absent from `README.md`.
- Static project cards lacked visual previews of what each tool actually does, while the scrolling text marquee did not showcase hardware/stack breadth visually.
- An HTML `<table>` rendered GFM cell borders and compressed cards on mobile viewports.
- Muted labels (`#52525B` on dark, `#A1A1AA` on light) fell below WCAG 2.1 AA contrast, SMIL `<animate>` ignored `prefers-reduced-motion`, and no CI tests guarded XML/Camo compliance.

## Decision

Synthesize five architectural pillars into one deterministic, self-testing profile repository:

1. **Living Blueprint hero and bespoke schematic project cards**: Upgrade `hero-{dark,light}.svg` with dual-scale blueprint grids, PCB traces, a 3-axis gyroscope around an ESP32 die core, and Rithin V Suneesh's full-name kicker; upgrade all four project cards (`padikkam`, `lockin`, `obsidian`, `zenith`) with active-voice copy and domain-authentic animated schematic viewports inside `434x192` borderless `<p align="center">` anchor pairs (`width="49%"`).
2. **Self-hosted GitHub Actions telemetry**: Run `scripts/generate_telemetry.py` on cron and `workflow_dispatch` using pure Python 3 stdlib to produce monochrome `telemetry-{dark,light}.svg` and `pulse-{dark,light}.svg` cards, gracefully preserving curated metadata when private repositories (`lockin`, `obsidian`) return 404/403.
3. **Hardware terminal, QFN pinout matrix, and oscilloscope arena**: Visualize the `L0 -> L3` engineering stack via `terminal-{dark,light}.svg`, replace the scrolling text marquee with a `2x5` QFN pinout matrix (`stack-{dark,light}.svg`), frame the Platane contribution snake with oscilloscope bezels (`snake-header` / `snake-footer`), and embed an ITU Morse `SRYTE` signature inside `divider-{dark,light}.svg`.
4. **Progressive disclosure and clickable pills**: Keep `README.md` uncluttered by placing hardware, architecture, and offline-first notes inside three collapsed `<details>` blocks, paired with four individually clickable `176x36` action pills.
5. **Strict accessibility and automated CI gate**: Use WCAG 2.1 AA+ monochrome tokens (`#92929C` dark / `#595962` light), zero SMIL `<animate>`, `@media (prefers-reduced-motion: reduce)` across every SVG, and enforce `unittest` + `scripts/audit_profile.py --strict` in `.github/workflows/ci.yml`.

## Consequences

- Every SVG stays self-contained (zero `<script>`, `<foreignObject>`, or external requests), well under `16 KB`, and compatible with GitHub's Camo image proxy.
- Private repositories remain protected without degrading project cards or breaking telemetry runs.
- Any visual or copy edit runs deterministically through `scripts/build_assets.py` and `scripts/generate_telemetry.py`, verified immediately by `tests/` and CI before reaching `main`.
