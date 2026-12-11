"""Colours and helpers shared by the banner and the project scenes."""

from pathlib import Path

ASSETS = Path(__file__).parent.parent / "assets"

# An occupancy grid has three values: unknown, free and wall.
THEMES = {
    "light": dict(unknown="#93a8a4", free="#e8ebe4", wall="#14201f", line="#5d736f",
                  soft="#c3cdc7", r1="#e2570a", r2="#0b74d6", r3="#b02bd0", good="#14804a"),
    "dark": dict(unknown="#14211f", free="#263835", wall="#f2f0e4", line="#87a09b",
                 soft="#3b524e", r1="#ff8a2b", r2="#4db2ff", r3="#dc6bff", good="#4fd08a"),
}


def n(value):
    """Short number: 12.50 -> 12.5, 3.00 -> 3."""
    return f"{value:.2f}".rstrip("0").rstrip(".") if value else "0"


def keyframes(name, frames):
    """frames: list of (share of the cycle 0..1, css declarations)."""
    return f"@keyframes {name}{{" + "".join(f"{n(t * 100)}%{{{css}}}" for t, css in frames) + "}"


def save(name, theme, width, height, title, css, body):
    ASSETS.mkdir(exist_ok=True)
    # Without animation every scene must still show its finished state.
    still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
           f'width="{width}" height="{height}" role="img"><title>{title}</title>'
           f"<style>{css}{still}</style>{body}</svg>")
    path = ASSETS / f"{name}-{theme}.svg"
    path.write_text(svg, encoding="utf-8")
    print(f"{path.name}: {len(svg) / 1024:.0f} KB")
