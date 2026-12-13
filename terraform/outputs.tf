output "assignments" {
  description = "The guardrail assignments, by name: each one's id."
  value       = { for key, id in module.policy.policy_assignment_ids : trimprefix(key, "custom|") => id }
}

output "library" {
  description = "The definitions and initiatives created from library/, by name, with the file each came from."
  value       = module.policy.policy_library
}

output "exemptions" {
  description = "The exemptions in force, by name: each one's assignment, scope and expiry."
  value = {
    for name, e in local.exemptions : name => {
      assignment = e.assignment
      scope      = e.scope
      expires    = e.expires
    }
  }
}
