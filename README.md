<div align="center">

<a href="https://libredevops.org">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://libredevops.org/assets/libre-devops-white.png">
    <img alt="Libre DevOps" src="https://libredevops.org/assets/libre-devops-black.png" width="320">
  </picture>
</a>

# Azure Policies

Azure Policy as code: guardrail initiatives built from Azure's own built-ins, definitions of its own
where none does the job, and exemptions that end, deployed with Terraform.

[![CI](https://github.com/libre-devops/azure-policies/actions/workflows/ci.yml/badge.svg)](https://github.com/libre-devops/azure-policies/actions/workflows/ci.yml)
[![Terraform module](https://img.shields.io/badge/module-policy%2Fazurerm-7B42BC?logo=terraform&logoColor=white)](https://registry.terraform.io/modules/libre-devops/policy/azurerm/latest)
[![Checked with ldo](https://img.shields.io/badge/checked%20with-ldo-1793D1)](https://github.com/libre-devops/ldo-cli)
[![LibreDevOpsHelpers](https://img.shields.io/powershellgallery/v/LibreDevOpsHelpers?label=LibreDevOpsHelpers&logo=powershell&logoColor=white&color=5391FE)](https://www.powershellgallery.com/packages/LibreDevOpsHelpers)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

</div>

---

A worked example of Azure Policy for a platform team. Each guardrail is an initiative written as a
short YAML manifest that names the built-ins it gathers; `just build` turns it into the JSON Azure
takes, pinning each built-in to its major version, wiring every member's effect to one parameter,
and carrying across the Microsoft cloud security benchmark controls each maps to. Where no built-in
does the job, the library has a definition of its own, in Azure's JSON, with test cases beside it.
An exemption is a file too, with a reason, an owner and the last day it applies.

Everything is deployed by the [policy](https://github.com/libre-devops/terraform-azurerm-policy)
Terraform module, which creates every file in [library](library) as it finds it, and checked by
the Libre DevOps tools: [ldo](https://github.com/libre-devops/ldo-cli), the command line, and
[LibreDevOpsHelpers](https://github.com/libre-devops/powershell-helpers), the PowerShell module.

---

## The guardrails

<!-- BEGIN_GUARDRAILS -->
| Initiative | What it covers | Members |
| --- | --- | --- |
| [AI](docs/guardrails.md#guardrails-ai) | Azure AI services (Azure OpenAI included) and Azure AI Search: key-based (local) authentication off, network access restricted, a managed identity on Cognitive Services accounts, and resource logs on. | 7 |
| [App Service](docs/guardrails.md#guardrails-app-service) | App Service apps and function apps: HTTPS only, the latest TLS version, FTPS only, no basic (local) authentication for FTP or SCM deployments, remote debugging off, a managed identity, and public network access off. | 16 |
| [Backup](docs/guardrails.md#guardrails-backup) | Recovery Services vaults and Backup vaults keep deleted backups (soft delete), lock them against change (immutability), and Recovery Services vaults need a second person's approval for critical operations (multi-user authorisation) and refuse public network access. | 6 |
| [Compute](docs/guardrails.md#guardrails-compute) | Virtual machines and scale sets encrypt at the host, use managed disks, are backed up, and are not classic; managed disks refuse public network access for export and upload. | 5 |
| [Containers](docs/guardrails.md#guardrails-containers) | AKS clusters use Microsoft Entra ID with local accounts off, managed and workload identities, automatic cluster and node OS upgrades, Image Cleaner, the Azure Policy add-on and the Defender profile, no command invoke, and resource logs. | 17 |
| [Cost](docs/guardrails.md#guardrails-cost) | Reports unattached managed disks, public IP addresses associated with nothing, App Service plans hosting no apps, and subscriptions without a budget. | 4 |
| [Databases](docs/guardrails.md#guardrails-databases) | Azure SQL Database and Managed Instance, Azure Database for PostgreSQL and MySQL flexible servers, Cosmos DB and Azure Cache for Redis: public network access off, Microsoft Entra-only authentication (no local or access key sign-in on Cosmos DB and Redis), TLS 1.2 on SQL Database, transparent data encryption, a Microsoft Entra administrator and auditing on SQL servers, and firewall rules on Cosmos DB. | 16 |
| [Defender for Cloud](docs/guardrails.md#guardrails-defender) | Reports subscriptions without the Defender CSPM plan or the workload plans (servers, App Service, Key Vault, Storage, SQL, open-source databases, Cosmos DB, containers, Resource Manager, APIs and AI services), and without a security contact and alert emails to it and the owners. | 16 |
| [Defender for Endpoint](docs/guardrails.md#guardrails-endpoint) | Reports Azure virtual machines and Azure Arc machines, Windows and Linux, without a working Microsoft Defender for Endpoint agent (the MDE.Windows or MDE.Linux extension, provisioned), and installs it when deployIfNotExistsEffect is DeployIfNotExists. | 4 |
| [Identity and access](docs/guardrails.md#guardrails-identity) | Each subscription has more than one owner and no more than three, guest and blocked accounts hold no access, custom RBAC roles are reported, and creating, updating or deleting resources needs a multi-factor sign-in. | 10 |
| [Key Vault](docs/guardrails.md#guardrails-key-vault) | Key vaults and managed HSMs keep deleted keys, secrets and certificates (soft delete and purge protection), authorise with the Azure RBAC permission model, accept traffic only through their firewall or a private endpoint, and send their resource logs somewhere. | 6 |
| [Messaging](docs/guardrails.md#guardrails-messaging) | Event Hub and Service Bus namespaces: local (SAS key) authentication off, no authorisation rules beyond RootManageSharedAccessKey, public network access off, and resource logs on. | 8 |
| [Network](docs/guardrails.md#guardrails-network) | Network security group rules cannot open SSH, RDP or another listed port to the internet, every subnet has a network security group, subnets have no default outbound access, Application Gateway and Front Door run a web application firewall, Azure Firewall policies use threat intelligence, VPN gateways are not the basic SKU and their point-to-site users sign in with Microsoft Entra ID, and Network Watcher is on. | 9 |
| [Storage](docs/guardrails.md#guardrails-storage) | Storage accounts require secure transfer and TLS 1.2, refuse anonymous blob access and shared key authorisation, deny network access by default while letting trusted Microsoft services in, and cannot replicate objects to another tenant. | 9 |
| [Tagging](docs/guardrails.md#guardrails-tagging) | Resource groups and resources carry the tag (Environment by default) with a value in it, and the value comes from the allowed list. | 4 |
<!-- END_GUARDRAILS -->

Each is assigned at Audit to the management group you name. [docs/guardrails.md](docs/guardrails.md)
lists every member, its effect and its benchmark controls, and [docs/rollout.md](docs/rollout.md)
says how a guardrail moves from Audit to Deny.

## How it works

```mermaid
flowchart LR
    manifest["A manifest:<br/>the built-ins and<br/>definitions it gathers"] --> build["just build:<br/>versions pinned,<br/>effects wired,<br/>controls mapped"]
    lock[("The built-ins,<br/>as last checked")] --> build
    build --> checks["Early validation<br/>ldo and LibreDevOpsHelpers:<br/>JSON, YAML, schemas,<br/>house rules"]
    checks --> state["Terraform: plan,<br/>review, approve, apply"]
    state --> azure(["Azure Policy"])
```

```text
initiatives/<name>.yaml            a guardrail: its members, by display name             built
initiatives/builtins.lock.json     what the build knows of each built-in, and when it last looked
library/initiatives/<name>.json    the initiative, written by just build                  deployed
library/definitions/<area>/...     this library's own definitions, in Azure's JSON       deployed
tests/definitions/<area>/...       each definition's cases: a resource in, an effect out
exemptions/<name>.yaml             an exemption: why, who, and until when                deployed
schema/                            what a manifest, a test file and an exemption hold
templates/                         a definition, its tests, an initiative and an exemption to start from
terraform/                         assigns each guardrail through libre-devops/policy/azurerm
scripts/                           the build, the house rules, and the PowerShell that runs
                                   LibreDevOpsHelpers
```

## What is checked

| Check | What it catches | Run it with |
| ----- | --------------- | ----------- |
| JSON and YAML | broken files, and values Azure or Terraform reads differently from what was meant (a repeated key, an unquoted date), with line and column | `just lint` (ldo) and `just gate` (LibreDevOpsHelpers) |
| Schemas | a misspelt key or a missing field in a manifest, test file or exemption, with the key meant | `just lint` and `just gate` |
| Built-ins | a member that is deprecated, in preview without a reason, or named by more than one built-in; a member that always denies, or whose effect would change resources unless it is marked to deploy | `just build` and `just refresh-builtins` |
| In step | an initiative, the catalogue or the README summary that no longer matches its manifest | `just lint` |
| House rules | a definition that starts at Deny, lacks a description or its tests, or has a longer name or description than Azure takes; a test that gives a parameter the definition lacks or expects an effect it cannot give | `just lint` |
| Test cases | a definition, or a built-in with cases, that does not give each resource the outcome its case expects | `just test` (ldo) and `just gate` (LibreDevOpsHelpers) |
| Exemptions | one past its day or more than a year ahead, for no guardrail, or for a member the initiative does not have. A plan fails too on one past its day or for no guardrail, and CI fails each Monday on one that ends within two weeks | `just lint` and `just exemptions-due` |
| Terraform | every file created, every initiative assigned with only the parameters it has, exemptions that lapse failing the plan, an identity and remediation only for a guardrail that deploys, with Azure mocked | `just terraform` |
| PowerShell | PSScriptAnalyzer and the Pester tests of the repository's own scripts | `just pwsh-check` |

Each case in [tests/definitions](tests/definitions) is a resource and the outcome Azure would
give it: an effect, `compliant` or `not_applicable`. ldo and LibreDevOpsHelpers each have an offline
policy evaluator, and both have to give every case that outcome, against the aliases in
[tests/aliases.json](tests/aliases.json).

## Quickstart

You need [uv](https://docs.astral.sh/uv/), [just](https://just.systems), Terraform 1.17 or later and
PowerShell 7.4 or later.

```shell
just check           # everything CI runs
just build           # after changing a manifest or a definition
just refresh-builtins  # signed in with az: what Microsoft has changed since the lock was written
```

[docs/writing-a-policy.md](docs/writing-a-policy.md) walks through adding a definition, its tests
and a guardrail, and [docs/deploying.md](docs/deploying.md) sets up the deployment to your
management group.

## Documentation

| Page | What it covers |
| ---- | -------------- |
| [guardrails.md](docs/guardrails.md) | every initiative and member, written by `just build` |
| [writing-a-policy.md](docs/writing-a-policy.md) | a definition, its tests, a manifest, and the build |
| [rollout.md](docs/rollout.md) | from Audit to Deny, one guardrail at a time |
| [exemptions.md](docs/exemptions.md) | when to ask for one, and how |
| [deploying.md](docs/deploying.md) | the identity, the state and the workflow |
| [powershell.md](docs/powershell.md) | the same checks through LibreDevOpsHelpers |

## Licence

[MIT](LICENSE).
