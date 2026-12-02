# Decision records

A decision record captures one significant choice: the situation, what was decided, what follows from it, and what else was considered. Code shows *what* a system does; these say *why*, so a team adopting this template can change a decision knowing what it was for, instead of rediscovering it.

## Records

- [0001: Bake the projects into the gateway image](0001-bake-projects-into-the-image.md)
- [0002: Configure gateway resources through the API with OpenTofu](0002-configure-gateways-through-the-api.md)
- [0003: Strip the Designer's noise with a git filter](0003-strip-designer-noise-with-a-git-filter.md)
- [0004: Test project scripts under CPython against the Ignition API](0004-test-scripts-under-cpython.md)
- [0005: Deploy in two stages, with encrypted state in the cluster](0005-two-stage-deployment.md)
- [0006: A redundant pair as the reference architecture](0006-failover-as-the-reference-architecture.md)
- [0007: Support Ignition 8.1 and 8.3 from one repository](0007-support-8-1-and-8-3-from-one-repository.md)
- [0008: Gateway metrics from its REST API, through json_exporter](0008-metrics-from-the-gateway-api.md)
- [0010: Two looks, HMI and web, from one set of views](0010-two-looks-from-one-set-of-views.md)
- [0011: Production on one Docker host, as an init choice](0011-production-on-one-docker-host.md)
- [0012: SQL Server and MySQL as database engines, external in production](0012-sql-server-and-mysql-as-external-engines.md)
- [0013: The repository's own tooling through uv, not npm](0013-repository-tooling-through-uv.md)
<!-- ignite: template -->
- [0009: Adopt by template, kept current by a sync CLI](0009-a-template-with-a-sync-cli.md)
<!-- ignite: end -->

## When to write one

Write a record when a change:

- sets a pattern other changes will follow, such as where a kind of setting lives;
- is hard to reverse, such as how state is stored;
- rules out an obvious alternative, which someone will otherwise propose again.

A bug fix or a routine update doesn't need one.

## How

1. Copy the template below to `.claude/decisions/NNNN-short-title.md`, with the next number, and add it to the list above.
2. Open it in the same pull request as the change it explains.
3. Never rewrite an accepted record's decision. To change one, write a new record, and set the old one's status to *Superseded by NNNN*.

```markdown
# NNNN: The decision, as a short sentence

**Status:** Proposed | Accepted | Superseded by NNNN

## Context

The situation and the forces at play: what had to be decided, and why then.

## Decision

What was decided, stated plainly.

## Consequences

What follows, good and bad: what gets easier, what gets harder, and what now has to be done differently.

## Alternatives considered

Each option not taken, and why.
```
