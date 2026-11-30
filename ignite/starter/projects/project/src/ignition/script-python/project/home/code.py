"""The overview's data: the gateway's own health and the active alarms, shaped for the views.

Every value the views show comes from here, already formatted, with the style class that says
whether it's normal. The views hold no logic, and these functions are tested directly.
"""

from library.format import duration
from system.alarm import queryStatus
from system.tag import readBlocking
from system.util import getLogger

MYPY = False
if MYPY:
	from typing import Any, Dict, List, Optional, Sequence

LOGGER = getLogger("app.project.home")

PERFORMANCE = "[System]Gateway/Performance/"
GATEWAY = "[System]Gateway/"
PATHS = (
	PERFORMANCE + "CPU Usage",
	PERFORMANCE + "Memory Usage",
	PERFORMANCE + "Max Memory",
	PERFORMANCE + "Disk Utilization",
	GATEWAY + "Redundancy/Role",
	GATEWAY + "UptimeSeconds",
)

# the top of each normal range, as a percentage: above it, the value takes the High alarm colour
NORMAL_HIGH = {"CPU": 70.0, "Memory": 85.0, "Disk": 85.0}
PRIORITIES = ("Critical", "High", "Medium", "Low")
# a value outside its normal range: the High alarm colour, as a chip so it isn't colour alone
ABNORMAL = "Hmi/Value Hmi/Chip Hmi/Alarm/High"
ALARM_STATES = ["ActiveUnacked", "ActiveAcked"]
UNKNOWN = "\u2014"


def ratio(value):
	# type: (Any) -> Optional[float]
	"""Return a reading as a 0-1 ratio: some readings are ratios, some percentages."""
	if value is None:
		return None
	number = float(value)
	return number / 100.0 if number > 1.0 else number


def indicator(
	label,  # type: str
	value,  # type: Optional[float]
):
	# type: (...) -> Dict[str, Any]
	"""Return an Hmi/AnalogIndicator's parameters for a 0-1 ratio, or an unknown value."""
	high = NORMAL_HIGH[label]
	result = {
		"label": label,
		"value": UNKNOWN,
		"units": "%",
		"fill": 0,
		"normalLow": 0,
		"normalHigh": high,
		"valueClass": "Hmi/Value",
	}  # type: Dict[str, Any]
	if value is None:
		return result
	percent = max(0.0, min(100.0, value * 100.0))
	result["value"] = "{:.0f}".format(percent)
	result["fill"] = round(percent, 1)
	if percent > high:
		result["valueClass"] = ABNORMAL
	return result


def indicators(
	values,  # type: Sequence[Any]
):
	# type: (...) -> List[Dict[str, Any]]
	"""Return the CPU, memory and disk indicators from the PATHS readings."""
	cpu, memory, maxMemory, disk = values[0], values[1], values[2], values[3]
	memoryRatio = None
	if memory is not None and maxMemory:
		memoryRatio = float(memory) / float(maxMemory)
	return [
		indicator("CPU", ratio(cpu)),
		indicator("Memory", memoryRatio),
		indicator("Disk", ratio(disk)),
	]


def alarmCounts(
	priorities,  # type: Sequence[Any]
):
	# type: (...) -> Dict[str, Any]
	"""Return the active alarms' counts by priority (Diagnostic as Low), and a summary line."""
	counts = {name.lower(): 0 for name in PRIORITIES}  # type: Dict[str, int]
	for priority in priorities:
		key = str(priority).lower()
		counts[key if key in counts else "low"] += 1
	total = sum(counts.values())
	summary = dict(counts)  # type: Dict[str, Any]
	if total == 0:
		summary["text"] = "No active alarms"
	else:
		summary["text"] = "{} active alarm{}".format(total, "" if total == 1 else "s")
	return summary


def getAlarmSummary():
	# type: () -> Dict[str, Any]
	"""Return the active alarms by priority, for the header and the overview."""
	try:
		events = queryStatus(state=ALARM_STATES)
	except Exception as e:  # noqa: BLE001 - no alarm system yet shows as no alarms
		LOGGER.debug("Alarm status not read: {}".format(e))
		events = []
	return alarmCounts([event.getPriority() for event in events])


def getHome():
	# type: () -> Dict[str, Any]
	"""Return everything the overview shows: the gateway's indicators and state, and the alarms."""
	readings = [qv.value if qv.quality.isGood() else None for qv in readBlocking(list(PATHS))]  # type: List[Any]
	uptime = readings[5]
	return {
		"indicators": indicators(readings),
		"role": str(readings[4] or "Independent"),
		"uptime": "Up " + duration(float(uptime)) if uptime is not None else "",
		"alarms": getAlarmSummary(),
	}
