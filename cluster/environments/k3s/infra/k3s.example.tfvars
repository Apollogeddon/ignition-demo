# Copy to terraform.tfvars (git-ignored) and adjust.

# Read the Ignition End User License Agreement before you set this:
# https://inductiveautomation.com/ignition/license
# accept_eula = true

# A release's tag in ghcr.io/apollogeddon/ignition-gateway: <ignition version>-<release version>.
# Not <ignition version>-main, which CI re-pushes on every merge.
image_tag = "8.3.10-2.0.1"
# Optionally pin the tag to its digest, from the release's images-<version>.txt or
#   docker buildx imagetools inspect ghcr.io/apollogeddon/ignition-gateway:8.3.10-2.0.1
# image_digest = "sha256:<64 hex digits>"
# any name resolving to the k3s node; nip.io maps <ip>.nip.io to <ip>, so use your node's IP
hostname = "ignition.192.0.2.10.nip.io"
# ignite: single instead
# # one gateway rather than a redundant Master/Backup pair
# redundancy = false
# ignite: end single
# ignite: external-db+postgres instead
# # The PostgreSQL server production uses, instead of one the platform module runs. Apply its schema
# # first: DATABASE_URL='postgresql://user:password@host:5432/name?sslmode=require' scripts/db-init.sh
# # Keep the password out of this file with TF_VAR_external_database if you can.
# external_database = {
#   host     = "db.example.com"
#   name     = "scada"
#   user     = "ignition"
#   password = "<password>"
# }
# ignite: end external-db+postgres
# ignite: sqlserver instead
# # The SQL Server database production uses. Apply its schema first:
# # DATABASE_URL='sqlserver://user:password@host:1433/name' scripts/db-init.sh
# # Keep the password out of this file with TF_VAR_external_database if you can.
# external_database = {
#   engine   = "sqlserver"
#   host     = "db.example.com"
#   name     = "scada"
#   user     = "ignition"
#   password = "<password>"
# }
# ignite: end sqlserver
# ignite: mysql instead
# # The MySQL database production uses, through Ignition's MariaDB driver. Apply its schema first:
# # DATABASE_URL='mysql://user:password@host:3306/name' scripts/db-init.sh
# # Keep the password out of this file with TF_VAR_external_database if you can.
# external_database = {
#   engine   = "mysql"
#   host     = "db.example.com"
#   name     = "scada"
#   user     = "ignition"
#   password = "<password>"
# }
# ignite: end mysql
# Seconds a browser keeps to HTTPS for the hostname after a visit (default a year); 0 for none
# hsts_max_age = 31536000

# Another Kubernetes distribution (EKS, AKS, GKE): its storage class, and its ingress controller's
# class and namespace (cluster/README.md, Another Kubernetes distribution)
# storage_class     = "gp3"
# ingress_class     = "traefik"
# ingress_namespace = "traefik"

# Gateway metrics (8.3) are on: a json_exporter reading the gateway's API. With the Prometheus
# operator installed, have it scrape them and load the alert rules too; null turns them off.
# metrics = { service_monitor = true, prometheus_rule = true, service_monitor_labels = { release = "prometheus" } }

# only for a private GHCR package
# ghcr_username = "<github user>"
# ghcr_token    = "<token with read:packages>"
