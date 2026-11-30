---
title: Scaling out
order: 5
description: When a redundant pair isn't enough, and what changes to run this template as frontend and backend gateways.
---

The reference environment runs one redundant pair ([decision 0006](https://github.com/apollogeddon/ignition-demo/blob/main/docs/decisions/0006-failover-as-the-reference-architecture.md)). This guide covers the other architecture the [Ignition Helm charts](https://apollogeddon.github.io/ignition-helm/) support, **scaleout**, and what moving this template to it involves. The template doesn't include a scaleout environment yet, so treat this as a design to start from, not a tested recipe.

## When to scale out

Stay with a pair unless one of these is true:

- **User load and device load compete.** Many concurrent Perspective sessions slow tag polling or history, or a burst of device traffic slows the screens.
- **The user load varies.** Shift changes or dashboards on many screens need more gateways at some hours than others.
- **Users and devices sit in different network zones.** The gateways that talk to PLCs shouldn't be reachable from the office network, or the other way round.

Scaleout costs more gateways to run and license, a Gateway Network between tiers, and projects split by tier.

## The architecture

```mermaid
flowchart LR
    Users[Users] --> Ingress
    Ingress --> FE1[Frontend 1]
    Ingress --> FE2[Frontend 2]
    FE1 -- Gateway Network --> BE[Backend pair]
    FE2 -- Gateway Network --> BE
    BE --> Devices[Devices]
    BE --> DB[(PostgreSQL)]
    FE1 --> DB
    FE2 --> DB
```

- **Backend gateways** run devices, tags, alarms and tag history. They can be a redundant pair (`backend.redundancy.enabled`), with users routed to the active one (`backend.activeRouting`).
- **Frontend gateways** serve Perspective sessions. They read tags and history from the backend over the Gateway Network, through remote tag and history providers. They keep no state, so they scale: a fixed `frontend.redundancy.replicas`, or a HorizontalPodAutoscaler with `frontend.hpa`.
- **The chart sets up the Gateway Network:** cert-manager issues each tier's certificates from a CA the chart creates, and the frontends connect to the backend.

## What changes in this template

### 1. The gateway module

`cluster/modules/gateway` installs `ignition-failover`. A scaleout environment needs a module that installs `ignition-scaleout` instead. Most of what the [gateway module sets](../../components/cluster/#what-the-gateway-module-sets-and-why) carries over, once for each tier:

| Failover module | Scaleout |
| --- | --- |
| `ignition.existingSecret` | `frontend.existingSecret` and `backend.existingSecret`, one Secret per tier |
| `redundancy` and `activeRouting` | `backend.redundancy` and `backend.activeRouting`; frontends aren't redundant, there are just more of them |
| The gateway's probes, resources and `emptyDir` limits | Set per tier: frontends need less memory but start more often |
| NetworkPolicies | Per tier: the ingress reaches the frontends, the frontends reach the backend's Gateway Network port, and nothing else reaches the backend |
| Nightly backup | The backend only: frontends hold nothing to restore |

### 2. The projects

Gateway-scoped scripts run on every gateway that has the project. Here, the `process` timer would run on every frontend as well as the backend, each writing its own tags. Split the projects by tier:

- **A backend project:** the gateway events, the `process` timer, message handlers and the tag change scripts.
- **The Perspective project, on the frontends:** the views, and the scripts they call.
- **`library`, inherited by both:** shared code, as now.

Both can still ship in one image ([decision 0001](https://github.com/apollogeddon/ignition-demo/blob/main/docs/decisions/0001-bake-projects-into-the-image.md)), with each tier's `-Dignition.projects.dir` pointing at its own folder, or as two images.

### 3. Tag paths in the views

The views bind to `[default]Assets/<area>/<asset>`. On a frontend, those tags live in a remote tag provider. Make the provider a parameter, for example a session property the views build their paths from, so the same views run in both architectures.

### 4. Gateway resources

Each tier needs its own `resources` configuration (the `config` stage):

| Resource | Backend | Frontend |
| --- | --- | --- |
| Database connection | Yes | Yes, as named queries run on the gateway serving the session |
| SQL historian | Yes, it stores history | No: a remote history provider reads the backend's |
| Alarm journal | Yes | No |
| Remote tag and history providers | No | Yes, pointing at the backend |

The [Ignition provider](https://apollogeddon.github.io/ignition-tofu/) manages database connections, historians, journals and tag providers, but its `ignition_tag_provider` takes only a name and a type: it can't yet set a remote provider's gateway and source. Until it can, create the frontends' remote providers another way, such as in the gateway's configuration files, and say so in your decision record.

### 5. Sessions and scaling

- **Session affinity:** the chart sets the frontend Service's `sessionAffinity` to `ClientIP` when there's more than one frontend, so a session stays on one gateway. Behind a proxy or load balancer, configure affinity there too.
- **Scaling down ends sessions** on the frontends it removes. Scale down slowly, as the chart's `frontend.hpa.behavior` comment suggests.
- **Starting takes minutes,** so scale up before the load arrives, or keep enough minimum replicas.

### 6. Tests

Extend `scripts/e2e-check.sh` for the new tier: every frontend is Ready and connected to the backend over the Gateway Network, a page's tags read through the remote provider, and history reads from the backend.

## Hub and spoke

A related pattern puts an **edge gateway** at each site, running its own devices and storing history locally if the link drops, with a central gateway collecting from all of them over the Gateway Network. The same practices apply: each edge gateway is built from an image, configured as code, and has a backup. It isn't in this template; record the choice in a decision record if you take it.
