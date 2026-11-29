# Metrics (8.3): Prometheus's json_exporter reading the gateway's REST API with the module's API key,
# one probe per gateway and endpoint. A stock gateway has no Prometheus endpoint, but its API has
# what monitoring needs: redundancy role and activity, the peer's state, CPU and heap, the overview's
# problems, each database connection's health, and each module's state.
locals {
  metrics = var.ignition_version == "8.3" && var.metrics != null
  # an instance of its own: the chart's helpers NetworkPolicy refuses every connection to a pod of its
  # release (instance = the release's name) that isn't a gateway, and Prometheus must reach this one
  metrics_labels = {
    "app.kubernetes.io/name"       = "${var.name}-metrics"
    "app.kubernetes.io/instance"   = "${var.name}-metrics"
    "app.kubernetes.io/part-of"    = "ignition"
    "app.kubernetes.io/managed-by" = "opentofu"
  }
  metrics_port = 7979

  # the chart's headless Services that always reach gateway 0 and, in a pair, gateway 1
  metrics_gateways = var.redundancy ? {
    primary = "${var.name}-primary.${var.namespace}.svc"
    backup  = "${var.name}-backup.${var.namespace}.svc"
  } : { primary = "${var.name}-primary.${var.namespace}.svc" }

  # module -> the API path it reads
  metrics_endpoints = {
    overview = "/data/api/v1/overview"
    gauges   = "/data/api/v1/systemPerformance/currentGauges"
    problems = "/data/api/v1/overview/problems"
    database = "/data/api/v1/resources/list/ignition/database-connection"
    modules  = "/data/api/v1/modules/healthy"
  }

  # every gateway and endpoint pair, as Prometheus scrapes them: /probe?module=<m>&target=<url>
  metrics_targets = flatten([
    for gateway, host in local.metrics_gateways : [
      for module, path in local.metrics_endpoints : {
        gateway = gateway
        module  = module
        target  = "http://${host}:8088${path}"
      }
    ]
  ])

  # The key goes in a header, over in-cluster HTTP. The gateway takes the key only over HTTPS, so the
  # exporter says it came through the ingress, as the ingress itself does: the gateway's NetworkPolicy
  # already keeps its HTTP port to the namespace and the ingress controller.
  metrics_headers = {
    "X-Ignition-API-Token" = coalesce(local.api_token, "none")
    "X-Forwarded-Proto"    = "https"
  }
  metrics_modules = {
    overview = [
      {
        name   = "ignition_redundancy"
        type   = "object"
        help   = "The gateway's redundancy role and activity, as labels, valued 1"
        path   = "{ .redundancy }"
        labels = { role = "{ .role }", activity = "{ .activityLevel }", project_state = "{ .projectState }" }
        values = { info = 1 }
      },
      {
        name   = "ignition_redundancy_peer"
        type   = "object"
        help   = "The redundant peer's activity, as this gateway sees it, valued 1"
        path   = "{ .redundancy.peerStatus.info }"
        labels = { level = "{ .level }", project_state = "{ .projState }" }
        values = { info = 1 }
      },
    ]
    gauges = [
      { name = "ignition_cpu_percent", help = "CPU use, in percent, as the gateway's status page shows it", path = "{ .cpu }" },
      { name = "ignition_heap_used_bytes", help = "JVM heap in use", path = "{ .heapMemory }" },
      { name = "ignition_heap_max_bytes", help = "JVM heap maximum", path = "{ .maxMemory }" },
    ]
    problems = [
      { name = "ignition_problems", help = "Problems the gateway's overview reports", path = "{ .metadata.total }" },
    ]
    database = [
      {
        name   = "ignition_database_connection"
        type   = "object"
        help   = "Each database connection's health (1 healthy), pool use and query count"
        path   = "{ .items[*] }"
        labels = { connection = "{ .name }" }
        values = {
          healthy       = "{ .healthchecks.status.result.healthy }"
          active        = "{ .metrics.active-connections.metric.numerator }"
          max           = "{ .metrics.active-connections.metric.denominator }"
          queries_total = "{ .metrics.queries.metric.count }"
        }
      },
    ]
    modules = [
      {
        name   = "ignition_module"
        type   = "object"
        help   = "Each installed module's state, startup setting and license, as labels, valued 1"
        path   = "{ .items[*] }"
        labels = { module = "{ .id }", state = "{ .state }", on_startup = "{ .onStartup }", license = "{ .licenseState }" }
        values = { info = 1 }
      },
    ]
  }
  metrics_config = yamlencode({
    modules = { for name, metrics in local.metrics_modules : name => { headers = local.metrics_headers, metrics = metrics } }
  })
}

resource "kubernetes_secret_v1" "metrics" {
  count = local.metrics ? 1 : 0
  metadata {
    name      = "${var.name}-metrics"
    namespace = var.namespace
    labels    = local.metrics_labels
  }
  # the exporter's configuration holds the API key
  data = { "config.yml" = local.metrics_config }
}

resource "kubernetes_deployment_v1" "metrics" {
  count = local.metrics ? 1 : 0
  metadata {
    name      = "${var.name}-metrics"
    namespace = var.namespace
    labels    = local.metrics_labels
  }
  spec {
    replicas = 1
    selector {
      match_labels = local.metrics_labels
    }
    template {
      metadata {
        labels = local.metrics_labels
        # a new key or mapping rolls the exporter onto it
        annotations = { "checksum/config" = sha256(local.metrics_config) }
      }
      spec {
        automount_service_account_token = false
        security_context {
          run_as_user     = 65534
          run_as_group    = 65534
          run_as_non_root = true
          seccomp_profile {
            type = "RuntimeDefault"
          }
        }
        container {
          name  = "json-exporter"
          image = var.metrics.image
          args  = ["--config.file=/config/config.yml", "--web.listen-address=:${local.metrics_port}"]
          port {
            name           = "http"
            container_port = local.metrics_port
          }
          readiness_probe {
            http_get {
              path = "/metrics"
              port = "http"
            }
          }
          liveness_probe {
            http_get {
              path = "/metrics"
              port = "http"
            }
            period_seconds = 30
          }
          resources {
            requests = { cpu = "10m", memory = "16Mi" }
            limits   = { cpu = "200m", memory = "64Mi" }
          }
          security_context {
            allow_privilege_escalation = false
            # the provider sends an unset runAsNonRoot as false, which the restricted profile refuses
            run_as_non_root           = true
            read_only_root_filesystem = true
            capabilities {
              drop = ["ALL"]
            }
          }
          volume_mount {
            name       = "config"
            mount_path = "/config"
            read_only  = true
          }
        }
        volume {
          name = "config"
          secret {
            secret_name = kubernetes_secret_v1.metrics[0].metadata[0].name
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "metrics" {
  count = local.metrics ? 1 : 0
  metadata {
    name      = "${var.name}-metrics"
    namespace = var.namespace
    labels    = local.metrics_labels
  }
  spec {
    selector = local.metrics_labels
    port {
      name        = "http"
      port        = local.metrics_port
      target_port = "http"
    }
  }
}

# For the Prometheus operator: one endpoint per gateway and API path, each labelled with its gateway.
# Its CRD must be in the cluster before a plan, so it's opt-in.
resource "kubernetes_manifest" "service_monitor" {
  count = local.metrics && try(var.metrics.service_monitor, false) ? 1 : 0
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "ServiceMonitor"
    metadata = {
      name      = "${var.name}-metrics"
      namespace = var.namespace
      labels    = merge(local.metrics_labels, var.metrics.service_monitor_labels)
    }
    spec = {
      selector = { matchLabels = local.metrics_labels }
      endpoints = [
        for t in local.metrics_targets : {
          port     = "http"
          path     = "/probe"
          interval = var.metrics.interval
          params   = { module = [t.module], target = [t.target] }
          relabelings = [
            { targetLabel = "gateway", replacement = t.gateway },
            { targetLabel = "api", replacement = t.module },
          ]
        }
      ]
    }
  }
}

# Alert rules for the Prometheus operator, from metrics/alerts.yaml; promtool tests them in CI
resource "kubernetes_manifest" "prometheus_rule" {
  count = local.metrics && try(var.metrics.prometheus_rule, false) ? 1 : 0
  manifest = {
    apiVersion = "monitoring.coreos.com/v1"
    kind       = "PrometheusRule"
    metadata = {
      name      = "${var.name}-alerts"
      namespace = var.namespace
      labels    = merge(local.metrics_labels, var.metrics.service_monitor_labels)
    }
    spec = yamldecode(file("${path.module}/metrics/alerts.yaml"))
  }
}
