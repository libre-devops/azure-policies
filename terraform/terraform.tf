terraform {
  required_version = ">= 1.17.0, < 2.0.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 5.0.0, < 6.0.0"
    }
  }

  # State lives in an Azure storage account. The deploy workflow names the account, container and
  # key with -backend-config; to plan from your own machine, see backend_override.tf.example.
  backend "azurerm" {}
}
