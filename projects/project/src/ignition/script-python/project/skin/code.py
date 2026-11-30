"""Waterworks' colours in each look: its areas, media, heat scale and alarm rows.

The names add to library.skin's: a style uses `var(--ww-north)`, a component's
colour property binds to `session.custom.palette.wwNorth`, and a script that
returns colours takes the skin and calls colour(). In the HMI the areas and media
are muted, so they can't be mistaken for an alarm; the web look is the saturated
palette the example had before.
"""

import library.skin

MYPY = False
if MYPY:
	from typing import Dict, Optional, Tuple

# each colour's HMI and web values
WW = {
	# areas and their trend pens
	"wwNorth": ("#4E6E8E", "#2563EB"),
	"wwSouth": ("#5F8F86", "#0D9488"),
	"wwEast": ("#A08660", "#D97706"),
	# an accent for icons, sparklines and single pens: grey in the HMI
	"wwAccent": ("#4D4D4D", "#0EA5E9"),
	"wwNote": ("#333333", "#4F46E5"),
	"wwGood": ("#1F1F1F", "#16A34A"),
	"wwBad": ("#EF6C00", "#DC2626"),
	"wwWarning": ("#FDD835", "#F59E0B"),
	"wwLogo": ("#8FB3D9", "#38BDF8"),
	# the process media on pipes and tanks, and an idle pipe
	"wwWater": ("#5B7FA3", "#38BDF8"),
	"wwAir": ("#8A82B0", "#A5B4FC"),
	"wwDosing": ("#7C9A84", "#34D399"),
	"wwIdle": ("#BFBFBF", "#CBD5E1"),
	"wwDelivered": ("#4D4D4D", "#7DD3FC"),
	# the LED display
	"wwLedBack": ("#262626", "#0F172A"),
	"wwLedOn": ("#F2F2F2", "#38BDF8"),
	"wwLedOff": ("#333333", "#1E293B"),
	# the heatmap's scale, light to dark
	"wwHeat0": ("#E4EAF0", "#EFF6FF"),
	"wwHeat1": ("#CFDAE4", "#DBEAFE"),
	"wwHeat2": ("#B5C5D5", "#BFDBFE"),
	"wwHeat3": ("#9AB0C6", "#93C5FD"),
	"wwHeat4": ("#7F9BB7", "#60A5FA"),
	"wwHeat5": ("#7590B0", "#3B82F6"),
	"wwHeat6": ("#4E6E8E", "#2563EB"),
	"wwHeat7": ("#3E5C7A", "#1D4ED8"),
	# the alarm tables' rows: in the HMI an unacknowledged alarm takes its
	# priority's colour and the rest go quiet; the web look tints by state
	"wwAlarmActiveBack": ("#E6E6E6", "#FEF2F2"),
	"wwAlarmActiveText": ("#1F1F1F", "#991B1B"),
	"wwAlarmCritical": ("#C62828", "#FEF2F2"),
	"wwAlarmCriticalText": ("#FFFFFF", "#991B1B"),
	"wwAlarmHigh": ("#EF6C00", "#FEF2F2"),
	"wwAlarmMedium": ("#FDD835", "#FEF2F2"),
	"wwAlarmLow": ("#4FC3F7", "#FEF2F2"),
	"wwAlarmDiagnostic": ("#BDBDBD", "#FEF2F2"),
	"wwAlarmPriorityText": ("#000000", "#991B1B"),
	"wwAlarmAckedBack": ("#E6E6E6", "#FFFFFF"),
	"wwAlarmAckedText": ("#1F1F1F", "#B91C1C"),
	"wwAlarmClearBack": ("#F2F2F2", "#EFF6FF"),
	"wwAlarmClearText": ("#4D4D4D", "#1E40AF"),
	"wwJournalAckedText": ("#1F1F1F", "#334155"),
	"wwJournalClearBack": ("#F2F2F2", "#F0FDF4"),
	"wwJournalClearText": ("#4D4D4D", "#166534"),
}  # type: Dict[str, Tuple[str, str]]


def palette(
	skin,  # type: Optional[str]
):
	# type: (...) -> Dict[str, str]
	"""Return every colour in a skin, library.skin's and Waterworks', for session.custom.palette."""
	return library.skin.palette(skin, WW)


def colour(
	name,  # type: str
	skin=None,  # type: Optional[str]
):
	# type: (...) -> str
	"""Return one colour in a skin (the HMI look by default)."""
	return palette(skin)[name]
