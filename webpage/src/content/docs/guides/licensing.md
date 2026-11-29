---
title: Licensing
order: 6
description: Running a trial, licensing a gateway from code, and what changes when gateways run in Kubernetes.
---

A gateway built from this template runs Ignition's two-hour trial until it's licensed. This page covers the trial, the two ways the template licenses a gateway from code, and what Kubernetes changes about both. Your license agreement with Inductive Automation decides what you may run; check it, and ask them where it's unclear.

## The trial

An unlicensed gateway runs a trial that stops its modules after two hours, until someone resets it.

- **The develop stack** runs the trial. Reset it from the gateway's web interface when it expires.
- **The trial keepalive** (`gateway/trial-keepalive.sh`, on with `GATEWAY_TRIAL_KEEPALIVE=true`) resets the trial each time it expires, so a demo or a test environment keeps running unattended. It's for demo and trial environments only: never turn it on for a site that runs anything real, which needs a license.

## Licensing from code

The `gateway` module takes two sensitive inputs, which reach the gateway in its Secret as the environment variables the Ignition image reads on start:

| Input | Variable | What it's for |
| --- | --- | --- |
| `license_key` | `IGNITION_LICENSE_KEY` | The license key the gateway activates |
| `activation_token` | `IGNITION_ACTIVATION_TOKEN` | The token for a **leased** license key |

Pass both as `TF_VAR_license_key` and `TF_VAR_activation_token` when you apply the `infra` stage ([Cluster](../../components/cluster/#4-infra)), never in a file. The module hashes its Secret into the pods' annotations, so a new key rolls the gateways onto it, one at a time.

## Why a leased license suits Kubernetes

A traditional activation ties a license to the machine it was activated on. In Kubernetes a gateway's pod is replaced on every upgrade, node failure or rollout, and each replacement can look like a new machine.

A **leased** license instead checks out a lease from Inductive Automation's licensing server while the gateway runs, and gives it back when it stops, so replacing a pod doesn't use up an activation. That makes it the better fit here:

- **Each running gateway holds a lease.** A redundant pair is two gateways; check how many your license allows.
- **The gateways need outbound HTTPS** to the licensing server. This template's NetworkPolicies restrict only what reaches the gateways, not what they reach. If you add egress rules, allow the licensing server.
- **A gateway that can't renew its lease** falls back to the trial once the lease runs out. Watch for that in your monitoring.

## In the develop stack

The develop stack runs the trial by default. To try a license there, put the two variables in a second Compose file whose name ends in `.local.yml`, which git ignores:

```yaml
# develop/license.local.yml
services:
  gateway:
    environment:
      IGNITION_LICENSE_KEY: "<license key>"
      IGNITION_ACTIVATION_TOKEN: "<activation token, for a leased key>"
```

```sh
docker compose -f develop/docker-compose.yml -f develop/license.local.yml up -d
```
