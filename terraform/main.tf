locals {
  docs = "https://github.com/libre-devops/azure-policies/blob/main/docs/guardrails.md"

  # Each guardrail initiative and its parameters. Every one starts at Audit: once its compliance
  # results are read and each exception is an exemption, move it to Deny in a pull request of its
  # own (docs/rollout.md). An initiative is only given the parameters it has, which
  # library/initiatives/<name>.json lists.
  guardrails = {
    "guardrails-ai"          = { effect = "Audit" }
    "guardrails-app-service" = { effect = "Audit" }
    "guardrails-backup"      = { effect = "Audit" }
    "guardrails-compute"     = { effect = "Audit" }
    "guardrails-containers"  = { effect = "Audit" }
    "guardrails-cost"        = {}
    "guardrails-databases"   = { effect = "Audit" }
    "guardrails-defender"    = {}
    "guardrails-identity"    = { effect = "Audit", denyActionEffect = "AuditAction" }
    "guardrails-key-vault"   = { effect = "Audit" }
    "guardrails-messaging"   = { effect = "Audit" }
    "guardrails-network"     = { effect = "Audit" }
    "guardrails-storage"     = { effect = "Audit" }
    "guardrails-tagging"     = { effect = "Audit", tagName = "Environment", allowedValues = ["prd", "ppd", "tst", "dev"] }
  }

  exemptions_dir = coalesce(var.exemptions_dir, "${path.module}/../exemptions")
  exemptions = {
    for file in fileset(local.exemptions_dir, "*.yaml") :
    trimsuffix(file, ".yaml") => yamldecode(file("${local.exemptions_dir}/${file}"))
  }
  today = coalesce(var.as_of, formatdate("YYYY-MM-DD", plantimestamp()))
  # Exemption files whose day has passed, or that name a guardrail this root does not assign.
  lapsed     = [for name, e in local.exemptions : name if timecmp("${e.expires}T00:00:00Z", "${local.today}T00:00:00Z") < 0]
  unassigned = [for name, e in local.exemptions : name if !contains(keys(local.guardrails), e.assignment)]
}

module "policy" {
  source  = "libre-devops/policy/azurerm"
  version = "~> 5.0"

  scope_id                       = var.management_group_id
  definition_management_group_id = var.management_group_id

  # Every definition and initiative in library/ is created, under its own name.
  policy_library_path        = "${path.module}/../library"
  policy_library_name_suffix = var.name_suffix

  policy_assignments = {
    for name, parameters in local.guardrails : name => {
      set_definition_key = name
      parameters         = parameters
      non_compliance_messages = [{
        content = "This breaks the ${trimprefix(name, "guardrails-")} guardrails. What each one asks, and how to ask for an exemption: ${local.docs}"
      }]
    }
  }

  policy_exemptions = {
    for name, e in local.exemptions : name => {
      assignment_key                  = e.assignment
      scope_id                        = e.scope
      exemption_category              = e.category
      expires_on                      = "${e.expires}T23:59:59Z"
      display_name                    = name
      description                     = e.reason
      policy_definition_reference_ids = try(e.references, null)
      metadata                        = { owner = e.owner, ticket = try(e.ticket, null) }
    }
    # One naming no guardrail fails exemption_rules below, with the names it could have used.
    if contains(keys(local.guardrails), e.assignment)
  }
}

# Exemptions are temporary by rule: one past its day fails the plan, so it is renewed with a new
# reason or removed, never left to lapse unnoticed.
resource "terraform_data" "exemption_rules" {
  lifecycle {
    precondition {
      condition     = length(local.lapsed) == 0
      error_message = "These exemptions expired before ${local.today}: ${join(", ", local.lapsed)}. Renew each with a new expires and reason, or delete its file."
    }
    precondition {
      condition     = length(local.unassigned) == 0
      error_message = "These exemptions name an assignment this root does not make: ${join(", ", local.unassigned)}. assignment is one of ${join(", ", sort(keys(local.guardrails)))}."
    }
  }
}
