---
title: "0006: A redundant pair as the reference architecture"
order: 6
description: The reference environment runs ignition-failover, a Master and Backup pair with active routing.
---

**Status:** Accepted

## Context

The [Ignition Helm charts](https://apollogeddon.github.io/ignition-helm/) offer two architectures: **failover**, one gateway or a Master/Backup pair serving both devices and users, and **scaleout**, separate frontend gateways for users and backend gateways for devices, connected over the Gateway Network.

## Decision

The reference environment runs `ignition-failover` as a redundant pair, with `activeRouting` sending users to the active gateway only.

## Consequences

- **High availability with the fewest moving parts:** two gateways, one Service, no Gateway Network routing between tiers.
- **It fits a typical single-site system,** and the demo's own: a small plant model and a handful of users.
- **User load and device load share a gateway.** A system with many concurrent Perspective sessions, or heavy device traffic, should look at scaleout.
- **The projects run on both gateways,** baked into the same image ([0001](../0001-bake-projects-into-the-image/)), so a failover changes nothing about what users see.

## Alternatives considered

- **Scaleout.** It separates user load from device load and scales the frontend horizontally, at the cost of a Gateway Network between tiers, remote tag providers, and more gateways to run and license. The chart supports it; this template doesn't yet include an environment for it, but [Scaling out](../../guides/scaling-out/) covers what moving to it involves.
- **A single gateway.** Simplest, and enough for development; the pair costs one more gateway and buys a failover measured in seconds.
