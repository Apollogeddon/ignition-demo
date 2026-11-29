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
