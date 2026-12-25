# Azure Policy as code: definitions, initiatives and exemptions, built and checked offline and
# deployed with Terraform. Run `just` to list the recipes.
#
# Needs uv (which runs ldo and the Python scripts), PowerShell 7.4 or later (which runs
# LibreDevOpsHelpers and the PowerShell scripts) and Terraform; the Azure CLI only to refresh the
# built-ins. Each recipe is plain commands, so the same justfile runs in sh on Linux and macOS and
# in PowerShell on Windows.

set windows-shell := ["pwsh", "-NoLogo", "-NoProfile", "-Command"]

# The ldo that checks the files, a release from PyPI (Renovate moves it), run by uv without installing it.
ldo := "uvx --from libre-devops-helpers==0.21.1 ldo"

# The ruff that checks the Python scripts, run the same way.
ruff := "uvx ruff==0.17.8"

# List the recipes.
default:
    @just --list --unsorted

# Everything CI checks: the files, the house rules, the initiatives in step, the definitions' test cases, the Terraform, and the PowerShell.
check: lint test gate terraform pwsh-check

# Early validation with ldo, offline: JSON and YAML that Azure or Terraform reads differently, each manifest, test file and template against its schema, the house rules for definitions, tests and exemptions (each exemption against its schema too), the initiatives and catalogue in step with the manifests, and the Python scripts (ruff).
lint:
    {{ ldo }} json check library templates/definition.json --strict
    {{ ldo }} yaml check initiatives tests templates --strict
    {{ ldo }} yaml check initiatives templates/initiative.yaml --strict --schema schema/initiative.schema.json
    {{ ldo }} yaml check tests templates/definition-tests.yaml --strict --schema schema/definition-tests.schema.json
    {{ ldo }} yaml check templates/exemption.yaml --strict --schema schema/exemption.schema.json
    uv run --script scripts/check_library.py --ldo "{{ ldo }}"
    uv run --script scripts/build_initiatives.py --ldo "{{ ldo }}" --check
    {{ ruff }} check scripts
    {{ ruff }} format --check scripts

# The same early validation and test cases through LibreDevOpsHelpers, the PowerShell module.
gate:
    pwsh -NoLogo -NoProfile -File scripts/Test-PolicyLibrary.ps1

# Fail when an exemption ends within this many days, so it is renewed or deleted while it still applies. CI runs it every week.
exemptions-due days="14":
    uv run --script scripts/check_library.py --ldo "{{ ldo }}" --exemptions-due {{ days }}

# Run every definition's test cases with ldo's offline policy evaluator, against the aliases in
# tests/aliases.json: this library's own definitions, then the built-ins with cases in
# tests/builtins, as the initiatives pin them.
test:
    {{ ldo }} azure policy test library/definitions --tests tests/definitions --aliases tests/aliases.json
    {{ ldo }} azure policy test tests/builtins/definitions --tests tests/builtins/cases --aliases tests/aliases.json

# Fetch the aliases the definitions and tests read into tests/aliases.json (az signed in to any
# tenant, read only). Add a type here when a definition starts reading it; the diff is what Microsoft changed.
aliases:
    {{ ldo }} azure policy aliases Microsoft.Compute/disks Microsoft.Compute/virtualMachines Microsoft.Compute/virtualMachines/extensions Microsoft.Consumption/budgets Microsoft.HybridCompute/machines Microsoft.HybridCompute/machines/extensions Microsoft.KeyVault/vaults Microsoft.Network/networkSecurityGroups Microsoft.Network/networkSecurityGroups/securityRules Microsoft.Network/publicIPAddresses Microsoft.Network/virtualNetworks Microsoft.Network/virtualNetworks/subnets Microsoft.Network/virtualNetworks/virtualNetworkPeerings Microsoft.Storage/storageAccounts Microsoft.Web/serverFarms --save tests/aliases.json

# Write library/initiatives from initiatives/*.yaml, with docs/guardrails.md and the README's summary.
build:
    uv run --script scripts/build_initiatives.py --ldo "{{ ldo }}"

# List Azure's built-ins now (az, signed in to any tenant), write initiatives/builtins.lock.json from them, and build. Its diff is what Microsoft changed.
refresh-builtins:
    uv run --script scripts/build_initiatives.py --ldo "{{ ldo }}" --refresh

# Check the Terraform: its format, that it is valid, and the house rules in terraform/tests, with Azure mocked.
terraform: init
    terraform -chdir=terraform fmt -check -recursive
    terraform -chdir=terraform validate
    terraform -chdir=terraform test

# Check the repository's own PowerShell: PSScriptAnalyzer with PSScriptAnalyzerSettings.psd1, then the Pester tests.
pwsh-check:
    pwsh -NoLogo -NoProfile -File scripts/Test-PowerShell.ps1

# Format the Terraform.
fmt:
    terraform -chdir=terraform fmt -recursive

# Fetch the module and the provider, without the remote state (a plan needs that: see docs/deploying.md).
init:
    terraform -chdir=terraform init -backend=false -input=false
