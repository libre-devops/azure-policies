locals {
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
    "guardrails-endpoint"    = {}
    "guardrails-identity"    = { effect = "Audit", denyActionEffect = "AuditAction" }
    "guardrails-key-vault"   = { effect = "Audit" }
    "guardrails-messaging"   = { effect = "Audit" }
    "guardrails-network"     = { effect = "Audit" }
    "guardrails-storage"     = { effect = "Audit" }
    "guardrails-tagging"     = { effect = "Audit", tagName = "Environment", allowedValues = ["prd", "ppd", "tst", "dev"] }
  }

  # The guardrails with members that can deploy what is missing (their initiative's
  # metadata.deployIfNotExists: those members, and the roles they deploy with). Each reports
  # (AuditIfNotExists) until var.deploy names it; only then is its assignment given a managed
  # identity holding those roles, and only once var.remediate names it too are the machines that
  # already exist put right (docs/rollout.md).
  initiatives = {
    for name in keys(local.guardrails) :
    name => jsondecode(file("${path.module}/../library/initiatives/${name}.json")).properties
  }
  can_deploy = {
    for name, initiative in local.initiatives :
    name => initiative.metadata.deployIfNotExists if can(initiative.metadata.deployIfNotExists)
  }
  parameters = {
    for name, given in local.guardrails : name => merge(
      given,
      contains(keys(local.can_deploy), name) ? {
        deployIfNotExistsEffect = contains(var.deploy, name) ? "DeployIfNotExists" : "AuditIfNotExists"
      } : {},
    )
  }
  deploying = { for name, deploys in local.can_deploy : name => deploys if contains(var.deploy, name) }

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
  version = "~> 5.3"

  scope_id                       = var.management_group_id
  definition_management_group_id = coalesce(var.definition_management_group_id, var.management_group_id)

  # Every definition and initiative in library/ is created, under its own name.
  policy_library_path        = "${path.module}/../library"
  policy_library_name_suffix = var.name_suffix

  policy_assignments = {
    for name, parameters in local.parameters : name => {
      set_definition_key = name
      display_name       = local.initiatives[name].displayName
      description        = local.initiatives[name].description
      parameters         = parameters
      non_compliance_messages = [{
        content = "This breaks the ${trimprefix(name, "guardrails-")} guardrails. What each one asks, and how to ask for an exemption: ${var.docs_url}#${name}"
      }]
      # Only a guardrail that deploys has an identity, and so the roles its members ask for.
      location                     = contains(keys(local.deploying), name) ? var.location : null
      identity                     = contains(keys(local.deploying), name) ? { type = "SystemAssigned", identity_ids = null } : null
      identity_role_definition_ids = try(local.deploying[name].roleDefinitionIds, null)
      # One remediation task per member that deploys, at the management group: each acts on the
      # last compliance scan, so it is added in an apply after the one that started deploying.
      remediations = contains(var.remediate, name) && contains(keys(local.deploying), name) ? {
        for reference in local.deploying[name].referenceIds : reference => {
          policy_definition_reference_id = reference
        }
      } : null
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
      condition     = length(setsubtract(var.deploy, keys(local.can_deploy))) == 0
      error_message = "deploy names guardrails with nothing to deploy: ${join(", ", setsubtract(var.deploy, keys(local.can_deploy)))}. Those that can: ${join(", ", sort(keys(local.can_deploy)))}."
    }
    precondition {
      condition     = length(setsubtract(var.remediate, var.deploy)) == 0
      error_message = "remediate names guardrails that do not deploy: ${join(", ", setsubtract(var.remediate, var.deploy))}. Add each to deploy first, in an apply of its own."
    }
    precondition {
      condition     = length(local.unassigned) == 0
      error_message = "These exemptions name an assignment this root does not make: ${join(", ", local.unassigned)}. assignment is one of ${join(", ", sort(keys(local.guardrails)))}."
    }
  }
}
