---
title: "0004: Test project scripts under CPython against the Ignition API"
order: 4
description: Project scripts are linted, type-checked and unit tested with Python tooling, with system.* mocked.
---

**Status:** Accepted

## Context

Ignition runs project scripts on Jython 2.7 inside the gateway. Testing them there needs a running gateway and is slow, so in practice scripts get tested by clicking through the views. Errors reach the gateway, and refactoring is risky.

## Decision

Scripts are developed with Python tooling and kept valid Jython 2.7:

- **Lint and format** with ruff, using [forgepy](https://github.com/apollogeddon/forgepy)'s Jython base configuration.
- **Type-check** with basedpyright against `ignition-api-stubs`, for 8.1 and 8.3 separately, using type comments, which Jython ignores.
- **Check compatibility** with vermin and `forgepy check-jython`: no Python 3 syntax or imports.
- **Unit test** with pytest, with every `system.*` module mocked by `projects/conftest.py`, so scripts import exactly as they do in the gateway.

## Consequences

- **Feedback in seconds,** before a gateway is involved, on every pull request.
- **Calls to the gateway API are type-checked** against the real signatures for each release line.
- **Scripts follow conventions** the tooling needs: an `__init__.py` re-exporting each `code.py`, type comments, type-only imports under `if MYPY:`.
- **The mocks aren't the gateway.** Behaviour that only shows in Jython or against a real gateway, such as unicode handling or a query's real result, needs the image smoke test and the end-to-end tests.

## Alternatives considered

- **Test only in a running gateway.** Accurate, but slow enough that it isn't done on every change.
- **Ignition's own script console.** Useful by hand, not repeatable in CI.
