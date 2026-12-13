# The library as Terraform plans it, with Azure mocked: no tenant and no credentials. These are the
# house rules for deploying it: every definition and initiative is created, every initiative is
# assigned with only the parameters it has, and exemptions are temporary and name a real guardrail.

mock_provider "azurerm" {}

variables {
  management_group_id = "/providers/Microsoft.Management/managementGroups/platform"
  exemptions_dir      = "./tests/fixtures/exemptions"
  # A fixed day, before any fixture's exemption lapses, so the runs check the house rules and not
  # the calendar.
  as_of = "2027-01-01"
}

run "every_library_file_is_created" {
  command = plan

  assert {
    condition     = length(output.library.definitions) == length(fileset("${path.module}/../library/definitions", "**/*.json"))
    error_message = "Every file under library/definitions should be one definition."
  }

  assert {
    condition     = length(output.library.initiatives) == length(fileset("${path.module}/../library/initiatives", "*.json"))
    error_message = "Every file under library/initiatives should be one initiative."
  }
}

run "every_initiative_is_assigned" {
  command = plan

  assert {
    condition     = toset(keys(local.guardrails)) == toset(keys(output.library.initiatives))
    error_message = "Each initiative in library/initiatives is assigned in main.tf's guardrails, and nothing else is: add or remove it there too."
  }
}

run "assignments_give_only_known_parameters" {
  command = plan

  assert {
    condition = alltrue(flatten([
      for name, parameters in local.parameters : [
        for parameter in keys(parameters) :
        contains(keys(jsondecode(file("${path.module}/../library/initiatives/${name}.json")).properties.parameters), parameter)
      ]
    ]))
    error_message = "A guardrail in main.tf is given a parameter its initiative does not have, which Azure refuses: see library/initiatives/<name>.json for each one's parameters."
  }
}

run "exemptions_are_made" {
  command = plan

  assert {
    condition     = toset(keys(module.policy.policy_exemptions)) == toset(["firewall-mitigated", "legacy-sftp-shared-key"])
    error_message = "Each exemption file should be one exemption, named after its file."
  }

  assert {
    condition     = output.exemptions["legacy-sftp-shared-key"].expires == "2027-03-31"
    error_message = "An exemption's expiry should be read as written."
  }
}

run "a_lapsed_exemption_fails_the_plan" {
  command = plan

  variables {
    exemptions_dir = "./tests/fixtures/exemptions-lapsed"
  }

  expect_failures = [terraform_data.exemption_rules]
}

run "an_exemption_for_no_guardrail_fails_the_plan" {
  command = plan

  variables {
    exemptions_dir = "./tests/fixtures/exemptions-unassigned"
  }

  expect_failures = [terraform_data.exemption_rules]
}

run "a_guardrail_that_can_deploy_reports_until_deploy_names_it" {
  command = plan

  assert {
    condition     = local.parameters["guardrails-endpoint"].deployIfNotExistsEffect == "AuditIfNotExists"
    error_message = "guardrails-endpoint should report (AuditIfNotExists) until deploy names it."
  }

  assert {
    condition     = length(module.policy.identity_role_assignment_ids) == 0 && length(module.policy.remediation_ids) == 0
    error_message = "No guardrail should have an identity, roles or remediation tasks until it deploys."
  }
}

run "deploying_gives_the_assignment_an_identity_with_its_members_roles" {
  command = plan

  variables {
    deploy = ["guardrails-endpoint"]
  }

  assert {
    condition     = local.parameters["guardrails-endpoint"].deployIfNotExistsEffect == "DeployIfNotExists"
    error_message = "A guardrail deploy names should have deployIfNotExistsEffect DeployIfNotExists."
  }

  assert {
    condition = (
      length(module.policy.identity_role_assignment_ids) == 1
      && alltrue([for key in keys(module.policy.identity_role_assignment_ids) : strcontains(key, "guardrails-endpoint") && endswith(key, "b24988ac-6180-42a0-ab88-20f7382dd24c")])
    )
    error_message = "guardrails-endpoint's identity should be granted the one role its members ask for (Contributor), and nothing else should have an identity."
  }

  assert {
    condition     = length(module.policy.remediation_ids) == 0
    error_message = "Remediation tasks should wait for remediate."
  }
}

run "remediating_adds_a_task_per_member_that_deploys" {
  command = plan

  variables {
    deploy    = ["guardrails-endpoint"]
    remediate = ["guardrails-endpoint"]
  }

  assert {
    condition = toset(keys(module.policy.remediation_ids)) == toset([
      for reference in ["mde-windows-vms", "mde-linux-vms", "mde-windows-arc", "mde-linux-arc"] : "guardrails-endpoint|${reference}"
    ])
    error_message = "remediate should add one task for each member of guardrails-endpoint that deploys."
  }
}

run "remediating_a_guardrail_that_does_not_deploy_fails_the_plan" {
  command = plan

  variables {
    remediate = ["guardrails-endpoint"]
  }

  expect_failures = [terraform_data.exemption_rules]
}

run "deploying_a_guardrail_with_nothing_to_deploy_fails_the_plan" {
  command = plan

  variables {
    deploy = ["guardrails-storage"]
  }

  expect_failures = [terraform_data.exemption_rules]
}
