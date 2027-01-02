"""WCAG 2.1 AA contrast for the colour tokens the site combines most.

An axe audit of 20 routes in both themes found text below 4.5:1: the brand green on its own tints
(active navigation, pressed filters, release pill), muted text on an active tint, white on the
dark-theme primary button and on two home badges. These checks pin the fixed pairs to the tokens in
``frontend/src/styles.css`` so a palette change that breaks them fails here.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
AA_TEXT = 4.5


def _tokens(selector: str) -> dict[str, str]:
    block = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", CSS)
    assert block, selector
    found = dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})\b", block.group(1)))
    return {name: "#" + "".join(c * 2 for c in value[1:]) if len(value) == 4 else value for name, value in found.items()}


def _rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _luminance(color: str) -> float:
    def channel(value: int) -> float:
        scaled = value / 255
        return scaled / 12.92 if scaled <= 0.03928 else ((scaled + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(v) for v in _rgb(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(foreground: str, background: str) -> float:
    lighter, darker = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def _mix(color: str, base: str, share: float) -> str:
    mixed = (round(a * share + b * (1 - share)) for a, b in zip(_rgb(color), _rgb(base), strict=True))
    return "#" + "".join(f"{value:02x}" for value in mixed)


LIGHT = _tokens(":root")
DARK = _tokens(":root[data-theme='dark']")


def _tile_tokens(dark: bool) -> dict[str, str]:
    prefix = r":root\[data-theme='dark'\]\s*\{\s*--tile" if dark else r":root\s*\{\s*--display"
    block = re.search(prefix + r"([^}]*)\}", CSS)
    assert block
    tiles = dict(re.findall(r"--(tile-[a-z]+):\s*(#[0-9a-fA-F]{6})", "--tile" + block.group(1) if dark else block.group(1)))
    assert len(tiles) == 4, tiles
    return tiles


def test_brand_text_stays_readable_on_its_own_tints() -> None:
    brand, panel = LIGHT["brand"], LIGHT["panel"]
    assert _contrast(brand, panel) >= AA_TEXT
    for share in (0.09, 0.10, 0.12, 0.13, 0.14, 0.16, 0.20):  # the color-mix tints used behind brand text
        assert _contrast(brand, _mix(brand, panel, share)) >= AA_TEXT, share


def test_muted_text_stays_readable_on_an_active_tint() -> None:
    muted, brand, panel = LIGHT["muted"], LIGHT["brand"], LIGHT["panel"]
    assert _contrast(muted, LIGHT["surface"]) >= AA_TEXT
    assert _contrast(muted, _mix(brand, panel, 0.12)) >= AA_TEXT


def test_dark_theme_primary_button_uses_dark_text_on_the_light_brand() -> None:
    assert ":root[data-theme='dark'] .button.primary { color:var(--on-brand); }" in CSS
    assert _contrast(DARK["on-brand"], DARK["brand"]) >= AA_TEXT
    assert _contrast("#ffffff", DARK["brand"]) < AA_TEXT  # why the override exists


def test_home_badges_keep_white_labels_readable_in_both_themes() -> None:
    for dark in (False, True):
        for name, color in _tile_tokens(dark).items():
            assert _contrast("#ffffff", color) >= AA_TEXT, (dark, name, color)


def test_wordmark_green_text_is_readable_in_both_themes() -> None:
    """The ".mx" of the header wordmark is text, so it needs 4.5:1; the mark's flag green (#008a5b) is only 4.4:1."""
    light = re.search(r":root \{ --bm-fold[^}]*--bm-word:(#[0-9a-f]{6});", CSS)
    dark = re.search(r":root\[data-theme='dark'\] \{ --bm-fold[^}]*--bm-word:(#[0-9a-f]{6});", CSS)
    assert light and dark
    assert ".brand-word b { color:var(--bm-word);" in CSS
    assert _contrast(light.group(1), LIGHT["surface"]) >= AA_TEXT
    assert _contrast(dark.group(1), DARK["surface"]) >= AA_TEXT
