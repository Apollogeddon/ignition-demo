# 0011: Production on one Docker host, as an init choice

**Status:** Accepted

## Context

The template deployed production only to Kubernetes, with a redundant pair as the reference architecture ([0006](0006-failover-as-the-reference-architecture.md)). Many Ignition sites run one gateway on one server, with no cluster and no one to run one. They used the develop stack in production, which accepts the EULA for the user, mounts the projects live and has no TLS, or they wrote their own Compose file. Either way they lost the template's guarantees: the image as the release, the configuration as code, the backups, and the checks.

## Decision

`ignite init --deploy compose` makes a project whose production is `compose/`, one Docker host running:

- the released gateway image, with nothing built on the host or mounted live;
- Caddy for TLS, with Let's Encrypt or its own CA, HTTP redirected and HSTS;
- PostgreSQL, or an external database;
- a one-shot `config` service that applies the same `resources` module as Kubernetes;
- nightly gateway and database backups.

Everything secret, and the EULA, comes from `compose/.env`, which the user writes. CI's `e2e (compose)` brings the stack up and checks it as a user would. It runs one gateway: `--deploy compose` needs `--single-gateway`.

## Consequences

- **A site without a cluster gets the template's guarantees:** a released image, configuration as code shared with Kubernetes, backups, and a stack CI proves on every change.
- **No failover:** an upgrade or a host failure stops the gateway. The docs say so, and point to Kubernetes, even a single-node k3s, for a pair.
- **No deploy pipeline:** the host runs `docker compose up -d` against a checkout of a release. Deploying from CI over SSH is left to the project.
- **The template keeps two production stacks,** and a change to what the gateway needs touches both. `e2e (compose)` and the Kubernetes e2e catch one that's forgotten.
- **Kubernetes stays the default and the reference,** and a project's choice is recorded in `ignite.toml`, so sync never adds the other stack's files.

## Alternatives considered

- **The develop stack in production,** with notes. Its live mounts, its accepted EULA and its plain HTTP are right for development and wrong for production, and one file can't be both.
- **A redundant pair on Compose:** both gateways on one host protect against little, and redundancy across hosts is the cluster's job.
- **A single-node k3s instead:** the honest recommendation for a pair, and still in the docs. But it asks a site to learn Kubernetes to run one gateway.
- **Docker Swarm or Nomad:** each is another orchestrator to learn and to test, for what Compose plus a restart policy covers on one host.
