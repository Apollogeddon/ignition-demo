"""ignite.toml: the template a project came from, and each framework file as ignite last wrote it."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from ignite.template import DEFAULT_CHOICES, Choices

FILE = "ignite.toml"

HEADER = """\
# Written by ignite (https://apollogeddon.github.io/ignition-demo/): don't edit by hand.
#
# [template] is the Ignition template this project came from; `ignite sync` updates the framework files to a
# newer ref. [managed] has each framework file's hash as ignite last wrote it, so sync can tell a file you
# haven't touched (updated) from one you have (reported, and left alone unless --force). [project] has
# what it was made for (`ignite init`'s choices); sync keeps the framework files to them.
"""


@dataclass
class State:
    source: str
    ref: str
    commit: str
    name: str
    example: str
    managed: dict[str, str] = field(default_factory=dict)
    # what the project was made for: Ignition lines, where production runs, the gateways and the database
    choices: Choices = DEFAULT_CHOICES

    @property
    def lines(self) -> tuple[str, ...]:
        return self.choices.lines

    @classmethod
    def load(cls, root: Path) -> State:
        path = root / FILE
        if not path.is_file():
            from ignite.template import IgniteError  # noqa: PLC0415 - avoids a cycle at import

            raise IgniteError(f"{path} isn't there: run ignite in a project made with `ignite init`")
        data = tomllib.loads(path.read_text())
        template, project = data["template"], data["project"]
        return cls(
            source=template["source"],
            ref=template["ref"],
            commit=template["commit"],
            name=project["name"],
            example=project["example"],
            managed=dict(data.get("managed", {})),
            # a project made before a choice existed has the template's default for it
            choices=Choices(
                lines=tuple(project.get("lines", DEFAULT_CHOICES.lines)),
                deploy=project.get("deploy", DEFAULT_CHOICES.deploy),
                gateways=int(project.get("gateways", DEFAULT_CHOICES.gateways)),
                database=project.get("database", DEFAULT_CHOICES.database),
                external_database=bool(project.get("external_database", DEFAULT_CHOICES.external_database)),
            ),
        )

    def save(self, root: Path) -> None:
        # json.dumps gives TOML-compatible basic strings for every value and key here
        lines = [HEADER, "[template]"]
        lines += [
            f"{key} = {json.dumps(value)}"
            for key, value in (("source", self.source), ("ref", self.ref), ("commit", self.commit))
        ]
        lines += ["", "[project]", f"name = {json.dumps(self.name)}", f"example = {json.dumps(self.example)}"]
        choices = self.choices
        lines += [f"lines = {json.dumps(list(choices.lines))}", f"deploy = {json.dumps(choices.deploy)}"]
        lines += [f"gateways = {choices.gateways}", f"database = {json.dumps(choices.database)}"]
        lines += [f"external_database = {json.dumps(choices.external_database)}"]
        lines += ["", "[managed]"]
        lines += [f"{json.dumps(path)} = {json.dumps(digest)}" for path, digest in sorted(self.managed.items())]
        (root / FILE).write_text("\n".join(lines) + "\n")
