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
