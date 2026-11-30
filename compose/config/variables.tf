variable "gateway_url" {
  description = "The gateway, as the config service reaches it"
  type        = string
  default     = "http://gateway:8088"
}

variable "ignition_token" {
  description = "GATEWAY_API_TOKEN from compose/.env (name:secret)"
  type        = string
  sensitive   = true
}

variable "database" {
  description = "The database the gateway uses, from compose/.env's DB_ settings"
  type = object({
    host     = string
    port     = optional(number, 5432)
    name     = string
    user     = string
    password = string
    options  = optional(string, "")
  })
  sensitive = true
}
