variable "database" {
  description = "The demo database the gateway connects to: its engine (postgres, sqlserver or mysql), host, port (the engine's default), name, user and password, and JDBC options"
  type = object({
    engine   = optional(string, "postgres")
    host     = string
    port     = optional(number)
    name     = string
    user     = string
    password = string
    # JDBC connection options: sslmode=require for a managed PostgreSQL, encrypt=true for SQL Server
    options = optional(string, "")
  })
  sensitive = true

  validation {
    condition     = contains(["postgres", "sqlserver", "mysql"], nonsensitive(var.database.engine))
    error_message = "database.engine must be postgres, sqlserver or mysql."
  }
}

variable "connection_name" {
  description = "Name of the gateway's database connection (the projects' named queries use it)"
  type        = string
  default     = "demo"
}

variable "alarm_journal" {
  description = "Store alarm events in the demo database; null for no journal, {} for the defaults"
  type = object({
    name         = optional(string, "demo")
    table        = optional(string, "alarm_events")
    min_priority = optional(string, "Low")
  })
  default = null
}

variable "historian" {
  description = "Store tag history in the demo database: a SQL Historian (8.3), named as the UDTs' historyProvider; null for none, {} for the defaults"
  type = object({
    name           = optional(string, "demo")
    pruning_months = optional(number, 12)
  })
  default = null
  validation {
    condition     = var.historian == null || try(var.historian.pruning_months >= 1 && floor(var.historian.pruning_months) == var.historian.pruning_months, false)
    error_message = "historian.pruning_months must be a whole number, at least 1."
  }
}

variable "user_source" {
  description = "Internal user source (and an identity provider using it) for the project's users; null for none, {} for the defaults"
  type = object({
    name        = optional(string, "demo")
    description = optional(string, "Demo operators and engineers")
  })
  default = null
}

variable "audit_profile" {
  description = "Audit profile in the demo database (logins and configuration changes); null for none, {} for the defaults"
  type = object({
    name           = optional(string, "logins")
    table          = optional(string, "audit_events")
    retention_days = optional(number, 90)
  })
  default = null
}

variable "smtp" {
  description = "Outgoing mail for alarm notifications (an SMTP profile and an email notification profile); null for none, {} for the defaults (localhost:25)"
  type = object({
    name     = optional(string, "demo")
    hostname = optional(string, "localhost")
    port     = optional(number, 25)
  })
  default = null
}
