"""Tests for library.skin, and that the stylesheet's variables match its colours."""

import re
from pathlib import Path

from library.skin.code import HMI, UI, WEB, cssName, palette, skinOf

STYLESHEET = (
	Path(__file__).parents[1] / "src/com.inductiveautomation.perspective/stylesheet/stylesheet.css"
)


def variables(skin: str, css: str) -> dict[str, str]:
	"""Every CSS variable the stylesheet defines for a skin's root class."""
	found: dict[str, str] = {}
	pattern = r"\.psc-Skin\\/" + skin.capitalize() + r" \{([^}]*)\}"
	for block in re.findall(pattern, css):
		found.update(re.findall(r"(--[\w-]+):\s*([^;]+);", block))
	return found


def test_palette_per_skin() -> None:
	assert palette(HMI)["uiLine"] == "#D0D0D0"
	assert palette(WEB)["uiLine"] == "#E2E8F0"
	assert palette(None) == palette(HMI)
	assert palette("dark") == palette(HMI)


def test_palette_takes_a_projects_colours() -> None:
	assert palette(WEB, {"appBrand": ("#111111", "#222222")})["appBrand"] == "#222222"


def test_skin_of() -> None:
	assert skinOf("web") == WEB
	assert skinOf(None) == HMI


def test_css_name() -> None:
	assert cssName("uiLineFaint") == "--ui-line-faint"
	assert cssName("wwHeat0") == "--ww-heat0"


def test_stylesheet_matches_the_palette() -> None:
	css = STYLESHEET.read_text("utf-8")
	for skin in (HMI, WEB):
		defined = variables(skin, css)
		for name in UI:
			assert defined.get(cssName(name)) == palette(skin)[name], (skin, name)
