"""Tests for project.gateway, the gateway event entry points."""

from unittest.mock import MagicMock, call, patch

from project.gateway.code import onStartup, onUpdate


def test_startup_seeds_then_imports_udts() -> None:
	order = MagicMock()
	with (
		patch("project.gateway.code.applyFile", order.applyFile),
		patch("project.gateway.code.importAll", order.importAll),
	):
		onStartup()
	assert order.mock_calls == [call.applyFile(), call.importAll("library")]


def test_startup_continues_when_the_seed_fails() -> None:
	with (
		patch("project.gateway.code.applyFile", side_effect=RuntimeError("bad driver")),
		patch("project.gateway.code.importAll") as importAll,
		patch("project.gateway.code.LOGGER") as logger,
	):
		onStartup()
	importAll.assert_called_once_with("library")
	logger.error.assert_called_once()


def test_update_exports_udts_and_survives_failures() -> None:
	with patch("project.gateway.code.exportAll") as exportAll:
		onUpdate("admin", None)
		exportAll.assert_called_once_with("library")
		exportAll.side_effect = RuntimeError("read-only")
		with patch("project.gateway.code.LOGGER") as logger:
			onUpdate("admin", None)
		logger.warn.assert_called_once()
