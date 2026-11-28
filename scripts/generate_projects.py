#!/usr/bin/env python3
"""Generate the static project-card SVG used by the profile README."""

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "projects.svg"

PROJECTS = [
    ("Padikkam", "The official repository for the Padikkam app."),
    ("LocalClone", "A project I'm developing."),
    ("Zenith", "A single-file HTML 3D helicopter combat simulator."),
]

FONT = (
    "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
)


def render_svg() -> str:
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="760" height="236" viewBox="0 0 760 236" '
        'role="img" aria-labelledby="title desc">',
        '  <title id="title">Selected projects by sryte</title>',
        '  <desc id="desc">Three project cards for Padikkam, '
        'LocalClone, and Zenith.</desc>',
        '  <rect width="760" height="236" rx="16" fill="#0b1020"/>',
        '  <rect x="1" y="1" width="758" height="234" rx="15" '
        'fill="none" stroke="#263349"/>',
    ]

    for index, (name, description) in enumerate(PROJECTS):
        y = 20 + index * 68
        center_y = y + 28
        title_y = y + 25
        description_y = y + 44

        lines.extend(
            [
                f'  <rect x="16" y="{y}" width="728" height="56" '
                'rx="12" fill="#111827" stroke="#263349"/>',
                f'  <circle cx="38" cy="{center_y}" r="5" '
                'fill="#7dd3fc"/>',
                f'  <text x="56" y="{title_y}" fill="#e2e8f0" '
                f'font-family="{FONT}" font-size="16" '
                f'font-weight="700">{escape(name)}</text>',
                f'  <text x="56" y="{description_y}" fill="#94a3b8" '
                f'font-family="{FONT}" font-size="12">'
                f'{escape(description)}</text>',
            ]
        )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_svg(), encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
