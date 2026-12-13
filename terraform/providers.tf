# Signs in from the environment: ARM_CLIENT_ID, ARM_TENANT_ID, ARM_SUBSCRIPTION_ID and ARM_USE_OIDC
# in the deploy workflow, or your Azure CLI session on your own machine. The identity needs Resource
# Policy Contributor on the management group (to create definitions, initiatives, assignments and
# exemptions there); nothing here deploys or modifies resources, so no assignment has an identity.
provider "azurerm" {
  features {}
}
