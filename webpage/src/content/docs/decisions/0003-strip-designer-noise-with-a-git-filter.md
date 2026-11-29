---
title: "0003: Strip the Designer's noise with a git filter"
order: 3
description: A clean filter removes timestamps, actors and signatures from resource.json before it reaches git.
---

**Status:** Accepted

## Context

The Designer writes a `resource.json` beside each project resource. Besides what matters, it records who last saved the resource, when, and a signature over its contents. Saving a view without changing it rewrites those fields, so diffs fill with noise, reviews miss real changes, and two people saving the same resource conflict.

## Decision

`scripts/sanitise.py` runs as a git clean filter on `resource.json`, removing the Designer's bookkeeping before a file is staged. `scripts/setup-git.sh` (or `setup-git.ps1`) enables it once per clone. CI and the agent harness run it in `--check` mode, so an unfiltered file fails.

## Consequences

- **Diffs show only real changes,** and saving a resource without changing it changes nothing in git.
- **Every clone has to run the setup script once.** A clone without the filter commits noisy files, which the `--check` in CI catches.
- **The filter has to keep up with the Designer.** A field a new Ignition release adds has to be added to the sanitiser and its tests (`scripts/tests`).

## Alternatives considered

- **Accept the noise.** Every review would have to ignore metadata changes by eye.
- **Strip the fields in a pre-commit hook.** A hook rewrites the working copy and only runs where it's installed; a filter changes only what git stores.
