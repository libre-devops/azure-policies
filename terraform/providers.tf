# Signs in from the environment: ARM_CLIENT_ID, ARM_TENANT_ID, ARM_SUBSCRIPTION_ID and ARM_USE_OIDC
# in the deploy workflow, or your Azure CLI session on your own machine. The identity needs Resource
# Policy Contributor on the management group (to create definitions, initiatives, assignments and
# exemptions there), and Role Based Access Control Administrator too once var.deploy names a
# guardrail, whose assignment then has an identity to grant roles to (docs/deploying.md).
provider "azurerm" {
  features {}
}
