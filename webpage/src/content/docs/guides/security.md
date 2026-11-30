---
title: Security baseline
order: 7
description: The controls a deployment of this template has, where each is enforced, what checks it, and what's left to you.
---

What a deployment from this template does to protect the gateway, where each control lives, and how it's checked. The e2e pipeline checks the ones marked **e2e** on every deploy, from outside the cluster, as an attacker would see them.

## Transport

| Control | Where | Checked |
| --- | --- | --- |
| HTTPS only: the Ingress serves only Traefik's `websecure` entrypoint | k3s `infra` stage | **e2e**: `StatusPing` through HTTPS |
| Plain HTTP answers a permanent redirect, and reaches nothing | `http_redirect` | **e2e**: HTTP answers 301 to the HTTPS URL |
| `Strict-Transport-Security` for a year, so a browser that has visited won't try HTTP again | `hsts_max_age`, a Traefik Middleware | **e2e**: the header is on HTTPS responses |
| `X-Frame-Options`, `X-Content-Type-Options` and `Referrer-Policy` | the gateway itself | |
| Certificates from cert-manager, renewed automatically, and loaded with a restart, Backup first | the `gateway` module's `issuer` and `restartOnRenewal` | |

TLS ends at the ingress, so the gateway can't send HSTS for itself: the ingress adds it. Turn it off (`hsts_max_age = 0`) only while you're still testing a hostname, as browsers remember it.

## The gateway's API

| Control | Where | Checked |
| --- | --- | --- |
| Every API call needs a key; without one, it's refused | the gateway | **e2e**: an anonymous request answers 401 |
| The API's description isn't public | the gateway | **e2e**: `/openapi.json` answers 403 without a key |
| The key is accepted over HTTPS only | `gateway/api-token.sh`, and the module's plan-time TLS check | the image's smoke test |
| The key is generated, kept in the gateway's Secret, and never on a command line | the `gateway` module, `scripts/e2e-check.sh` | the e2e checks' own tests |

## Secrets

| Control | Where | Checked |
| --- | --- | --- |
| No default passwords: the admin, database and demo users' passwords are generated | `random_password` in the modules | |
| OpenTofu state and plans are encrypted, and kept in the cluster | the stages' `encryption` blocks ([decision](https://github.com/apollogeddon/ignition-demo/blob/main/docs/decisions/0005-two-stage-deployment.md)) | |
| Secrets never enter git: tfvars, `backend.hcl` and `develop/.env` are ignored, and Gitleaks scans every pull request | `.gitignore`, CI's `website / scan` | **CI** |
| Agents can't read them either | `.claude/settings.json` and `.claude/hooks/guard.py` | |

A gateway backup holds the gateway's secrets. The backup claim is only mounted by the backup job and, read-only, by the restore drill. Copy backups off the cluster encrypted.

## The cluster

| Control | Where | Checked |
| --- | --- | --- |
| Restricted Pod Security on the namespace: no root, no privilege escalation, every capability dropped | the `platform` module | Kubernetes refuses a pod that breaks it |
| NetworkPolicies: only the namespace and the ingress controller reach the gateways; only the gateways and the backup job reach the database | the `platform` and `gateway` modules | |
| Service account tokens aren't mounted where nothing needs them | the modules' pods | |

## What's left to you

The template can't decide these for you:

- **Require a login for the Perspective project.** The demo's pages open without one, so the walkthrough works. A real project should require its identity provider (the `demo` one is created by the `resources` module) and set security levels on its views.
- **Name your own security zones and levels.** The [Ignition provider](https://apollogeddon.github.io/ignition-tofu/) doesn't manage them yet, so set them in the gateway and record them in a decision record.
- **`/system/gwinfo` and `StatusPing` stay public.** The Designer launcher and the Vision client launcher read `gwinfo` to find a gateway, and load balancers probe `StatusPing`. Neither exposes configuration, but `gwinfo` names the gateway and its version.
- **Restrict egress** if your network requires it, allowing the licensing server ([Licensing](../licensing/)) and any device or database the gateway reaches.
- **Scan the image** in your own registry, and keep the Ignition release current with `/bump-ignition`.
