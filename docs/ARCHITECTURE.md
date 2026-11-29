# Profile repository architecture

This repository powers Rithin V Suneesh's (`sryte`) GitHub profile using self-contained dual-theme monochrome SVGs, an automated GitHub REST API telemetry pipeline, progressive GitHub Flavored Markdown disclosure, and an automated quality gate.

## Repository layout

- `README.md`: Root profile layout combining borderless `<picture>` cards, live telemetry, hardware terminal/pinout visuals, collapsed `<details>` deep dives, and clickable colophon pills.
- `scripts/build_assets.py`: Deterministic Python generator creating 24 static dark/light SVG assets (`hero`, `section-*`, `card-*`, `terminal`, `stack`, `snake-header`, `snake-footer`, `divider`, `pill-*`).
- `scripts/generate_telemetry.py`: Zero-dependency GitHub REST API client producing live `telemetry-{dark,light}.svg` and `pulse-{dark,light}.svg` cards with private-repo fallback and structured JSON logging.
- `scripts/audit_profile.py`: Automated quality gate checking XML/DTD safety, Camo/CSP hygiene, WCAG 2.1 AA contrast, `<title>`/`<desc>`/`role="img"`, `@media (prefers-reduced-motion: reduce)`, byte budgets, and `<picture>` parity.
- `tests/`: `unittest` suites covering both telemetry generation (`test_generate_telemetry.py`) and profile auditing (`test_profile_audit.py`).
- `.github/workflows/`:
  - `ci.yml`: Runs unit tests and `audit_profile.py --strict --budget-bytes 16384` on every push and pull request.
  - `telemetry.yml`: Refreshes live telemetry SVGs every 6 hours via GitHub Actions after running tests.
  - `snake.yml`: Publishes monochrome `Platane/snk` contribution graphs to the `output` branch daily.
- `docs/decisions/ADR-001-profile-architecture.md`: Architecture Decision Record documenting key visual, security, and information-architecture trade-offs.

## Design tokens and accessibility

Every generated SVG honors dual-theme `prefers-color-scheme` switching and passes WCAG 2.1 AA contrast (`>= 4.5:1` for small monospace labels, `>= 5.8:1` on primary muted tokens) alongside zero SMIL `<animate>` tags so `@media (prefers-reduced-motion: reduce)` halts all animation cleanly:

| Token | Dark mode | Light mode | Purpose |
|---|---|---|---|
| Canvas background | `#09090B` | `#FFFFFF` | Primary hero, telemetry, terminal |
| Card surface | `#0D0D10` | `#FAFAFA` | Project cards, pinout matrix, snake bezel |
| Hairline border | `#22222A` | `#E2E2E8` | Outer frames and internal dividers |
| Primary ink | `#FAFAFA` | `#09090B` | Headings, wordmark, active values |
| Secondary ink | `#C4C4CC` | `#3F3F46` | Descriptions and colophon links |
| Muted metadata | `#92929C` | `#595962` | Kickers, pills, stack and telemetry labels |

## Local commands

```bash
# 1. Regenerate static monochrome SVG assets
python scripts/build_assets.py

# 2. Refresh telemetry cards in deterministic offline mode
python scripts/generate_telemetry.py --offline --out-dir assets

# 3. Run all unit, security, and profile audit tests
python -m unittest discover -s tests -v

# 4. Run strict profile audit gate
python scripts/audit_profile.py --root . --strict --budget-bytes 16384
```
