# Configure the develop gateway (Ignition 8.3) with the same module the cluster
# uses, so a connection or journal is defined once for every environment.

module "resources" {
  source = "../../cluster/modules/resources"

  database = {
    # the gateway reaches the database by its Compose service name
    host     = "database"
    name     = "demo"
    user     = "demo"
    password = var.db_password
    # ignite: mysql instead
    # engine   = "mysql"
    # ignite: end mysql
    # ignite: sqlserver instead
    # engine   = "sqlserver"
    # options  = "encrypt=true;trustServerCertificate=true"
    # ignite: end sqlserver
  }

  # the demo configures all of these, as the 8.1 seed does; the module's
  # default is none of them
  alarm_journal = {}
  historian     = {}
  user_source   = {}
  audit_profile = {}
  smtp          = {}
}

# the module was called gateway_config: move existing state instead of recreating it
moved {
  from = module.gateway_config
  to   = module.resources
}
