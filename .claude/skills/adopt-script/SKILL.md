---
name: adopt-script
description: Bring scripts written in the Designer (or copied from another Ignition project) into this template's checks, with poe adopt, then improve them file by file. Use when the user pastes or imports an existing Ignition script, project or script library, or the checks fail across scripts that came from the Designer.
---

1. **Place the code** as a script package: `projects/<project>/src/ignition/script-python/<project>/<name>/code.py`, with its `resource.json` (a pasted script: `uv run poe scaffold module <project> <name>` and replace its `code.py`). A whole project goes in `projects/<name>/src`, and in the `# ignite: projects` blocks (`ignite sync` writes them in a project made with ignite).
2. **See what it needs**, then apply it, in `projects/`:

   ```sh
   uv run poe adopt --check       # lists the changes, makes none
   uv run poe adopt --baseline    # import system, __init__.py and resource.json, then the baselines
   ```

   `--baseline` records what ruff still finds as a `# ruff: noqa: <codes>` line at the top of each file, and what basedpyright finds in `.basedpyright/baseline.json`. Show the user the result; commit it as its own change, so a review can tell adoption from real edits.
3. **Run the checks:** `uv run poe lint`, `type`, `compat` and `test`. `compat` isn't baselined: a script that isn't valid Jython 2.7 (an f-string, a Python 3 module) has to be fixed.
4. **Improve file by file**, when the user asks or a file is touched anyway: fix what its `# ruff: noqa` line names, delete the line, and run `uv run basedpyright --writebaseline` to shrink the type baseline. Prefer the conventions in `projects/README.md` (direct imports such as `from system.tag import readBlocking`, type comments, `.format()`), and add a test for what you change.
5. Scripts inside views (transforms, events, handlers) aren't adopted: `uv run poe views` checks them, and its findings need fixing in the view.
