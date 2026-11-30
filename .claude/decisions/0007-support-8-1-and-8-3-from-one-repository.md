# 0007: Support Ignition 8.1 and 8.3 from one repository

**Status:** Accepted

## Context

Ignition 8.3 changed how gateways are configured (a REST API, and configuration as files) and how project event scripts are stored. Many systems still run 8.1 and will move to 8.3 over time. Two repositories, one per line, would drift apart and double every change.

## Decision

One repository serves both lines:

- **The projects are shared.** Event scripts are written in 8.3's format, and `scripts/generate-event-scripts.sh` builds 8.1's `data.bin` from them.
- **One Dockerfile** takes `IGNITION_VERSION`; `gateway/base/<line>/Dockerfile` pins each line's release.
- **The modules branch on `ignition_version`:** 8.3 gets an API key and the `resources` module; 8.1 gets the seed environment.
- **CI checks both** on every change: the script checks against each line's API stubs, and an image per line.

## Consequences

- **A team on 8.1 can adopt the template now,** and move the template to 8.3 by changing one variable and one image tag. Moving a production gateway is a separate migration: 8.1 to 8.3 is one-way, and the gateway's own configuration has to be carried over, so plan it with a backup and a staging run.
- **Every change is tested against both lines,** which costs CI time and catches incompatibilities early.
- **Some features are 8.3-only,** such as configuration through the API and the historian resource, and the docs say so where they apply.
- **The 8.1 support has a horizon.** When 8.1 is no longer needed, removing it is a contained change: the seed, the `data.bin` generator and the `ignition81` groups.

## Alternatives considered

- **A branch per line.** Every change would need cherry-picking, and the lines would diverge.
- **8.3 only.** Simpler, but it leaves out the teams who most need a path to 8.3.
