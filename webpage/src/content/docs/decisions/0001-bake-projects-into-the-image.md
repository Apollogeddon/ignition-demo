---
title: "0001: Bake the projects into the gateway image"
order: 1
description: The projects ship inside the gateway image, not through the Designer or the API.
---

**Status:** Accepted

## Context

An Ignition project can reach a gateway in several ways: edited live in the Designer, imported from a `.zip`, restored with a gateway backup, or loaded from a folder the gateway scans. In a redundant pair, the Backup also receives projects from the Master through redundancy sync. Each path that can change a project is one more way for two gateways, or a gateway and the repository, to disagree.

## Decision

The gateway image contains the projects. `gateway/Dockerfile` copies `projects/*/src` to `/usr/local/bin/ignition/assets/projects`, and the gateway starts with `-Dignition.projects.dir` pointing there, scanning for changes every 60 seconds (10 in the develop stack).

## Consequences

- **The image tag describes the projects completely.** Two gateways on the same tag run the same projects, Master and Backup included, whatever the state of redundancy sync.
- **Shipping a project is shipping an image,** with the image's checks: the smoke test, the scan and the end-to-end tests.
- **Rolling back is deploying the previous tag.**
- **Designer edits on a deployed gateway are lost on the next restart.** Development happens in the develop stack, where the project folders are mounted live, and changes reach a gateway only through a commit.
- **An image rebuild is needed for any project change,** including a one-line script fix. CI builds and publishes it on every push to `main`.

## Alternatives considered

- **Push projects through the gateway's API at deploy time.** It would separate project releases from image releases, but a gateway would no longer be fully described by its tag, and a failed or partial push leaves it in a state nothing records.
- **Restore a gateway backup.** A `.gwbk` carries configuration and secrets along with the projects, and diffs as an opaque archive.
- **Mount the projects from a volume.** It avoids the rebuild, but the volume becomes a second source of truth that each environment has to keep in step with the repository.
