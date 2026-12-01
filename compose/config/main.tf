# Configure the production gateway (Ignition 8.3) with the same module the cluster and the develop
# stack use, so a connection or journal is defined once for every environment. The compose stack's
# config service applies it (compose/docker-compose.yml).

module "resources" {
  source = "../../cluster/modules/resources"

  database = var.database

  alarm_journal = {}
  historian     = {}
  user_source   = {}
  audit_profile = {}
}
