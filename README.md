<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg" />
    <img alt="Rithin V Suneesh (sryte) — software, systems and hardware" src="./assets/hero-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/section-work-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/section-work-light.svg" />
    <img alt="Section 01: Selected work" src="./assets/section-work-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <a href="https://github.com/sryte/padikkam"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-padikkam-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/card-padikkam-light.svg" /><img alt="padikkam — Free KEAM exam prep app storing offline PYQs for students without coaching" src="./assets/card-padikkam-dark.svg" width="49%" /></picture></a>
  <a href="https://github.com/sryte/lockin"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-lockin-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/card-lockin-light.svg" /><img alt="lockin — Tracks campus attendance and internal marks with shortfall projections and HOD exports" src="./assets/card-lockin-dark.svg" width="49%" /></picture></a>
</p>

<p align="center">
  <a href="https://github.com/sryte/obsidian"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-obsidian-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/card-obsidian-light.svg" /><img alt="obsidian — Windows tray blocker enforcing app whitelists, site blocks, and schedule locks" src="./assets/card-obsidian-dark.svg" width="49%" /></picture></a>
  <a href="https://github.com/sryte/zenith"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/card-zenith-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/card-zenith-light.svg" /><img alt="zenith — 3D browser helicopter flight game running directly on HTML5 Canvas and WebGL" src="./assets/card-zenith-dark.svg" width="49%" /></picture></a>
</p>

<br />

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/section-telemetry-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/section-telemetry-light.svg" />
    <img alt="Section 02: Live telemetry" src="./assets/section-telemetry-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/telemetry-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/telemetry-light.svg" />
    <img alt="Live GitHub systems telemetry: public repos, stars, activity window, and language bar" src="./assets/telemetry-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/pulse-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/pulse-light.svg" />
    <img alt="21-day GitHub activity cadence sparkline and top language mix" src="./assets/pulse-dark.svg" width="100%" />
  </picture>
</p>

<br />

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/section-systems-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/section-systems-light.svg" />
    <img alt="Section 03: Systems and hardware" src="./assets/section-systems-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/terminal-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/terminal-light.svg" />
    <img alt="ttyUSB0 system architecture terminal mapping L0 silicon to L3 WebGL rendering" src="./assets/terminal-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/stack-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/stack-light.svg" />
    <img alt="2x5 QFN hardware pinout matrix covering Flutter, Python, C/C++, ESP32, JavaScript, WebGL, Supabase, Nuitka, Isar, and Hive" src="./assets/stack-dark.svg" width="100%" />
  </picture>
</p>

<details>
<summary><b>Hardware and systems lab — ESP32, C/C++, and native runtimes</b></summary>

I build down the stack from bare-metal microcontrollers to compiled desktop tools:

- **ESP32 and embedded C/C++**: Firmware projects interface hardware peripherals, sensors, and UART protocols directly on microcontrollers.
- **Compiled Windows tools**: Obsidian pairs Python and `psutil` process inspection with Nuitka ahead-of-time compilation.
- **Direct WebGL graphics**: Zenith drives 3D helicopter flight on HTML5 Canvas and WebGL without external engines.

</details>

<details>
<summary><b>Project architecture notes — how the four repositories work</b></summary>

Each repository targets a specific deployment environment and storage constraint:

- **[padikkam](https://github.com/sryte/padikkam)**: Flutter renders the UI while Isar caches GitHub-synced JSON question banks locally for offline study.
- **[lockin](https://github.com/sryte/lockin)**: Hive stores campus attendance offline while Supabase syncs records, calculates shortfall projections, and exports HOD reports.
- **[obsidian](https://github.com/sryte/obsidian)**: A Nuitka-compiled Python tray app polls Windows processes via `psutil` and enforces app, site, and schedule locks.
- **[zenith](https://github.com/sryte/zenith)**: JavaScript updates flight physics per frame and renders 3D terrain on HTML5 Canvas and WebGL.

</details>

<details>
<summary><b>Engineering thesis — why offline-first software comes first</b></summary>

Students and engineers need tools that run reliably on spotty networks and modest hardware:

- **Open exam access**: Padikkam gives students free KEAM practice sets without paid coaching barriers.
- **On-device state**: Isar and Hive write attendance and study progress locally before touching a network.
- **Tight runtime budgets**: Nuitka binaries and engine-free WebGL execute on client hardware without cloud overhead.

</details>

<br />

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/snake-header-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/snake-header-light.svg" /><img alt="Section 04: Contribution arena oscilloscope header" src="./assets/snake-header-dark.svg" width="100%" /></picture><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/sryte/sryte/output/github-snake-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/sryte/sryte/output/github-snake.svg" /><img alt="Contribution activity snake graph" src="https://raw.githubusercontent.com/sryte/sryte/output/github-snake-dark.svg" width="100%" /></picture><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/snake-footer-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/snake-footer-light.svg" /><img alt="Contribution arena telemetry console footer" src="./assets/snake-footer-dark.svg" width="100%" /></picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/divider-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/divider-light.svg" />
    <img alt="Kochi coordinates and SRYTE ITU Morse signature divider" src="./assets/divider-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <a href="https://github.com/sryte?tab=repositories">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/pill-repos-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/pill-repos-light.svg" />
      <img alt="Repositories" src="./assets/pill-repos-dark.svg" width="176" />
    </picture>
  </a>
  &nbsp;
  <a href="https://github.com/sryte/padikkam">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/pill-padikkam-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/pill-padikkam-light.svg" />
      <img alt="Padikkam" src="./assets/pill-padikkam-dark.svg" width="176" />
    </picture>
  </a>
  &nbsp;
  <a href="./docs/ARCHITECTURE.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/pill-docs-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/pill-docs-light.svg" />
      <img alt="Profile architecture documentation" src="./assets/pill-docs-dark.svg" width="176" />
    </picture>
  </a>
  &nbsp;
  <a href="mailto:rithin.v.suneesh.com@gmail.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/pill-email-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/pill-email-light.svg" />
      <img alt="Email Rithin V Suneesh" src="./assets/pill-email-dark.svg" width="176" />
    </picture>
  </a>
</p>

<p align="center">
  <sub>Rithin V Suneesh · Kochi, India · Reach out via email for software, systems, or hardware collaboration</sub>
</p>
