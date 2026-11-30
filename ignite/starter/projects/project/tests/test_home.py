"""Tests for project.home, the overview's data."""

from unittest.mock import MagicMock, patch

from project.home.code import alarmCounts, getAlarmSummary, getHome, indicator, indicators, ratio


def reading(value, *, good=True):
	qv = MagicMock()
	qv.value = value
	qv.quality.isGood.return_value = good
	return qv


def test_ratio_takes_ratios_and_percentages() -> None:
	assert ratio(0.25) == 0.25
	assert ratio(25) == 0.25
	assert ratio(None) is None


def test_indicator_is_neutral_inside_the_normal_range() -> None:
	cpu = indicator("CPU", 0.42)
	assert cpu["value"] == "42"
	assert cpu["fill"] == 42.0
	assert cpu["valueClass"] == "Hmi/Value"


def test_indicator_takes_the_alarm_colour_outside_it() -> None:
	assert "Hmi/Alarm/High" in indicator("CPU", 0.91)["valueClass"]


def test_indicator_shows_an_unknown_value() -> None:
	unknown = indicator("Disk", None)
	assert unknown["value"] == "—"
	assert unknown["fill"] == 0


def test_memory_is_used_over_max() -> None:
	_, memory, _ = indicators([0.1, 512, 1024, 0.3])
	assert memory["value"] == "50"
	assert indicators([0.1, None, 1024, 0.3])[1]["value"] == "—"


def test_alarm_counts_by_priority() -> None:
	counts = alarmCounts(["High", "High", "Critical", "Diagnostic"])
	assert counts == {"critical": 1, "high": 2, "medium": 0, "low": 1, "text": "4 active alarms"}
	assert alarmCounts([])["text"] == "No active alarms"


def test_alarm_summary_survives_no_alarm_system() -> None:
	with patch("project.home.code.queryStatus", side_effect=RuntimeError("no provider")):
		assert getAlarmSummary()["text"] == "No active alarms"


def test_home_reads_the_gateway() -> None:
	readings = [
		reading(0.2),
		reading(256),
		reading(1024),
		reading(0.5),
		reading("Master"),
		reading(3700),
	]
	with (
		patch("project.home.code.readBlocking", return_value=readings),
		patch("project.home.code.queryStatus", return_value=[]),
	):
		home = getHome()
	assert [i["value"] for i in home["indicators"]] == ["20", "25", "50"]
	assert home["role"] == "Master"
	assert home["uptime"].startswith("Up 1h")
	assert home["alarms"]["text"] == "No active alarms"
