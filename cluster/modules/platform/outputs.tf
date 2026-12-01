output "namespace" {
  description = "Namespace holding the gateway and database"
  value       = local.namespace
}

output "db_host" {
  description = "Database host, as the gateways reach it; this and the other db_ outputs are null with database = false"
  value       = var.database ? "${kubernetes_service_v1.db[0].metadata[0].name}.${local.namespace}.svc" : null
}

output "db_port" {
  description = "Database port"
  value       = var.database ? 5432 : null
}

output "db_name" {
  description = "Database name"
  value       = var.database ? var.db_name : null
}

output "db_user" {
  description = "Database user"
  value       = var.database ? var.db_user : null
}

output "db_password" {
  description = "Database password"
  value       = try(kubernetes_secret_v1.db[0].data["POSTGRES_PASSWORD"], null)
  sensitive   = true
}

output "image_pull_secrets" {
  description = "Pull secret names for the gateway (empty for public images)"
  value       = [for s in kubernetes_secret_v1.registry : s.metadata[0].name]
}

output "db_backup_claim" {
  description = "PersistentVolumeClaim holding the database dumps; null without db_backup"
  value       = try(kubernetes_persistent_volume_claim_v1.db_backup[0].metadata[0].name, null)
}
