"""The application's two looks, HMI and web, as named colours.

A view root carries `Skin/Hmi` or `Skin/Web` (from `session.custom.skin`), and the
stylesheet restyles the `Hmi/*` classes and defines a CSS variable per colour for
each. A style (a class, `props.style`, a table's `headerStyle`) uses the variable,
`var(--ui-line)`. A component's own colour property (a chart pen, a gauge arc, a
tank) can't read CSS, so it binds to `session.custom.palette.uiLine`, which the
session binds to palette(skin). Test that the stylesheet's variables match UI.
"""

MYPY = False
if MYPY:
	from typing import Dict, Optional, Tuple

HMI = "hmi"
WEB = "web"
SKINS = (HMI, WEB)

# each colour's HMI and web values: grey for normal in the HMI, slate and white on the web
UI = {
	"uiText": ("#1F1F1F", "#0F172A"),
	"uiStrong": ("#262626", "#1E293B"),
	"uiMuted": ("#4D4D4D", "#475569"),
	"uiSubtle": ("#5E5E5E", "#64748B"),
	"uiIcon": ("#8C8C8C", "#94A3B8"),
	"uiLine": ("#D0D0D0", "#E2E8F0"),
	"uiLineFaint": ("#D9D9D9", "#F1F5F9"),
	"uiSurface": ("#F2F2F2", "#FFFFFF"),
	"uiSurfaceAlt": ("#F2F2F2", "#F8FAFC"),
	"uiHighlight": ("#E6E6E6", "#E0F2FE"),
}  # type: Dict[str, Tuple[str, str]]


def skinOf(
	skin,  # type: Optional[str]
):
	# type: (...) -> str
	"""Return a known skin's name; anything else is the HMI look."""
	return WEB if skin == WEB else HMI


def palette(
	skin,  # type: Optional[str]
	extra=None,  # type: Optional[Dict[str, Tuple[str, str]]]
):
	# type: (...) -> Dict[str, str]
	"""Return every colour's value in a skin: UI's, plus a project's own (extra)."""
	index = SKINS.index(skinOf(skin))
	colours = dict(UI)
	colours.update(extra or {})
	return {name: pair[index] for name, pair in colours.items()}


def cssName(
	name,  # type: str
):
	# type: (...) -> str
	"""Return a colour's CSS variable: uiLineFaint is --ui-line-faint."""
	out = ""
	for char in name:
		out += "-" + char.lower() if char.isupper() else char
	return "--" + out
