variable "management_group_id" {
  description = <<DESC
The management group every definition and initiative is created in and every guardrail is assigned
to, such as /providers/Microsoft.Management/managementGroups/platform. Everything beneath it is
governed, so try a new rollout on a management group of its own first.
DESC
  type        = string

  validation {
    condition     = can(regex("^/providers/[Mm]icrosoft\\.[Mm]anagement/managementGroups/[^/]+$", var.management_group_id))
    error_message = "management_group_id must be a management group id: /providers/Microsoft.Management/managementGroups/NAME."
  }
}

variable "name_suffix" {
  description = <<DESC
Added to every definition and initiative name, to keep two deployments under one management group
apart, for example "-test" for a test stack beside production. Empty adds nothing.
DESC
  type        = string
  default     = ""
  nullable    = false
}

variable "exemptions_dir" {
  description = "The folder of exemption files, one YAML file each. Null is the repository's exemptions folder; the tests point it at their own."
  type        = string
  default     = null
}

variable "as_of" {
  description = <<DESC
The day (YYYY-MM-DD) exemptions are judged on: one past its expiry fails the plan. Null, as
deployed, is the day of the plan; the tests set one, so they check the house rules and not the
calendar.
DESC
  type        = string
  default     = null
}

variable "deploy" {
  description = <<DESC
The guardrails whose members that can deploy what is missing do so (DeployIfNotExists) rather than
report it (AuditIfNotExists), such as ["guardrails-endpoint"] to install Defender for Endpoint on
the machines without it. Each one's assignment is then given a managed identity holding the roles
its members deploy with, so whoever applies needs to be able to grant them. Empty, every guardrail
only reports.
DESC
  type        = set(string)
  default     = []
  nullable    = false
}

variable "remediate" {
  description = <<DESC
The guardrails in deploy whose machines that already exist are put right too, by a remediation task
per member that deploys. A task acts on the last compliance scan, so add a guardrail here in an
apply after the one that added it to deploy, once a scan has run. New and changed machines need
nothing: Azure deploys to them as they come.
DESC
  type        = set(string)
  default     = []
  nullable    = false
}

variable "location" {
  description = "Where the managed identity of a guardrail that deploys is kept. Any region will do: it governs every region beneath the management group."
  type        = string
  default     = "uksouth"
  nullable    = false
}
