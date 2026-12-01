# The k3s reference environment, cluster side: the platform (namespace and
# database) and the gateway. ../config then configures the running gateway.

locals {
  gateway_name = "ignition"
  # the image tag starts with its Ignition version (8.3.10-2.0.1, 8.1-dev), which
  # image_tag's validation ensures
  ignition_version = regex("^8\\.[13]", var.image_tag)

  # k3s's Traefik gets HTTPS only, HSTS and the HTTP redirect from Traefik's own resources; another
  # controller's equivalents go in ingress_annotations
  traefik = var.ingress_class == "traefik"
  ingress_annotations = merge({
    "cert-manager.io/cluster-issuer" = var.issuer_name
    }, !local.traefik ? {} : {
    # HTTPS only: Traefik serves an Ingress on every entrypoint unless told
    # otherwise, so plain HTTP would reach the gateway (and its logins) too
    "traefik.ingress.kubernetes.io/router.entrypoints" = "websecure"
    "traefik.ingress.kubernetes.io/router.tls"         = "true"
    }, !local.traefik || var.hsts_max_age == 0 ? {} : {
    # Strict-Transport-Security, as TLS ends here and the gateway never sends it
    "traefik.ingress.kubernetes.io/router.middlewares" = "${module.platform.namespace}-${kubernetes_manifest.security_headers[0].manifest.metadata.name}@kubernetescrd"
  }, var.ingress_annotations)
}

# 8.1: the password of the demo users the seed creates
resource "random_password" "demo_users" {
  length  = 20
  special = false
}

locals {
  # the database the gateway uses: an external one, or the platform module's
  external = nonsensitive(var.external_database != null)
  engine   = local.external ? nonsensitive(var.external_database.engine) : "postgres"
  database = local.external ? {
    engine   = local.engine
    host     = var.external_database.host
    port     = coalesce(var.external_database.port, { postgres = 5432, sqlserver = 1433, mysql = 3306 }[local.engine])
    name     = var.external_database.name
    user     = var.external_database.user
    password = var.external_database.password
    # a managed database usually needs TLS: encrypted by default, as PostgreSQL's sslmode=require
    # ("" for none: coalesce would skip it)
    options = var.external_database.options != null ? var.external_database.options : {
      postgres  = "sslmode=require"
      sqlserver = "encrypt=true"
      mysql     = "sslMode=trust"
    }[local.engine]
    } : {
    engine   = "postgres"
    host     = module.platform.db_host
    port     = module.platform.db_port
    name     = module.platform.db_name
    user     = module.platform.db_user
    password = module.platform.db_password
    options  = ""
  }
  # 8.1's seed takes the driver and URL; the resources module builds the same for 8.3. MySQL goes
  # through the MariaDB driver, which Ignition bundles.
  database_driver = { postgres = "PostgreSQL", sqlserver = "Microsoft SQLServer", mysql = "MariaDB" }[local.engine]
  database_url = {
    postgres  = "jdbc:postgresql://${local.database.host}:${local.database.port}/${local.database.name}${local.database.options == "" ? "" : "?${local.database.options}"}"
    sqlserver = "jdbc:sqlserver://${local.database.host}:${local.database.port};databaseName=${local.database.name}${local.database.options == "" ? "" : ";${local.database.options}"}"
    mysql     = "jdbc:mariadb://${local.database.host}:${local.database.port}/${local.database.name}${local.database.options == "" ? "" : "?${local.database.options}"}"
  }[local.engine]
}

module "platform" {
  source = "../../../modules/platform"

  # no database of its own when the gateway uses an external one
  database    = !local.external
  namespace   = var.namespace
  db_init_dir = "${path.root}/../../../../database/init"
  # the gateway's pods, by the chart's name label
  db_client_labels = { "app.kubernetes.io/name" = local.gateway_name }
  storage_class    = var.storage_class
  registry = var.ghcr_token == null ? null : {
    server   = "ghcr.io"
    username = var.ghcr_username
    password = var.ghcr_token
  }
}

module "gateway" {
  source = "../../../modules/gateway"

  namespace          = module.platform.namespace
  name               = local.gateway_name
  accept_eula        = var.accept_eula
  chart_path         = var.chart_path
  timeout            = var.gateway_timeout
  atomic             = var.gateway_atomic
  admin_password     = var.admin_password
  license_key        = var.license_key
  activation_token   = var.activation_token
  image_repository   = var.image_repository
  image_tag          = var.image_tag
  image_digest       = var.image_digest
  image_pull_policy  = var.image_pull_policy
  image_pull_secrets = module.platform.image_pull_secrets
  ignition_version   = local.ignition_version
  # 8.1: variables of the seed spec (gateway/seed/seed.json); 8.3 is
  # configured by ../config through the REST API instead
  seed_environment = {
    GATEWAY_DB_DEMO_DRIVER   = local.database_driver
    GATEWAY_DB_DEMO_URL      = local.database_url
    GATEWAY_DB_DEMO_USER     = local.database.user
    GATEWAY_DB_DEMO_PASSWORD = local.database.password
    DEMO_USERS_PASSWORD      = random_password.demo_users.result
  }
  redundancy  = var.redundancy
  persistence = { storage_class = var.storage_class }
  # nightly .gwbk downloads through the ingress (see the module's backup input)
  backup = { storage_class = var.storage_class }
  # Prometheus metrics from the gateway's API (see the module's metrics input)
  metrics = var.metrics
  issuer  = { name = var.issuer_name }
  ingress = {
    host        = var.hostname
    class_name  = var.ingress_class
    namespace   = var.ingress_namespace
    tls_secret  = "ignition-ingress-tls"
    annotations = local.ingress_annotations
  }
}

# The headers the gateway can't send for itself behind a TLS-terminating ingress: a browser
# that has visited over HTTPS keeps to HTTPS for hsts_max_age seconds, so a later plain-HTTP
# link can't be intercepted before the redirect
resource "kubernetes_manifest" "security_headers" {
  count = local.traefik && var.hsts_max_age > 0 ? 1 : 0
  manifest = {
    apiVersion = "traefik.io/v1alpha1"
    kind       = "Middleware"
    metadata = {
      name      = "${local.gateway_name}-security-headers"
      namespace = module.platform.namespace
    }
    spec = {
      headers = {
        stsSeconds           = var.hsts_max_age
        stsIncludeSubdomains = false
      }
    }
  }
}

# Plain HTTP only redirects to HTTPS: a Traefik Middleware, and an Ingress on the
# web entrypoint that applies it (its backend is never reached)
resource "kubernetes_manifest" "https_redirect" {
  count = local.traefik && var.http_redirect ? 1 : 0
  manifest = {
    apiVersion = "traefik.io/v1alpha1"
    kind       = "Middleware"
    metadata = {
      name      = "${local.gateway_name}-https-redirect"
      namespace = module.platform.namespace
    }
    spec = {
      redirectScheme = { scheme = "https", permanent = true }
    }
  }
}

resource "kubernetes_ingress_v1" "http_redirect" {
  count = local.traefik && var.http_redirect ? 1 : 0
  metadata {
    name      = "${local.gateway_name}-http-redirect"
    namespace = module.platform.namespace
    annotations = {
      "traefik.ingress.kubernetes.io/router.entrypoints" = "web"
      "traefik.ingress.kubernetes.io/router.middlewares" = "${module.platform.namespace}-${kubernetes_manifest.https_redirect[0].manifest.metadata.name}@kubernetescrd"
    }
  }
  spec {
    ingress_class_name = var.ingress_class
    rule {
      host = var.hostname
      http {
        path {
          path      = "/"
          path_type = "Prefix"
          backend {
            service {
              name = module.gateway.service
              port {
                number = 8088
              }
            }
          }
        }
      }
    }
  }
}
