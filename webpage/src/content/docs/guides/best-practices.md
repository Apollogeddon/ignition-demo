---
title: Practices
order: 4
description: The practices this template follows for running Ignition as code, why, and where each one lives.
---

This template is one way to run Ignition as code, not the only one: Inductive Automation's own guidance for 8.3 takes a different route for gateway configuration (see [gateway configuration](#gateway-configuration)). Each practice below says what it is, why it's there, and where the repository implements it, so you can adopt it as-is or change it knowing what it was for.

The practices fit best a Perspective application on 8.3, built by a team that works in pull requests and deploys to Kubernetes. The script checks, the resource sanitiser and the review workflow apply to any Ignition project; the image and cluster practices assume containers.

## Principles

1. **Everything covered is code.** A gateway is rebuilt from the repository rather than configured by hand, for everything [listed below](#not-covered-yet) as covered. If a setting matters, it's in a file and reviewed.
2. **One owner per setting.** Each setting has exactly one place that manages it: the image, the Helm chart or OpenTofu ([Architecture](../architecture/#who-owns-what)). Two owners means one silently overwrites the other.
3. **Immutable releases.** What runs is a versioned artifact. Changing a gateway means shipping a new one, and rolling back means running the previous one.
4. **Checks before review.** Every change is formatted, linted, type-checked and tested before a person reads it, so review is about intent.
5. **Safe by default.** No default passwords, no secrets in git, no infrastructure change without a person confirming it. The [security baseline](../security/) lists every control and what checks it.

## Projects

| Practice | Why | Here |
| --- | --- | --- |
| Shared code lives in an inheritable project | Scripts, styles, views and UDT definitions are written once and reused, and the application project stays small | `projects/library/`, inherited by `projects/project/` |
| Logic lives in script libraries, not in view bindings or event scripts | Library code can be tested, typed and reused; a binding is only reachable through the Designer | `projects/*/src/ignition/script-python/`; views call `library.*` and `project.*` |
| Commit the files the Designer writes, without its noise | Diffs show real changes, not timestamps, actors and signatures | `scripts/sanitise.py`, enabled as a git filter by `scripts/setup-git.sh` |
| Test scripts under CPython against the Ignition API | A broken script is found in seconds, before it reaches a gateway | `projects/conftest.py` mocks `system.*`; `uv run poe test` |
| Keep scripts valid Jython 2.7 | The gateway runs Jython 2.7: no f-strings, no annotations, no Python 3 imports | `uv run poe compat` (vermin and `forgepy check-jython`), type comments ([conventions](../../components/projects/)) |
| Type-check against the gateway's own API | Calls to `system.*` are checked against the real signatures, per Ignition version | basedpyright with `ignition-api-stubs` for 8.1 and 8.3 |
| Log through named loggers, at the right level | A gateway's logs stay readable, and one module's logging can be turned up alone | `demo.<project>.<module>` loggers, routine progress at DEBUG |
| Parametrise every named query | Values never become SQL text | `projects/project/src/ignition/named-query/` |

## The gateway image

| Practice | Why | Here |
| --- | --- | --- |
| Bake the projects into the image | The tag a gateway runs fully describes its projects; Master and Backup can't differ | `gateway/Dockerfile` |
| One Dockerfile, one build argument per Ignition line | 8.1 and 8.3 are built and tested the same way | `IGNITION_VERSION`; `gateway/base/<line>/Dockerfile` pins each release for Dependabot |
| Pin the deployed image by digest, not a moving tag | A restart can't silently change what runs | the `gateway` module's image input; `<version>-sha-<commit>` tags |
| Smoke-test the image before publishing it | A gateway that doesn't start never reaches a cluster | `gateway/tests/smoke.sh`, in CI's `docker / test` |

## Gateway configuration

| Practice | Why | Here |
| --- | --- | --- |
| Configure gateway resources through the API, from code | Database connections, journals, providers and users are reviewed and reproducible | `cluster/modules/resources` with the Ignition provider, on 8.3 |
| Seed what an older gateway can't take through an API | 8.1 has no configuration API, but its settings still come from the repository | `gateway/seed/seed.json`, applied by the startup event |
| Apply in two stages: platform, then configuration | The provider can only connect once the gateway runs, and each stage stays small | `cluster/environments/k3s/{infra,config}` |
| Don't change a deployed gateway in the Designer | The next restart discards it; changes go through the develop stack and a commit. A team has to be able to live with this: even a hotfix is a branch, an image and a deploy | `develop/` mounts the project folders live |
| Plan and review gateway configuration, rather than ship it as files | A plan shows every change before it's made, drift shows on the next plan, and secrets stay out of git. Inductive Automation's 8.3 route, configuration files with deployment modes, is the alternative; [decision 0002](https://github.com/apollogeddon/ignition-demo/blob/main/.claude/decisions/0002-configure-gateways-through-the-api.md) says why this template doesn't take it | `cluster/modules/resources` |

## Secrets

| Practice | Why | Here |
| --- | --- | --- |
| Never commit a secret | Git history is permanent and widely copied | `.gitignore`, the agent harness's read guard, Gitleaks in CI |
| Generate passwords, don't default them | A default password is a known password | `random_password` in the `gateway` module; the charts have no defaults |
| Encrypt state at rest | OpenTofu state holds every password it created | the state passphrase ([Cluster](../../components/cluster/#2-encryption)) |
| Pass secrets to the gateway in one Secret | One place to rotate, and replaceable by External Secrets | the module's `<name>-gateway` Secret, via `existingSecret` |

## Deployment and availability

| Practice | Why | Here |
| --- | --- | --- |
| Run a redundant pair, and route users to the active gateway only | A failover moves sessions, not data; the Backup never serves stale views | `ignition-failover` with `activeRouting` |
| Spread the pair across nodes | One node failing doesn't take both gateways | soft pod anti-affinity |
| Probe the gateway the way Ignition reports health | Kubernetes restarts what's stuck and waits for what's starting | `/StatusPing` probes, with room for a state transfer |
| Restrict the network | Only the namespace and the ingress reach the gateway | NetworkPolicies in `platform` and `gateway` |
| Send HSTS from the ingress | TLS ends there, so the gateway can't; a browser that has visited keeps to HTTPS | the k3s `infra` stage's `hsts_max_age`, checked by e2e |
| Run under restricted Pod Security | A compromised container has the least it can use | the namespace's `restricted` level, `runAsNonRoot` on every container |
| Back up the gateway and the database nightly | A bad change or a lost volume is recoverable | the `gateway` and `platform` backup CronJobs |
| Restore a backup regularly, not only in an outage | A backup that has never been restored isn't known to work | `scripts/restore-drill.sh`, on every e2e run ([Cluster](../../components/cluster/#proving-a-backup-restores)) |
| License with a leased key, from code | A pod replaced on an upgrade doesn't use up an activation, and the key is never in a file | the `gateway` module's `license_key` and `activation_token` ([Licensing](../licensing/)) |
| Make installs and upgrades atomic | A failed upgrade rolls back instead of leaving half a release | the `gateway` module's Helm release |

## Operations

| Practice | Why | Here |
| --- | --- | --- |
| Monitor the gateway from its own API | A stock gateway has no Prometheus endpoint, but its API reports redundancy, health and load | the `gateway` module's `metrics`: a json_exporter ([Metrics](../../components/cluster/#metrics)) |
| Alert on what an operator acts on, and test the alerts | A rule that never fires, or fires on a healthy pair, is worse than none | `metrics/alerts.yaml`, tested by promtool in CI |
| Check the monitoring in every deploy | An exporter that can't read the gateway looks like a quiet system | the e2e check that the exporter reads each gateway |

## Change control

| Practice | Why | Here |
| --- | --- | --- |
| Conventional commit messages | The changelog and the version come from the commits | `scripts/commit_check.py`, in the git hook and CI's `commits / lint` |
| Check only what a change touches, everything on `main` | Pull requests stay fast, and `main` stays proven | the `changes` job in `.github/workflows/.index.yml` |
| Release from `main` with release-please | Versions and changelogs are made, not written | `version / release`, `.github/release.json` |
| Let Dependabot propose updates, after a cooldown | Updates arrive steadily, and a compromised release has days to be caught first | `.github/dependabot.yml` |
| Plan in one environment, apply the reviewed plan in another | A person approves exactly what will change | `deploy / plan` in `k3s-plan`, `deploy / apply` in `k3s` |

## Testing

Each layer catches what the one below can't:

| Layer | Catches | Here |
| --- | --- | --- |
| Unit tests | Script logic, against mocked `system.*` | `projects/*/tests`, `scripts/tests`, `gateway/tests` |
| Named query tests | SQL the schema or the seed rejects, and parameters the SQL and `resource.json` disagree on | `database/tests`, against PostgreSQL |
| Module tests | OpenTofu logic, against mock providers | `cluster/modules/*/tests/*.tftest.hcl` |
| Image smoke test | A gateway that won't start, or loads its projects wrongly | `gateway/tests/smoke.sh` |
| Perspective page check | A page that doesn't render, or a binding that fails: a bad expression, tag path or query | `scripts/perspective_check.py`, in e2e and against the develop stack |
| End to end | Everything together on a real cluster: routing, the database, history, backups | the `e2e` pipeline and `scripts/e2e-check.sh` |

## Upgrades

| Practice | Why | Here |
| --- | --- | --- |
| Move a release line in one change, everywhere it's named | Nothing is left on the old release by accident | `scripts/check-ignition-versions.sh`, the `/bump-ignition` agent skill |
| Test both lines on every change | 8.1 and 8.3 share the projects, so a change can break either | the `library (8.1)`/`(8.3)` and `docker (8.1)`/`(8.3)` jobs |
| Test a change as an upgrade, not only a fresh deploy | Running systems are upgraded; an immutable field or a renamed resource only fails then | `e2e (upgrade)`: the base deployed, then the change applied over it |

## Not covered yet

What the repository doesn't manage yet, so a gateway's copy is the only one:

- **Tag instances.** UDT definitions are files; instances, and the alarm and history settings on them, are made on the gateway (the example creates its own from the database on start). A site's OPC tags would be edited in the Designer, and nothing here versions or promotes them.
- **Security levels and zones,** and roles beyond the identity provider's. The Ignition provider doesn't manage them yet.
- **Modules' own configuration,** such as MQTT or a third-party module's settings, beyond dropping the module into `gateway/modules/`.
- **Devices and OPC UA connections.** The provider can create them, but the template has none.
- **Gateway configuration on 8.1,** which is seeded on start and not checked for drift afterwards.
