"""ignite.toml: the template a project came from, and each framework file as ignite last wrote it."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

FILE = "ignite.toml"

HEADER = """\
# Written by ignite (https://apollogeddon.github.io/ignition-demo/): don't edit by hand.
#
# [template] is the Ignition template this project came from; `ignite sync` updates the framework files to a
# newer ref. [managed] has each framework file's hash as ignite last wrote it, so sync can tell a file you
# haven't touched (updated) from one you have (reported, and left alone unless --force).
"""


@dataclass
class State:
    source: str
    ref: str
    commit: str
    name: str
    example: str
    managed: dict[str, str] = field(default_factory=dict)
    # the Ignition lines the project supports; a project without 8.1 has none of its files
    lines: tuple[str, ...] = ("8.1", "8.3")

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
            lines=tuple(project.get("lines", ("8.1", "8.3"))),
        )

    def save(self, root: Path) -> None:
        # json.dumps gives TOML-compatible basic strings for every value and key here
        lines = [HEADER, "[template]"]
        lines += [
            f"{key} = {json.dumps(value)}"
            for key, value in (("source", self.source), ("ref", self.ref), ("commit", self.commit))
        ]
        lines += ["", "[project]", f"name = {json.dumps(self.name)}", f"example = {json.dumps(self.example)}"]
        lines += [f"lines = {json.dumps(list(self.lines))}"]
        lines += ["", "[managed]"]
        lines += [f"{json.dumps(path)} = {json.dumps(digest)}" for path, digest in sorted(self.managed.items())]
        (root / FILE).write_text("\n".join(lines) + "\n")
