# Deploying

[terraform](../terraform) creates every definition and initiative in [library](../library) in one
management group, assigns each guardrail there, and makes the exemptions, through the
[policy](https://github.com/libre-devops/terraform-azurerm-policy) module.

## What it needs

- **A management group.** Every subscription beneath it is governed. Try a rollout on a management
  group of its own first, with a test subscription in it.
- **An identity that applies**, with Resource Policy Contributor on that management group, to
  create definitions, initiatives, assignments and exemptions. As deployed, every guardrail reports,
  so no assignment has a managed identity and nothing needs a role beyond that.
- **An identity that plans**, with Reader on that management group. A pull request runs the workflow
  as its own branch has it, so whoever can push a branch chooses what this identity does, before any
  review. Do not let pull requests sign in as the identity that applies.
- **For a guardrail that deploys** (the root's `deploy` variable, such as
  `["guardrails-endpoint"]`): its assignment gets a managed identity, which the identity applying
  must grant the roles its members deploy with ([guardrails.md](guardrails.md) lists them). Give it
  Role Based Access Control Administrator on the management group too, ideally with a condition
  allowing only those roles, rather than Owner or User Access Administrator. The managed identity
  is kept in the root's `location`.
- **State** in an Azure storage account. Both identities need Storage Blob Data Contributor on its
  container, as they sign in to it with Entra ID, and Storage Account Contributor on the account: the
  workflow opens the account's firewall to its runner, and puts it back afterwards.

## The workflow

[deploy.yml](../.github/workflows/deploy.yml) plans on a pull request and plans and applies on
main, through [libre-devops/terraform-azure](https://github.com/libre-devops/terraform-azure)
with OIDC: no secret is stored. It does nothing until the repository variable `DEPLOY_ENABLED` is
`true`. Set these repository variables first:

| Variable | What it is |
| -------- | ---------- |
| `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | the tenant, and any subscription in it that both identities can read |
| `AZURE_CLIENT_ID` | the identity that applies, with a federated credential for this repository's production environment and nothing else |
| `AZURE_PLAN_CLIENT_ID` | the identity that plans, with a federated credential for this repository's pull requests |
| `MANAGEMENT_GROUP_ID` | `/providers/Microsoft.Management/managementGroups/NAME` |
| `TFSTATE_RESOURCE_GROUP`, `TFSTATE_STORAGE_ACCOUNT`, `TFSTATE_BLOB_CONTAINER` | where the state lives |
| `TERRAFORM_WORKSPACE` | optional: the workspace the state is kept in, `prod` when it is not set |
| `DEPLOY_GUARDRAILS`, `REMEDIATE_GUARDRAILS` | optional: the root's `deploy` and `remediate`, each a list such as `["guardrails-endpoint"]` ([rollout.md](rollout.md#guardrails-that-deploy)) |

A federated credential matches the subject GitHub puts in the token: `repo:OWNER/REPOSITORY:pull_request`
and `repo:OWNER/REPOSITORY:environment:production`. In a repository created after 15 July 2026 it
carries their ids too: `repo:OWNER@ID/REPOSITORY@ID:pull_request`
([GitHub's page on it](https://docs.github.com/en/actions/reference/security/oidc)).

Give the production environment required reviewers, and let only the main branch deploy to it: each
apply waits for a reviewer, and no pull request can ask for its identity. A change to a repository
variable starts nothing by itself: run the Deploy workflow on main after it.

## From your own machine

Copy `terraform/backend_override.tf.example` to `terraform/backend_override.tf` (git ignores it)
for a plan without the remote state, then:

```shell
az login
export ARM_SUBSCRIPTION_ID=00000000-0000-0000-0000-000000000000
terraform -chdir=terraform init -reconfigure
terraform -chdir=terraform plan -var management_group_id=/providers/Microsoft.Management/managementGroups/platform-test
```

Never apply from it to a management group the workflow manages: that state would not know about
the workflow's assignments.

## Two stacks

Assignments are named after the guardrail, so each stack needs a management group of its own to assign
them to, and a state of its own. The second can keep its definitions in the first's management group,
when that is above its own: set `definition_management_group_id` to it, and `name_suffix` (`-test`,
say) to tell its definitions and initiatives from the first's.
