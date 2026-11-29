---
title: "0005: Deploy in two stages, with encrypted state in the cluster"
order: 5
description: Each environment applies infra, then config; both keep encrypted state in a Kubernetes Secret.
---

**Status:** Accepted

## Context

The Ignition provider connects to a running gateway, but the gateway itself is created by the same deployment. A single OpenTofu root module can't configure a provider from a resource it hasn't created yet. The state also holds every generated password and the API key, so where it lives and who can read it matters.

## Decision

Each environment has two root modules, applied in order:

1. **`infra`** installs the platform (namespace, database, backups) and the gateway, with the kubernetes and helm providers.
2. **`config`** reads `infra`'s outputs from its state and configures the running gateway with the Ignition provider ([0002](../0002-configure-gateways-through-the-api/)).

Both use the kubernetes backend: state in a Secret, locked by a Lease, in a `tofu-state` namespace. State and plans are encrypted with a passphrase (`TF_VAR_state_passphrase`).

## Consequences

- **Each stage is small and plans cleanly,** with no provider configured from unknown values.
- **No external state service is needed;** the cluster that runs the gateway holds its state.
- **Reading the state needs both cluster access and the passphrase.** A leaked kubeconfig alone doesn't reveal the passwords.
- **Losing the passphrase loses the state.** Store it like any other root secret.
- **A deploy is two applies.** The `deploy` pipeline and the `/deploy-k3s` skill run them in order, and `config` needs `infra`'s outputs to exist.

## Alternatives considered

- **One stage, applied twice with `-target`.** Fragile, and OpenTofu itself warns against routine use of `-target`.
- **State in an object store.** A good choice where one exists; the kubernetes backend keeps the reference environment self-contained.
