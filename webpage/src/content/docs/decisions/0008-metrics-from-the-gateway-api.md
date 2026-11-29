---
title: "0008: Gateway metrics from its REST API, through json_exporter"
order: 8
description: Prometheus gets the gateway's metrics from a json_exporter reading its API, not from a module or custom code.
---

**Status:** Accepted

## Context

Running a gateway well needs alerts on what matters: no gateway Active, a Backup out of sync, a faulted database connection, a module that stopped. A stock Ignition 8.3 gateway has no Prometheus endpoint (the chart's ServiceMonitor default path, `/data/metrics`, answers 404), but its REST API reports all of these: redundancy role and activity, the overview's problems, each database connection's health, each module's state, CPU and heap.

## Decision

The `gateway` module's `metrics` input runs Prometheus's own [json_exporter](https://github.com/prometheus-community/json_exporter), configured to turn those API responses into metrics. It reads each gateway through the chart's headless Services with the module's API key. Prometheus scrapes it through a ServiceMonitor, or the `scrape_config` the module outputs. The alert rules live beside it, in `metrics/alerts.yaml`, with promtool tests.

## Consequences

- **No code of ours to build or maintain:** the exporter is a standard, versioned image, and the mapping is configuration.
- **Each gateway is watched on its own,** labelled `primary` or `backup`, so a Backup that falls out of sync is visible even while the Master serves users.
- **The mapping follows the API.** A response that changes in a new Ignition release can drop a metric; the e2e check that the exporter reads each gateway catches it.
- **The exporter holds the API key,** in a Secret, and presents it as the ingress does. Anyone who can read the namespace's Secrets can read the key, as with the backup job.
- **8.1 has no REST API,** so it gets no metrics.

## Alternatives considered

- **A metrics module in the gateway.** Third-party modules exist, but each is another thing to license, sign and upgrade with every Ignition release.
- **Our own exporter.** More control over the metrics, but a program and an image to maintain for what configuration already does.
- **Only Kubernetes' own signals,** such as pod readiness. They show a gateway is up, not whether it's Active, in sync, or connected to its database.
