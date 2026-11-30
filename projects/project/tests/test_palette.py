"""Tests for project.skin: Waterworks' colours in both looks, matched by the stylesheet."""

import re
from pathlib import Path

from library.skin.code import cssName
from project.skin.code import WW, colour, palette

STYLESHEET = (
	Path(__file__).parents[2]
	/ "library/src/com.inductiveautomation.perspective/stylesheet/stylesheet.css"
)


def test_palette_has_the_library_colours_too() -> None:
	assert palette("web")["uiText"] == "#0F172A"
	assert palette("web")["wwNorth"] == "#2563EB"
	assert colour("wwNorth") == "#4E6E8E"


def test_hmi_identity_colours_are_not_alarm_colours() -> None:
	alarms = {"#C62828", "#EF6C00", "#FDD835", "#4FC3F7"}
	for name in ("wwNorth", "wwSouth", "wwEast", "wwWater", "wwAir", "wwDosing", "wwAccent"):
		assert colour(name) not in alarms


def test_stylesheet_matches_the_palette() -> None:
	css = STYLESHEET.read_text("utf-8")
	for skin in ("hmi", "web"):
		pattern = r"\.psc-Skin\\/" + skin.capitalize() + r" \{([^}]*)\}"
		defined = dict(re.findall(r"(--[\w-]+):\s*([^;]+);", "".join(re.findall(pattern, css))))
		for name in WW:
			assert defined.get(cssName(name)) == palette(skin)[name], (skin, name)


def test_every_palette_binding_names_a_colour() -> None:
	views = Path(__file__).parents[1] / "src/com.inductiveautomation.perspective/views"
	names = set(palette("hmi"))
	for view in views.rglob("view.json"):
		text = view.read_text("utf-8")
		for name in re.findall(r"session\.custom\.palette\.(\w+)", text):
			assert name in names, (view, name)
		for name in re.findall(r"var\((--[\w-]+)\)", text):
			assert name in {cssName(n) for n in names}, (view, name)
