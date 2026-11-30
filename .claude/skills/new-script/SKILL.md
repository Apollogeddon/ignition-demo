---
name: new-script
description: Add a script module to an Ignition project (a package under script-python with its __init__.py, resource.json and a unit test), following the Jython 2.7 conventions. Use when asked to add project logic, a script library module, or a function a view or gateway event will call.
---

1. **Scaffold it** from `projects/`, so the layout, resource.json and test file are right:

   ```sh
   cd projects
   uv run poe scaffold module <project> <name>     # e.g. project pumps → project.pumps
   ```

   It refuses to overwrite. A function inside an existing module needs no scaffold: add it to that `code.py`.
2. **Write the logic** in `<project>/src/ignition/script-python/<project>/<name>/code.py`, by the rules in `projects/README.md` (Script conventions):
   - Jython 2.7: no f-strings, no annotations (`# type:` comments, type-only imports under `if MYPY:`), `.format()` for strings; keep unicode values out of log lines.
   - Import gateway functions directly (`from system.db import execQuery`), and run named queries through `library.db.namedQuery`.
   - Shape data for the view here (plain dicts and lists, down to the text and the `Hmi/*` class each value takes), so the view holds no logic and the test covers it. Reuse `library`'s modules (`projects/library/README.md`: `db`, `data`, `format`, `history`, `log`) rather than writing your own.
3. **Test it** in `<project>/tests/test_<name>.py`: call the functions directly, with `system.*` mocked by `conftest.py` and `unittest.mock.patch` for anything else.
4. **Check:** `uv run poe lint`, `uv run poe type`, `uv run poe compat`, `uv run poe test`. CI also runs the 8.1 stubs: if the module touches an API that differs between lines, run the 8.1 tests too (`/validate`, projects).
5. On a running develop gateway the module is live within 10 seconds (the project scan), so a view or event can call it straight away.
