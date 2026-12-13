# Deploying

[terraform](../terraform) creates every definition and initiative in [library](../library) in one
management group, assigns each guardrail there, and makes the exemptions, through the
[policy](https://github.com/libre-devops/terraform-azurerm-policy) module.

## What it needs

- **A management group.** Every subscription beneath it is governed. Try a rollout on a management
  group of its own first, with a test subscription in it.
- **An identity** with Resource Policy Contributor on that management group, to create
  definitions, initiatives, assignments and exemptions. As deployed, every guardrail reports, so no
  assignment has a managed identity and nothing needs a role beyond that.
- **For a guardrail that deploys** (the root's `deploy` variable, such as
  `["guardrails-endpoint"]`): its assignment gets a managed identity, which the identity applying
  must grant the roles its members deploy with ([guardrails.md](guardrails.md) lists them). Give it
  Role Based Access Control Administrator on the management group too, ideally with a condition
  allowing only those roles, rather than Owner or User Access Administrator. The managed identity
  is kept in the root's `location`.
- **State** in an Azure storage account, which the identity can read and write.

## The workflow

[deploy.yml](../.github/workflows/deploy.yml) plans on a pull request and plans and applies on
main, through [libre-devops/terraform-azure](https://github.com/libre-devops/terraform-azure)
with OIDC: no secret is stored. It does nothing until the repository variable `DEPLOY_ENABLED` is
`true`. Set these repository variables first:

| Variable | What it is |
| -------- | ---------- |
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | the identity, with a federated credential for this repository's main branch, pull requests and the production environment |
| `MANAGEMENT_GROUP_ID` | `/providers/Microsoft.Management/managementGroups/NAME` |
| `TFSTATE_RESOURCE_GROUP`, `TFSTATE_STORAGE_ACCOUNT`, `TFSTATE_BLOB_CONTAINER` | where the state lives |

Give the production environment required reviewers: each apply waits for one.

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

## Two stacks under one management group

Set `name_suffix` (`-test`, say) on the second, so its definitions and initiatives do not collide
with the first's. Assignments are named after the guardrail, so give the second stack its own
management group.
