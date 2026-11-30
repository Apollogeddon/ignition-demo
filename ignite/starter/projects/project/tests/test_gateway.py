"""Tests for project.gateway, the gateway event entry points."""

from contextlib import ExitStack
from importlib.util import find_spec
from unittest.mock import MagicMock, patch

from project.gateway.code import onStartup, onUpdate


def test_startup_imports_udts() -> None:
	with ExitStack() as stack:
		if find_spec("library.seed"):  # the 8.1 seed, which an 8.3-only project hasn't got
			stack.enter_context(patch("library.seed.applyFile"))
		importAll = MagicMock()
		stack.enter_context(patch("project.gateway.code.importAll", importAll))
		onStartup()
	importAll.assert_called_once_with("library")


# ignite: 8.1 only


def test_startup_seeds_then_imports_udts() -> None:
	order = MagicMock()
	with (
		patch("library.seed.applyFile", order.applyFile),
		patch("project.gateway.code.importAll", order.importAll),
	):
		onStartup()
	assert [name for name, _, _ in order.mock_calls] == ["applyFile", "importAll"]


def test_startup_continues_when_the_seed_fails() -> None:
	with (
		patch("library.seed.applyFile", side_effect=RuntimeError("bad driver")),
		patch("project.gateway.code.importAll") as importAll,
		patch("project.gateway.code.LOGGER") as logger,
	):
		onStartup()
	importAll.assert_called_once_with("library")
	logger.error.assert_called_once()


# ignite: end 8.1


def test_update_exports_udts_and_survives_failures() -> None:
	with patch("project.gateway.code.exportAll") as exportAll:
		onUpdate("admin", None)
		exportAll.assert_called_once_with("library")
		exportAll.side_effect = RuntimeError("read-only")
		with patch("project.gateway.code.LOGGER") as logger:
			onUpdate("admin", None)
		logger.warn.assert_called_once()
