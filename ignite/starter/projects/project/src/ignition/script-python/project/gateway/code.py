"""Gateway event entry points (called from the project's gateway events).

The event scripts themselves are one line each, the same on 8.1 and 8.3, and
everything they do lives here where it can be tested.
"""

import traceback

from java.lang import Throwable
from library.udts import exportAll, importAll
from system.util import getLogger

LOGGER = getLogger("app.project.gateway")

# the projects whose udts/ folders hold UDT definitions to import
UDT_PROJECTS = ("library",)

MYPY = False
if MYPY:
	from typing import Any


def onStartup():
	# type: (...) -> None
	"""Seed the gateway (8.1), then import the UDT definitions.

	On 8.1 the gateway configuration (database connection, journal, users, ...)
	comes from the image's seed spec; 8.3 gets it from OpenTofu through the REST
	API and the seed does nothing.
	"""
	# ignite: 8.1 only
	try:
		from library.seed import applyFile

		applyFile()
	except (Exception, Throwable) as e:  # noqa: BLE001 - startup carries on without the seed
		LOGGER.error("Gateway seed not applied: {}".format(e))
		LOGGER.debug(traceback.format_exc())
	# ignite: end 8.1
	for project in UDT_PROJECTS:
		importAll(project)


def onUpdate(
	actor,  # type: Any
	_resources,  # type: Any
):
	# type: (...) -> None
	"""Write the UDT definitions back to the project files after a project save.

	In develop, where the project folders are mounted, this turns UDT edits made
	in the Designer into file changes to commit (save the project after editing
	tags). Elsewhere the files are the image's and the write is harmless.
	"""
	try:
		for project in UDT_PROJECTS:
			exportAll(project)
	except (Exception, Throwable) as e:  # noqa: BLE001 - a failed export mustn't break the save
		LOGGER.warn("UDT definitions not exported after a save by {}: {}".format(actor, e))
