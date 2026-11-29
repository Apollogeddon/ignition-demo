---
title: "0002: Configure gateway resources through the API with OpenTofu"
order: 2
description: On 8.3, database connections, journals, providers and users come from OpenTofu through the gateway's REST API.
---

**Status:** Accepted

## Context

A gateway's resources (database connections, alarm journals, historian providers, user sources, identity providers, audit and email profiles) differ between environments: hosts, credentials and addresses change from develop to production. They're also where most hand-made drift happens, as they're easy to change in the gateway's web interface.

Ignition 8.3 has a REST API for its configuration. 8.1 has none.

## Decision

On 8.3, the `resources` module (`cluster/modules/resources`) creates these resources through the REST API with the [Ignition provider](https://apollogeddon.github.io/ignition-tofu/), as the `config` stage of each environment. The develop stack applies the same module from `develop/config`.

On 8.1, the gateway seeds the same resources itself on start from `gateway/seed/seed.json`, through its startup event.

## Consequences

- **Environment settings stay out of the image.** One image runs everywhere; each environment's OpenTofu supplies its own hosts and credentials.
- **Changes are planned and reviewed.** A plan shows exactly what will change on the gateway before anything does.
- **Drift is visible.** A resource changed by hand shows in the next plan, and the apply puts it back.
- **The gateway must be running first,** which is why deployment has two stages ([0005](../0005-two-stage-deployment/)).
- **The API needs a key, and the key needs TLS.** The gateway installs its key from a Secret on start (`gateway/api-token.sh`), and the module refuses a plan that would send the key over plain HTTP.
- **8.1 has a weaker loop:** the seed applies on start, but nothing detects a later change.

## Alternatives considered

- **Bake the configuration into the image,** as 8.3 stores it as files. Environment-specific values and secrets would then be in the image, so each environment would need its own image.
- **Configure by hand and back up.** Fast to start, but unreviewed, and every environment drifts.
- **A gateway backup per environment.** The same drawbacks as a hand-made configuration, in an opaque archive.
