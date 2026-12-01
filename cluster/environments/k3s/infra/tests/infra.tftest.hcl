# The k3s infra stage's image validations and HTTPS-only ingress, against mock
# providers: tofu -chdir=cluster/environments/k3s/infra test

mock_provider "helm" {}
mock_provider "kubernetes" {}
mock_provider "random" {}

variables {
  state_passphrase = "a passphrase for tests only"
  accept_eula      = true
  image_tag        = "8.3.10-2.0.1"
  hostname         = "ignition.192.0.2.10.nip.io"
}

run "redirects_http_to_https" {
  command = plan
  assert {
    condition     = output.gateway_url == "https://ignition.192.0.2.10.nip.io"
    error_message = "The gateway is not served over HTTPS."
  }
  assert {
    condition     = kubernetes_ingress_v1.http_redirect[0].metadata[0].annotations["traefik.ingress.kubernetes.io/router.entrypoints"] == "web"
    error_message = "The redirect Ingress is not on the web entrypoint."
  }
  assert {
    condition     = kubernetes_manifest.https_redirect[0].manifest.spec.redirectScheme.scheme == "https"
    error_message = "The Middleware does not redirect to HTTPS."
  }
}

run "sends_hsts_from_the_ingress" {
  command = plan
  assert {
    condition     = kubernetes_manifest.security_headers[0].manifest.spec.headers.stsSeconds == 31536000
    error_message = "The headers Middleware does not send a year's Strict-Transport-Security."
  }
  assert {
    condition     = local.ingress_annotations["traefik.ingress.kubernetes.io/router.middlewares"] == "ignition-ignition-security-headers@kubernetescrd"
    error_message = "The gateway's Ingress does not apply the headers Middleware."
  }
}

run "gateway_metrics_on_by_default" {
  command = plan
  assert {
    condition     = output.metrics.service == "ignition-metrics" && length(output.metrics.targets) == 10
    error_message = "The k3s environment should deploy the metrics exporter, probing both gateways."
  }
}

run "no_metrics_when_off" {
  command = plan
  variables {
    metrics = null
  }
  assert {
    condition     = output.metrics == null
    error_message = "metrics = null still deploys the exporter."
  }
}

run "no_hsts_when_off" {
  command = plan
  variables {
    hsts_max_age = 0
  }
  assert {
    condition     = length(kubernetes_manifest.security_headers) == 0
    error_message = "hsts_max_age = 0 still creates the headers Middleware."
  }
}

run "hsts_is_whole_seconds" {
  command = plan
  variables {
    hsts_max_age = 1.5
  }
  expect_failures = [var.hsts_max_age]
}

run "no_redirect_when_off" {
  command = plan
  variables {
    http_redirect = false
  }
  assert {
    condition     = length(kubernetes_ingress_v1.http_redirect) == 0 && length(kubernetes_manifest.https_redirect) == 0
    error_message = "http_redirect = false still routes port 80."
  }
}

run "undoes_a_failed_install_unless_debugging" {
  command = plan
  assert {
    condition     = module.gateway.release.atomic == true && module.gateway.release.timeout == 900
    error_message = "The gateway install is not atomic within the module's default timeout."
  }
}

run "keeps_a_failed_install_to_debug" {
  command = plan
  variables {
    gateway_atomic  = false
    gateway_timeout = 1800
  }
  assert {
    condition     = module.gateway.release.atomic == false && module.gateway.release.timeout == 1800
    error_message = "gateway_atomic and gateway_timeout do not reach the gateway's release."
  }
}

run "reads_8_1_from_the_tag" {
  command = plan
  variables {
    image_tag = "8.1-dev"
  }
  assert {
    condition     = output.api_token == null
    error_message = "An 8.1 tag must deploy an 8.1 gateway, which has no API key."
  }
}

run "no_main_tag" {
  command = plan
  variables {
    image_tag = "8.3.10-main"
  }
  expect_failures = [var.image_tag]
}

run "no_latest_tag" {
  command = plan
  variables {
    image_tag = "latest"
  }
  expect_failures = [var.image_tag]
}

run "tag_must_name_its_ignition_version" {
  command = plan
  variables {
    image_tag = "dev"
  }
  expect_failures = [var.image_tag]
}

run "passphrase_of_16_characters" {
  command = plan
  variables {
    state_passphrase = "too short"
  }
  expect_failures = [var.state_passphrase]
}

run "the_platform_database_by_default" {
  command = plan
  assert {
    condition     = module.platform.db_host == "database.ignition.svc"
    error_message = "Without external_database the platform module must run the database."
  }
  assert {
    condition     = nonsensitive(local.database_url) == "jdbc:postgresql://database.ignition.svc:5432/demo"
    error_message = "The gateway must reach the platform's database by its Service."
  }
}

run "an_external_database" {
  command = plan
  variables {
    external_database = {
      host     = "db.example.com"
      name     = "scada"
      user     = "ignition"
      password = "a password for tests only"
    }
  }
  assert {
    condition     = module.platform.db_host == null && module.platform.db_backup_claim == null
    error_message = "With external_database the platform module must run no database, and back none up."
  }
  assert {
    condition     = nonsensitive(local.database_url) == "jdbc:postgresql://db.example.com:5432/scada?sslmode=require"
    error_message = "The gateway must reach the external database over TLS by default."
  }
  assert {
    condition     = nonsensitive(output.database.host) == "db.example.com"
    error_message = "The config stage must get the external database."
  }
}

run "another_ingress_controller" {
  command = plan
  variables {
    ingress_class     = "nginx"
    ingress_namespace = "ingress-nginx"
    ingress_annotations = {
      "nginx.ingress.kubernetes.io/force-ssl-redirect" = "true"
    }
  }
  assert {
    condition     = length(kubernetes_manifest.security_headers) == 0 && length(kubernetes_ingress_v1.http_redirect) == 0
    error_message = "Another controller must get none of Traefik's Middlewares or its redirect Ingress."
  }
  assert {
    condition     = !anytrue([for key in keys(local.ingress_annotations) : startswith(key, "traefik.")])
    error_message = "Another controller's Ingress must carry no Traefik annotations."
  }
  assert {
    condition     = local.ingress_annotations["nginx.ingress.kubernetes.io/force-ssl-redirect"] == "true" && local.ingress_annotations["cert-manager.io/cluster-issuer"] == "cluster-issuer"
    error_message = "Its own annotations, and cert-manager's issuer, must reach the Ingress."
  }
}

run "an_external_sql_server" {
  command = plan
  variables {
    external_database = {
      engine   = "sqlserver"
      host     = "db.example.com"
      name     = "scada"
      user     = "ignition"
      password = "a password for tests only"
    }
  }
  assert {
    condition     = nonsensitive(local.database_url) == "jdbc:sqlserver://db.example.com:1433;databaseName=scada;encrypt=true"
    error_message = "SQL Server must be reached on its port, encrypted, by its own URL form."
  }
  assert {
    condition     = local.database_driver == "Microsoft SQLServer"
    error_message = "8.1's seed must get the gateway's SQL Server driver."
  }
  assert {
    condition     = nonsensitive(output.database.engine) == "sqlserver"
    error_message = "The config stage must get the engine."
  }
}

run "an_external_mysql" {
  command = plan
  variables {
    external_database = {
      engine   = "mysql"
      host     = "db.example.com"
      port     = 3307
      name     = "scada"
      user     = "ignition"
      password = "a password for tests only"
      options  = ""
    }
  }
  assert {
    condition     = nonsensitive(local.database_url) == "jdbc:mariadb://db.example.com:3307/scada"
    error_message = "MySQL must go through the MariaDB driver, on the port and options given."
  }
}

run "an_unknown_engine" {
  command = plan
  variables {
    external_database = {
      engine   = "oracle"
      host     = "db.example.com"
      name     = "scada"
      user     = "ignition"
      password = "a password for tests only"
    }
  }
  expect_failures = [var.external_database]
}
