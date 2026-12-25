# Guardrails

<!-- Written by `just build` from initiatives/*.yaml: edit those, not this page. -->

The initiatives in [library/initiatives](../library/initiatives), with the built-ins as checked on
2026-12-13. terraform/main.tf assigns each one at Audit, and [rollout.md](rollout.md) says how one
moves to Deny. An exemption names a member by its reference id: see [exemptions.md](exemptions.md).

Each built-in is pinned to its major version, so a breaking change in one waits for
`just refresh-builtins`. The benchmark controls are the Microsoft cloud security benchmark's, as its
initiative maps them.

| Initiative | What it covers | Members |
| --- | --- | --- |
| [AI](#guardrails-ai) | Azure AI services (Azure OpenAI included) and Azure AI Search: key-based (local) authentication off, network access restricted, a managed identity on Cognitive Services accounts, and resource logs on. | 7 |
| [App Service](#guardrails-app-service) | App Service apps and function apps: HTTPS only, the latest TLS version, FTPS only, no basic (local) authentication for FTP or SCM deployments, remote debugging off, a managed identity, and public network access off. | 16 |
| [Backup](#guardrails-backup) | Recovery Services vaults and Backup vaults keep deleted backups (soft delete), lock them against change (immutability), and Recovery Services vaults need a second person's approval for critical operations (multi-user authorisation) and refuse public network access. | 6 |
| [Compute](#guardrails-compute) | Virtual machines and scale sets encrypt at the host, use managed disks, are backed up, and are not classic; managed disks refuse public network access for export and upload. | 5 |
| [Containers](#guardrails-containers) | AKS clusters use Microsoft Entra ID with local accounts off, managed and workload identities, automatic cluster and node OS upgrades, Image Cleaner, the Azure Policy add-on and the Defender profile, no command invoke, and resource logs. | 17 |
| [Cost](#guardrails-cost) | Reports unattached managed disks, public IP addresses associated with nothing, App Service plans hosting no apps, and subscriptions without a budget. | 4 |
| [Databases](#guardrails-databases) | Azure SQL Database and Managed Instance, Azure Database for PostgreSQL and MySQL flexible servers, Cosmos DB and Azure Cache for Redis: public network access off, Microsoft Entra-only authentication (no local or access key sign-in on Cosmos DB and Redis), TLS 1.2 on SQL Database, transparent data encryption, a Microsoft Entra administrator and auditing on SQL servers, and firewall rules on Cosmos DB. | 16 |
| [Defender for Cloud](#guardrails-defender) | Reports subscriptions without the Defender CSPM plan or the workload plans (servers, App Service, Key Vault, Storage, SQL, open-source databases, Cosmos DB, containers, Resource Manager, APIs and AI services), and without a security contact and alert emails to it and the owners. | 16 |
| [Defender for Endpoint](#guardrails-endpoint) | Reports Azure virtual machines and Azure Arc machines, Windows and Linux, without a working Microsoft Defender for Endpoint agent (the MDE.Windows or MDE.Linux extension, provisioned), and installs it when deployIfNotExistsEffect is DeployIfNotExists. | 4 |
| [Identity and access](#guardrails-identity) | Each subscription has more than one owner and no more than three, guest and blocked accounts hold no access, custom RBAC roles are reported, and creating, updating or deleting resources needs a multi-factor sign-in. | 10 |
| [Key Vault](#guardrails-key-vault) | Key vaults and managed HSMs keep deleted keys, secrets and certificates (soft delete and purge protection), authorise with the Azure RBAC permission model, accept traffic only through their firewall or a private endpoint, and send their resource logs somewhere. | 6 |
| [Messaging](#guardrails-messaging) | Event Hub and Service Bus namespaces: local (SAS key) authentication off, no authorisation rules beyond RootManageSharedAccessKey, public network access off, and resource logs on. | 8 |
| [Network](#guardrails-network) | Network security group rules cannot open SSH, RDP or another listed port to the internet, every subnet has a network security group, subnets have no default outbound access, Application Gateway and Front Door run a web application firewall, Azure Firewall policies use threat intelligence, VPN gateways are not the basic SKU and their point-to-site users sign in with Microsoft Entra ID, and Network Watcher is on. | 9 |
| [Storage](#guardrails-storage) | Storage accounts require secure transfer and TLS 1.2, refuse anonymous blob access and shared key authorisation, deny network access by default while letting trusted Microsoft services in, and cannot replicate objects to another tenant. | 9 |
| [Tagging](#guardrails-tagging) | Resource groups and resources carry the tag (Environment by default) with a value in it, and the value comes from the allowed list. | 4 |

## guardrails-ai

**Guardrails: AI**, version 1.0.0. Azure AI services (Azure OpenAI included) and Azure AI Search: key-based (local) authentication off, network access restricted, a managed identity on Cognitive Services accounts, and resource logs on.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `azure-ai-services-resources-key-access-disabled-disable-local` | [Azure AI Services resources should have key access disabled (disable local authentication)](https://www.azadvertizer.net/azpolicyadvertizer/71ef260a-8f18-47b7-abcb-62d0673d94dc.html) | effect | 1.*.* | IM-1 |
| `azure-ai-services-resources-restrict-network-access` | [Azure AI Services resources should restrict network access](https://www.azadvertizer.net/azpolicyadvertizer/037eea7a-bd0a-46c5-9a66-03aea78705d3.html) | effect | 3.*.* | NS-2 |
| `cognitive-services-accounts-use-managed-identity` | [Cognitive Services accounts should use a managed identity](https://www.azadvertizer.net/azpolicyadvertizer/fe3fd216-4f83-4fc1-8984-2bbec80a3418.html) | effect | 1.*.* | IM-3 |
| `diagnostic-logs-azure-ai-services-resources-enabled` | [Diagnostic logs in Azure AI services resources should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/1b4d1c4e-934c-4703-944c-27c82c06bebb.html) | auditIfNotExistsEffect | 1.*.* | LT-3 |
| `azure-ai-search-services-local-authentication-methods-disabled` | [Azure AI Search services should have local authentication methods disabled](https://www.azadvertizer.net/azpolicyadvertizer/6300012e-e9a4-4649-b41f-a85f5c43be91.html) | effect | 1.*.* | IM-1 |
| `azure-ai-search-services-disable-public-network-access` | [Azure AI Search services should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/ee980b6d-0eca-4501-8d54-f6290fd512c3.html) | effect | 1.*.* | NS-2 |
| `resource-logs-search-services-enabled` | [Resource logs in Search services should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/b4330a05-a843-4bc8-bf9a-cacce50c67f4.html) | auditIfNotExistsEffect | 5.*.* | LT-3 |

## guardrails-app-service

**Guardrails: App Service**, version 1.0.0. App Service apps and function apps: HTTPS only, the latest TLS version, FTPS only, no basic (local) authentication for FTP or SCM deployments, remote debugging off, a managed identity, and public network access off.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `app-service-apps-only-accessible-over-https` | [App Service apps should only be accessible over HTTPS](https://www.azadvertizer.net/azpolicyadvertizer/a4af4a39-4135-47fb-b175-47fbdf85311d.html) | effect | 4.*.* | DP-3 |
| `function-apps-only-accessible-over-https` | [Function apps should only be accessible over HTTPS](https://www.azadvertizer.net/azpolicyadvertizer/6d555dd1-86f2-4f1c-8ed7-5abae7c6cbab.html) | effect | 5.*.* | DP-3 |
| `app-service-apps-use-latest-tls-version` | [App Service apps should use the latest TLS version](https://www.azadvertizer.net/azpolicyadvertizer/f0e6e85b-9b9f-4a4b-b67b-f730d42f1b0b.html) | auditIfNotExistsEffect | 2.*.* | DP-3, NS-8 |
| `function-apps-use-latest-tls-version` | [Function apps should use the latest TLS version](https://www.azadvertizer.net/azpolicyadvertizer/f9d614c5-c173-4d56-95a7-b4437057d193.html) | auditIfNotExistsEffect | 2.*.* | DP-3, NS-8 |
| `app-service-apps-require-ftps-only` | [App Service apps should require FTPS only](https://www.azadvertizer.net/azpolicyadvertizer/4d24b6d4-5e53-4a4f-a7f4-618fa573ee4b.html) | auditIfNotExistsEffect | 3.*.* | DP-3 |
| `function-apps-require-ftps-only` | [Function apps should require FTPS only](https://www.azadvertizer.net/azpolicyadvertizer/399b2637-a50f-4f95-96f8-3a145476eb15.html) | auditIfNotExistsEffect | 3.*.* | DP-3 |
| `app-service-apps-local-authentication-methods-disabled-ftp` | [App Service apps should have local authentication methods disabled for FTP deployments](https://www.azadvertizer.net/azpolicyadvertizer/871b205b-57cf-4e1e-a234-492616998bf7.html) | auditIfNotExistsEffect | 1.*.* | IM-1 |
| `app-service-apps-local-authentication-methods-disabled-scm-site` | [App Service apps should have local authentication methods disabled for SCM site deployments](https://www.azadvertizer.net/azpolicyadvertizer/aede300b-d67f-480a-ae26-4b3dfb1a1fdc.html) | auditIfNotExistsEffect | 1.*.* | IM-1 |
| `function-apps-local-authentication-methods-disabled-ftp` | [Function apps should have local authentication methods disabled for FTP deployments](https://www.azadvertizer.net/azpolicyadvertizer/3357bf2d-1d96-4829-9724-998ef6e7b1d2.html) | auditIfNotExistsEffect | 1.*.* |  |
| `function-apps-local-authentication-methods-disabled-scm-site` | [Function apps should have local authentication methods disabled for SCM site deployments](https://www.azadvertizer.net/azpolicyadvertizer/5826c6cd-9302-4aee-bced-3b1698a08f29.html) | auditIfNotExistsEffect | 1.*.* |  |
| `app-service-apps-remote-debugging-turned-off` | [App Service apps should have remote debugging turned off](https://www.azadvertizer.net/azpolicyadvertizer/cb510bfd-1cba-4d9f-a230-cb0976f4bb71.html) | auditIfNotExistsEffect | 2.*.* | PV-2 |
| `function-apps-remote-debugging-turned-off` | [Function apps should have remote debugging turned off](https://www.azadvertizer.net/azpolicyadvertizer/0e60b895-3786-45da-8377-9c6b4b6ac5f9.html) | auditIfNotExistsEffect | 2.*.* | PV-2 |
| `app-service-apps-use-managed-identity` | [App Service apps should use managed identity](https://www.azadvertizer.net/azpolicyadvertizer/2b9ad585-36bc-4615-b300-fd4435808332.html) | auditIfNotExistsEffect | 3.*.* | IM-3 |
| `function-apps-use-managed-identity` | [Function apps should use managed identity](https://www.azadvertizer.net/azpolicyadvertizer/0da106f2-4ca3-48e8-bc85-c638fe6aea8f.html) | auditIfNotExistsEffect | 3.*.* | IM-3 |
| `app-service-apps-disable-public-network-access` | [App Service apps should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/1b5ef780-c53c-4a64-87f3-bb9c8c8094ba.html) | effect | 1.*.* | NS-2 |
| `function-apps-disable-public-network-access` | [Function apps should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/969ac98b-88a8-449f-883c-2e9adb123127.html) | effect | 1.*.* | NS-2 |

## guardrails-backup

**Guardrails: Backup**, version 1.0.0. Recovery Services vaults and Backup vaults keep deleted backups (soft delete), lock them against change (immutability), and Recovery Services vaults need a second person's approval for critical operations (multi-user authorisation) and refuse public network access.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `lockedOnly` | `false` | any |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditEffect` | `"Audit"` | Audit, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `soft-delete-must-enabled-recovery-services-vaults` | [Soft delete must be enabled for Recovery Services Vaults.](https://www.azadvertizer.net/azpolicyadvertizer/31b8092a-36b8-434b-9af7-5ec844364148.html) | auditEffect | 1.*.* | BR-2 |
| `immutability-must-enabled-recovery-services-vaults` | [Immutability must be enabled for Recovery Services vaults](https://www.azadvertizer.net/azpolicyadvertizer/d6f6f560-14b7-49a4-9fc8-d2c3a9807868.html) | auditEffect | 1.*.* | BR-2 |
| `multi-user-authorization-mua-must-enabled-recovery-services` | [Multi-User Authorization (MUA) must be enabled for Recovery Services Vaults.](https://www.azadvertizer.net/azpolicyadvertizer/c7031eab-0fc0-4cd9-acd0-4497bd66d91a.html) | auditEffect | 1.*.* | PA-1 |
| `azure-recovery-services-vaults-disable-public-network-access` | [Azure Recovery Services vaults should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/9ebbbba3-4d65-4da9-bb67-b22cfaaff090.html) | effect | 1.*.* | NS-2 |
| `soft-delete-enabled-backup-vaults` | [Soft delete should be enabled for Backup Vaults](https://www.azadvertizer.net/azpolicyadvertizer/9798d31d-6028-4dee-8643-46102185c016.html) | auditEffect | 1.*.* | BR-2 |
| `immutability-must-enabled-backup-vaults` | [Immutability must be enabled for backup vaults](https://www.azadvertizer.net/azpolicyadvertizer/2514263b-bc0d-4b06-ac3e-f262c0979018.html) | auditEffect | 1.*.* | BR-2 |

## guardrails-compute

**Guardrails: Compute**, version 1.0.0. Virtual machines and scale sets encrypt at the host, use managed disks, are backed up, and are not classic; managed disks refuse public network access for export and upload.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `virtual-machines-virtual-machine-scale-sets-encryption-at-host` | [Virtual machines and virtual machine scale sets should have encryption at host enabled](https://www.azadvertizer.net/azpolicyadvertizer/fc4d8e41-e223-45ea-9bf5-eada37891d87.html) | effect | 1.*.* | DP-4 |
| `audit-vms-that-do-not-use-managed-disks` | [Audit VMs that do not use managed disks](https://www.azadvertizer.net/azpolicyadvertizer/06a78e20-9358-41c9-923c-fb736d382a4d.html) | fixed | 1.*.* |  |
| `managed-disks-disable-public-network-access` | [Managed disks should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/8405fdab-1faf-48aa-b702-999c9c172094.html) | effect | 2.*.* | NS-2 |
| `azure-backup-enabled-virtual-machines` | [Azure Backup should be enabled for Virtual Machines](https://www.azadvertizer.net/azpolicyadvertizer/013e242c-8828-4970-87b3-ab247555486d.html) | auditIfNotExistsEffect | 3.*.* | BR-1, BR-2 |
| `virtual-machines-migrated-new-azure-resource-manager-resources` | [Virtual machines should be migrated to new Azure Resource Manager resources](https://www.azadvertizer.net/azpolicyadvertizer/1d84d5fb-01f6-4d12-ba4f-4a26081d403d.html) | effect | 1.*.* | AM-2 |

## guardrails-containers

**Guardrails: Containers**, version 1.0.0. AKS clusters use Microsoft Entra ID with local accounts off, managed and workload identities, automatic cluster and node OS upgrades, Image Cleaner, the Azure Policy add-on and the Defender profile, no command invoke, and resource logs. Container registries refuse unrestricted network access, the admin account, anonymous pulls and ARM audience tokens. Container apps answer over HTTPS only and use a managed identity.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |
| `auditEffect` | `"Audit"` | Audit, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `azure-kubernetes-service-clusters-enable-microsoft-entra-id` | [Azure Kubernetes Service Clusters should enable Microsoft Entra ID integration](https://www.azadvertizer.net/azpolicyadvertizer/450d2877-ebea-41e8-b00c-e286317d21bf.html) | auditEffect | 1.*.* | IM-1 |
| `azure-kubernetes-service-clusters-local-authentication-methods` | [Azure Kubernetes Service Clusters should have local authentication methods disabled](https://www.azadvertizer.net/azpolicyadvertizer/993c2fcd-2b29-49d2-9eb0-df2c3a730c32.html) | auditEffect | 2.*.* | IM-1 |
| `azure-kubernetes-service-clusters-use-managed-identities` | [Azure Kubernetes Service Clusters should use managed identities](https://www.azadvertizer.net/azpolicyadvertizer/da6e2401-19da-4532-9141-fb8fbde08431.html) | auditEffect | 1.*.* | IM-3 |
| `azure-kubernetes-service-clusters-enable-workload-identity` | [Azure Kubernetes Service Clusters should enable workload identity](https://www.azadvertizer.net/azpolicyadvertizer/2cc2e023-0dac-4046-875b-178f683929d5.html) | auditEffect | 1.*.* |  |
| `azure-kubernetes-service-clusters-enable-cluster-auto-upgrade` | [Azure Kubernetes Service Clusters should enable cluster auto-upgrade](https://www.azadvertizer.net/azpolicyadvertizer/5c345cdf-2049-47e0-b8fe-b0e96bc2df35.html) | auditEffect | 1.*.* |  |
| `azure-kubernetes-service-clusters-enable-node-os-auto-upgrade` | [Azure Kubernetes Service Clusters should enable node os auto-upgrade](https://www.azadvertizer.net/azpolicyadvertizer/04408ca5-aa10-42ce-8536-98955cdddd4c.html) | auditEffect | 1.*.* |  |
| `azure-kubernetes-service-clusters-enable-image-cleaner` | [Azure Kubernetes Service Clusters should enable Image Cleaner](https://www.azadvertizer.net/azpolicyadvertizer/af3c26b2-6fad-493e-9236-9c68928516ab.html) | auditEffect | 1.*.* |  |
| `azure-kubernetes-service-clusters-disable-command-invoke` | [Azure Kubernetes Service Clusters should disable Command Invoke](https://www.azadvertizer.net/azpolicyadvertizer/89f2d532-c53c-4f8f-9afa-4927b1114a0d.html) | auditEffect | 1.*.* | PA-7 |
| `azure-policy-add-kubernetes-service-aks-installed-enabled` | [Azure Policy Add-on for Kubernetes service (AKS) should be installed and enabled on your clusters](https://www.azadvertizer.net/azpolicyadvertizer/0a15ec92-a229-4763-bb14-0ea34a568f8d.html) | auditEffect | 1.*.* | PV-2 |
| `azure-kubernetes-service-clusters-defender-profile-enabled` | [Azure Kubernetes Service clusters should have Defender profile enabled](https://www.azadvertizer.net/azpolicyadvertizer/a1840de2-8088-4ea8-b153-b4c723e9cb01.html) | auditEffect | 2.*.* | LT-1, LT-2 |
| `resource-logs-azure-kubernetes-service-enabled` | [Resource logs in Azure Kubernetes Service should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/245fc9df-fa96-4414-9a0b-3738c2f7341c.html) | auditIfNotExistsEffect | 1.*.* | LT-3 |
| `container-registries-not-allow-unrestricted-network-access` | [Container registries should not allow unrestricted network access](https://www.azadvertizer.net/azpolicyadvertizer/d0793b48-0edc-4296-a390-4c75d1bdfd71.html) | effect | 2.*.* | NS-2 |
| `container-registries-local-admin-account-disabled` | [Container registries should have local admin account disabled.](https://www.azadvertizer.net/azpolicyadvertizer/dc921057-6b28-4fbe-9b83-f7bec05db6c2.html) | effect | 1.*.* | IM-1 |
| `container-registries-anonymous-authentication-disabled` | [Container registries should have anonymous authentication disabled.](https://www.azadvertizer.net/azpolicyadvertizer/9f2dea28-e834-476c-99c5-3507b4728395.html) | effect | 1.*.* | IM-1 |
| `container-registries-arm-audience-token-authentication-disabled` | [Container registries should have ARM audience token authentication disabled.](https://www.azadvertizer.net/azpolicyadvertizer/42781ec6-6127-4c30-bdfa-fb423a0047d3.html) | effect | 1.*.* | IM-1 |
| `container-apps-only-accessible-over-https` | [Container Apps should only be accessible over HTTPS](https://www.azadvertizer.net/azpolicyadvertizer/0e80e269-43a4-4ae9-b5bc-178126b8a5cb.html) | effect | 1.*.* | DP-3 |
| `managed-identity-enabled-container-apps` | [Managed Identity should be enabled for Container Apps](https://www.azadvertizer.net/azpolicyadvertizer/b874ab2d-72dd-47f1-8cb5-4a306478a4e7.html) | effect | 1.*.* | IM-3 |

## guardrails-cost

**Guardrails: Cost**, version 1.1.0. Reports unattached managed disks, public IP addresses associated with nothing, App Service plans hosting no apps, and subscriptions without a budget.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |
| `auditEffect` | `"Audit"` | Audit, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `audit-unattached-disks` | [audit-unattached-disks](../library/definitions/cost/audit-unattached-disks.json) (this library's) | auditEffect |  |  |
| `audit-unassociated-public-ips` | [audit-unassociated-public-ips](../library/definitions/cost/audit-unassociated-public-ips.json) (this library's) | auditEffect |  |  |
| `audit-empty-app-service-plans` | [audit-empty-app-service-plans](../library/definitions/cost/audit-empty-app-service-plans.json) (this library's) | auditEffect |  |  |
| `audit-subscriptions-without-budget` | [audit-subscriptions-without-budget](../library/definitions/governance/audit-subscriptions-without-budget.json) (this library's) | auditIfNotExistsEffect |  |  |

## guardrails-databases

**Guardrails: Databases**, version 1.0.0. Azure SQL Database and Managed Instance, Azure Database for PostgreSQL and MySQL flexible servers, Cosmos DB and Azure Cache for Redis: public network access off, Microsoft Entra-only authentication (no local or access key sign-in on Cosmos DB and Redis), TLS 1.2 on SQL Database, transparent data encryption, a Microsoft Entra administrator and auditing on SQL servers, and firewall rules on Cosmos DB.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `azure-sql-database-running-tls-version-1-2-or-newer` | [Azure SQL Database should be running TLS version 1.2 or newer](https://www.azadvertizer.net/azpolicyadvertizer/32e6bbec-16b6-44c2-be37-c5b672d103cf.html) | effect | 2.*.* | DP-3, IM-4 |
| `azure-sql-database-microsoft-entra-only-authentication-enabled` | [Azure SQL Database should have Microsoft Entra-only authentication enabled](https://www.azadvertizer.net/azpolicyadvertizer/b3a22bc9-66de-45fb-98fa-00f5df42f41a.html) | effect | 1.*.* | IM-1 |
| `public-network-access-azure-sql-database-disabled` | [Public network access on Azure SQL Database should be disabled](https://www.azadvertizer.net/azpolicyadvertizer/1b8ca024-1d5c-4dec-8995-b1a932b41780.html) | effect | 1.*.* | NS-2 |
| `azure-active-directory-administrator-provisioned-sql-servers` | [An Azure Active Directory administrator should be provisioned for SQL servers](https://www.azadvertizer.net/azpolicyadvertizer/1f314764-cb73-4fc9-b863-8eca98ac36e9.html) | auditIfNotExistsEffect | 1.*.* | IM-1 |
| `auditing-sql-server-enabled` | [Auditing on SQL server should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/a6fb4358-5bf4-4ad7-ba82-2cd2f41ce5e9.html) | auditIfNotExistsEffect | 2.*.* | LT-3 |
| `transparent-data-encryption-sql-databases-enabled` | [Transparent Data Encryption on SQL databases should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/17k78e20-9358-41c9-923c-fb736d382a12.html) | auditIfNotExistsEffect | 2.*.* | DP-4 |
| `azure-sql-managed-instances-disable-public-network-access` | [Azure SQL Managed Instances should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/9dfea752-dd46-4766-aed1-c355fa93fb91.html) | effect | 1.*.* | NS-2 |
| `azure-sql-managed-instance-microsoft-entra-only-authentication` | [Azure SQL Managed Instance should have Microsoft Entra-only authentication enabled](https://www.azadvertizer.net/azpolicyadvertizer/0c28c3fb-c244-42d5-a9bf-f35f2999577b.html) | effect | 1.*.* | IM-1 |
| `public-network-access-disabled-postgresql-flexible-servers` | [Public network access should be disabled for PostgreSQL flexible servers](https://www.azadvertizer.net/azpolicyadvertizer/5e1de0e3-42cb-4ebc-a86d-61d0c619ca48.html) | effect | 3.*.* | NS-2 |
| `public-network-access-disabled-mysql-flexible-servers` | [Public network access should be disabled for MySQL flexible servers](https://www.azadvertizer.net/azpolicyadvertizer/c9299215-ae47-4f50-9c54-8a392f68a052.html) | effect | 2.*.* | NS-2 |
| `azure-mysql-flexible-server-microsoft-entra-only-authentication` | [Azure MySQL flexible server should have Microsoft Entra Only Authentication enabled](https://www.azadvertizer.net/azpolicyadvertizer/40e85574-ef33-47e8-a854-7a65c7500560.html) | auditIfNotExistsEffect | 1.*.* | DP-4 |
| `azure-cosmos-db-disable-public-network-access` | [Azure Cosmos DB should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/797b37f7-06b8-444c-b1ad-fc62867f335a.html) | effect | 1.*.* | NS-2 |
| `cosmos-db-database-accounts-local-authentication-methods` | [Cosmos DB database accounts should have local authentication methods disabled](https://www.azadvertizer.net/azpolicyadvertizer/5450f5bd-9c72-4390-a9c4-a7aba4edfdd2.html) | effect | 1.*.* | IM-1 |
| `azure-cosmos-db-accounts-firewall-rules` | [Azure Cosmos DB accounts should have firewall rules](https://www.azadvertizer.net/azpolicyadvertizer/862e97cf-49fc-4a5c-9de4-40d4e2e7c8eb.html) | effect | 2.*.* | NS-2 |
| `azure-cache-redis-disable-public-network-access` | [Azure Cache for Redis should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/470baccb-7e51-4549-8b1a-3e5be069f663.html) | effect | 1.*.* | NS-2 |
| `azure-cache-redis-not-use-access-keys-authentication` | [Azure Cache for Redis should not use access keys for authentication](https://www.azadvertizer.net/azpolicyadvertizer/3827af20-8f80-4b15-8300-6db0873ec901.html) | effect | 1.*.* |  |

## guardrails-defender

**Guardrails: Defender for Cloud**, version 1.0.0. Reports subscriptions without the Defender CSPM plan or the workload plans (servers, App Service, Key Vault, Storage, SQL, open-source databases, Cosmos DB, containers, Resource Manager, APIs and AI services), and without a security contact and alert emails to it and the owners.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `microsoft-defender-cspm-enabled` | [Microsoft Defender CSPM should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/1f90fc71-a595-4066-8974-d4d0802e8ef0.html) | auditIfNotExistsEffect | 1.*.* | IR-3, IR-5, LT-1, LT-2 |
| `azure-defender-servers-enabled` | [Azure Defender for servers should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/4da35fc9-c9e7-4960-aec9-797fe7d9051d.html) | auditIfNotExistsEffect | 1.*.* | ES-1, IR-3, IR-5, LT-1, LT-2 |
| `azure-defender-app-service-enabled` | [Azure Defender for App Service should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/2913021d-f2fd-4f3d-b958-22354e2bdbcb.html) | auditIfNotExistsEffect | 1.*.* | IR-3, IR-5, LT-1, LT-2 |
| `azure-defender-key-vault-enabled` | [Azure Defender for Key Vault should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/0e6763cc-5078-4e64-889d-ff4d9a839047.html) | auditIfNotExistsEffect | 1.*.* | DP-8, IR-3, IR-5, LT-1, LT-2 |
| `microsoft-defender-storage-enabled` | [Microsoft Defender for Storage should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/640d2586-54d2-465f-877f-9ffc1d2109f4.html) | auditIfNotExistsEffect | 1.*.* | DP-2, IR-3, IR-5, LT-1, LT-2 |
| `azure-defender-azure-sql-database-servers-enabled` | [Azure Defender for Azure SQL Database servers should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/7fe3b40f-802b-4cdd-8bd4-fd799c948cc2.html) | auditIfNotExistsEffect | 1.*.* | DP-2, IR-3, IR-5, LT-1, LT-2 |
| `azure-defender-sql-servers-machines-enabled` | [Azure Defender for SQL servers on machines should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/6581d072-105e-4418-827f-bd446d56421b.html) | auditIfNotExistsEffect | 1.*.* | DP-2, IR-3, IR-5, LT-1, LT-2 |
| `azure-defender-open-source-relational-databases-enabled` | [Azure Defender for open-source relational databases should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/0a9fbe0d-c5c4-4da8-87d8-f4fd77338835.html) | auditIfNotExistsEffect | 1.*.* | DP-2, IR-3, IR-5, LT-1, LT-2 |
| `microsoft-defender-azure-cosmos-db-enabled` | [Microsoft Defender for Azure Cosmos DB should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/adbe85b5-83e6-4350-ab58-bf3a4f736e5e.html) | auditIfNotExistsEffect | 1.*.* | LT-1 |
| `microsoft-defender-containers-enabled` | [Microsoft Defender for Containers should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/1c988dd6-ade4-430f-a608-2a3e5b0a6d38.html) | auditIfNotExistsEffect | 1.*.* | IR-3, IR-5, LT-1, LT-2 |
| `azure-defender-resource-manager-enabled` | [Azure Defender for Resource Manager should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/c3d20c29-b36d-48fe-808b-99a87530ad99.html) | auditIfNotExistsEffect | 1.*.* | IR-3, IR-5, LT-1, LT-2 |
| `microsoft-defender-apis-enabled` | [Microsoft Defender for APIs should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/7926a6d1-b268-4586-8197-e8ae90c877d7.html) | auditIfNotExistsEffect | 1.*.* | DP-1, DP-2, IR-3, IR-5, LT-1 |
| `microsoft-defender-ai-services-enabled` | [Microsoft Defender for AI Services should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/c2c0c6d8-007b-4a48-8d9b-3539bddd8e87.html) | auditIfNotExistsEffect | 1.*.* |  |
| `subscriptions-contact-email-address-security-issues` | [Subscriptions should have a contact email address for security issues](https://www.azadvertizer.net/azpolicyadvertizer/4f4f78b8-e367-4b10-a341-d9a4ad5cf1c7.html) | auditIfNotExistsEffect | 1.*.* | IR-2 |
| `email-notification-high-severity-alerts-enabled` | [Email notification for high severity alerts should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/6e2593d9-add6-4083-9c9b-4b7d2188c899.html) | auditIfNotExistsEffect | 1.*.* | IR-2 |
| `email-notification-subscription-owner-high-severity-alerts` | [Email notification to subscription owner for high severity alerts should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/0b15565f-aa9e-48ba-8619-45960f2c314d.html) | auditIfNotExistsEffect | 2.*.* | IR-2 |

## guardrails-endpoint

**Guardrails: Defender for Endpoint**, version 1.0.0. Reports Azure virtual machines and Azure Arc machines, Windows and Linux, without a working Microsoft Defender for Endpoint agent (the MDE.Windows or MDE.Linux extension, provisioned), and installs it when deployIfNotExistsEffect is DeployIfNotExists.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `deployIfNotExistsEffect` | `"AuditIfNotExists"` | DeployIfNotExists, AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `mde-windows-vms` | [[Preview]: Deploy Microsoft Defender for Endpoint agent on Windows virtual machines](https://www.azadvertizer.net/azpolicyadvertizer/1ec9c2c2-6d64-656d-6465-3ec3309b8579.html) ([tests](../tests/builtins/cases/mde-windows-vms.yaml)) | deployIfNotExistsEffect | 2.*.*-preview | ES-1 |
| `mde-linux-vms` | [[Preview]: Deploy Microsoft Defender for Endpoint agent on Linux virtual machines](https://www.azadvertizer.net/azpolicyadvertizer/d30025d0-6d64-656d-6465-67688881b632.html) ([tests](../tests/builtins/cases/mde-linux-vms.yaml)) | deployIfNotExistsEffect | 3.*.*-preview | ES-1 |
| `mde-windows-arc` | [[Preview]: Deploy Microsoft Defender for Endpoint agent on Windows Azure Arc machines](https://www.azadvertizer.net/azpolicyadvertizer/37c043a6-6d64-656d-6465-b362dfeb354a.html) ([tests](../tests/builtins/cases/mde-windows-arc.yaml)) | deployIfNotExistsEffect | 2.*.*-preview | ES-1 |
| `mde-linux-arc` | [[Preview]: Deploy Microsoft Defender for Endpoint agent on Linux hybrid machines](https://www.azadvertizer.net/azpolicyadvertizer/4eb909e7-6d64-656d-6465-2eeb297a1625.html) ([tests](../tests/builtins/cases/mde-linux-arc.yaml)) | deployIfNotExistsEffect | 2.*.*-preview | ES-1 |

With `deployIfNotExistsEffect` at DeployIfNotExists, `mde-windows-vms`, `mde-linux-vms`, `mde-windows-arc`, `mde-linux-arc` deploy what is missing, through the assignment's managed identity, which needs Contributor (`b24988ac-6180-42a0-ab88-20f7382dd24c`).

## guardrails-identity

**Guardrails: Identity and access**, version 1.0.0. Each subscription has more than one owner and no more than three, guest and blocked accounts hold no access, custom RBAC roles are reported, and creating, updating or deleting resources needs a multi-factor sign-in.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `denyActionEffect` | `"AuditAction"` | AuditAction, DenyAction, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |
| `auditEffect` | `"Audit"` | Audit, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `there-more-than-one-owner-assigned-subscription` | [There should be more than one owner assigned to your subscription](https://www.azadvertizer.net/azpolicyadvertizer/09024ccc-0c5f-475e-9457-b7c0d9ed487b.html) | auditIfNotExistsEffect | 3.*.* | PA-1 |
| `maximum-3-owners-designated-subscription` | [A maximum of 3 owners should be designated for your subscription](https://www.azadvertizer.net/azpolicyadvertizer/4f11b553-d42e-4e3a-89be-32ca364cad4c.html) | auditIfNotExistsEffect | 3.*.* | PA-1 |
| `guest-accounts-with-owner-permissions-azure-resources-removed` | [Guest accounts with owner permissions on Azure resources should be removed](https://www.azadvertizer.net/azpolicyadvertizer/339353f6-2387-4a45-abe4-7f529d121046.html) | auditIfNotExistsEffect | 1.*.* | PA-1, PA-4 |
| `guest-accounts-with-write-permissions-azure-resources-removed` | [Guest accounts with write permissions on Azure resources should be removed](https://www.azadvertizer.net/azpolicyadvertizer/94e1c2ac-cbbe-4cac-a2b5-389c812dee87.html) | auditIfNotExistsEffect | 1.*.* | PA-4 |
| `guest-accounts-with-read-permissions-azure-resources-removed` | [Guest accounts with read permissions on Azure resources should be removed](https://www.azadvertizer.net/azpolicyadvertizer/e9ac8f8e-ce22-4355-8f04-99b911d6be52.html) | auditIfNotExistsEffect | 1.*.* | PA-4 |
| `blocked-accounts-with-owner-permissions-azure-resources-removed` | [Blocked accounts with owner permissions on Azure resources should be removed](https://www.azadvertizer.net/azpolicyadvertizer/0cfea604-3201-4e14-88fc-fae4c427a6c5.html) | auditIfNotExistsEffect | 1.*.* | PA-1, PA-4 |
| `blocked-accounts-with-read-write-permissions-azure-resources` | [Blocked accounts with read and write permissions on Azure resources should be removed](https://www.azadvertizer.net/azpolicyadvertizer/8d7e1fde-fe26-4b5f-8108-f8e432cbc2be.html) | auditIfNotExistsEffect | 1.*.* | PA-4 |
| `audit-usage-custom-rbac-roles` | [Audit usage of custom RBAC roles](https://www.azadvertizer.net/azpolicyadvertizer/a451c1ef-c6ca-483d-87ed-f49761e3ffb5.html) | auditEffect | 1.*.* | PA-7 |
| `users-must-authenticate-with-multi-factor-authentication-create` | [Users must authenticate with multi-factor authentication to create or update resources](https://www.azadvertizer.net/azpolicyadvertizer/4e6c27d5-a6ee-49cf-b2b4-d8fe90fa2b8b.html) | effect | 1.*.* | IM-2 |
| `users-must-authenticate-with-multi-factor-authentication-delete` | [Users must authenticate with multi-factor authentication to delete resources](https://www.azadvertizer.net/azpolicyadvertizer/db4a9d17-db75-4f46-9fcb-9f9526604417.html) | denyActionEffect | 1.*.* |  |

## guardrails-key-vault

**Guardrails: Key Vault**, version 1.0.0. Key vaults and managed HSMs keep deleted keys, secrets and certificates (soft delete and purge protection), authorise with the Azure RBAC permission model, accept traffic only through their firewall or a private endpoint, and send their resource logs somewhere.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `key-vaults-soft-delete-enabled` | [Key vaults should have soft delete enabled](https://www.azadvertizer.net/azpolicyadvertizer/1e66c121-a66a-4b1f-9b83-0fd99bf0fc2d.html) | effect | 3.*.* | DP-8 |
| `key-vaults-deletion-protection-enabled` | [Key vaults should have deletion protection enabled](https://www.azadvertizer.net/azpolicyadvertizer/0b60c0b2-2dc2-4e1c-b5c9-abbed971de53.html) | effect | 2.*.* | DP-8 |
| `azure-key-vault-managed-hsm-purge-protection-enabled` | [Azure Key Vault Managed HSM should have purge protection enabled](https://www.azadvertizer.net/azpolicyadvertizer/c39ba22d-4428-4149-b981-70acb31fc383.html) | effect | 1.*.* | DP-6 |
| `azure-key-vault-use-rbac-permission-model` | [Azure Key Vault should use RBAC permission model](https://www.azadvertizer.net/azpolicyadvertizer/12d4fa5e-1f9f-4c21-97a9-b99b3c6611b5.html) | effect | 1.*.* | PA-7 |
| `azure-key-vault-firewall-enabled-or-public-network-access` | [Azure Key Vault should have firewall enabled or public network access disabled](https://www.azadvertizer.net/azpolicyadvertizer/55615ac9-af46-4a59-874e-391cc3dfb490.html) | effect | 3.*.* | DP-8, NS-2 |
| `resource-logs-key-vault-enabled` | [Resource logs in Key Vault should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/cf820ca0-f99e-4f3e-84fb-66e913812d21.html) | auditIfNotExistsEffect | 5.*.* | DP-8, LT-3 |

## guardrails-messaging

**Guardrails: Messaging**, version 1.0.0. Event Hub and Service Bus namespaces: local (SAS key) authentication off, no authorisation rules beyond RootManageSharedAccessKey, public network access off, and resource logs on. The built-ins for their minimum TLS version are still in preview, so they wait.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `azure-event-hub-namespaces-local-authentication-methods-disabled` | [Azure Event Hub namespaces should have local authentication methods disabled](https://www.azadvertizer.net/azpolicyadvertizer/5d4e3c65-4873-47be-94f3-6f8b953a3598.html) | effect | 1.*.* | IM-1 |
| `event-hub-authorization-rules-root-key-only` | [All authorization rules except RootManageSharedAccessKey should be removed from Event Hub namespace](https://www.azadvertizer.net/azpolicyadvertizer/b278e460-7cfc-4451-8294-cccc40a940d7.html) | effect | 1.*.* | PA-7 |
| `event-hub-namespaces-disable-public-network-access` | [Event Hub Namespaces should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/0602787f-9896-402a-a6e1-39ee63ee435e.html) | effect | 1.*.* | NS-2 |
| `resource-logs-event-hub-enabled` | [Resource logs in Event Hub should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/83a214f7-d01a-484b-91a9-ed54470c9a6a.html) | auditIfNotExistsEffect | 5.*.* | LT-3 |
| `azure-service-bus-namespaces-local-authentication-methods` | [Azure Service Bus namespaces should have local authentication methods disabled](https://www.azadvertizer.net/azpolicyadvertizer/cfb11c26-f069-4c14-8e36-56c394dae5af.html) | effect | 1.*.* | IM-1 |
| `service-bus-authorization-rules-root-key-only` | [All authorization rules except RootManageSharedAccessKey should be removed from Service Bus namespace](https://www.azadvertizer.net/azpolicyadvertizer/a1817ec0-a368-432a-8057-8371e17ac6ee.html) | effect | 1.*.* | PA-7 |
| `service-bus-namespaces-disable-public-network-access` | [Service Bus Namespaces should disable public network access](https://www.azadvertizer.net/azpolicyadvertizer/cbd11fd3-3002-4907-b6c8-579f0e700e13.html) | effect | 1.*.* | NS-2 |
| `resource-logs-service-bus-enabled` | [Resource logs in Service Bus should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/f8d36e2f-389b-4ee4-898d-21aeb69a0f45.html) | auditIfNotExistsEffect | 5.*.* | LT-3 |

## guardrails-network

**Guardrails: Network**, version 1.1.0. Network security group rules cannot open SSH, RDP or another listed port to the internet, every subnet has a network security group, subnets have no default outbound access, Application Gateway and Front Door run a web application firewall, Azure Firewall policies use threat intelligence, VPN gateways are not the basic SKU and their point-to-site users sign in with Microsoft Entra ID, and Network Watcher is on.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |
| `auditIfNotExistsEffect` | `"AuditIfNotExists"` | AuditIfNotExists, Disabled |
| `auditEffect` | `"Audit"` | Audit, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `deny-management-ports-from-internet` | [deny-management-ports-from-internet](../library/definitions/network/deny-management-ports-from-internet.json) (this library's) | effect |  |  |
| `deny-subnet-without-nsg` | [deny-subnet-without-nsg](../library/definitions/network/deny-subnet-without-nsg.json) (this library's) | effect |  |  |
| `subnets-private` | [Subnets should be private](https://www.azadvertizer.net/azpolicyadvertizer/7bca8353-aa3b-429b-904a-9229c4385837.html) | effect | 1.*.* |  |
| `web-application-firewall-waf-enabled-application-gateway` | [Web Application Firewall (WAF) should be enabled for Application Gateway](https://www.azadvertizer.net/azpolicyadvertizer/564feb30-bf6a-4854-b4bb-0d2d2d1e6c66.html) | effect | 2.*.* | NS-6 |
| `azure-web-application-firewall-enabled-azure-front-door-entry` | [Azure Web Application Firewall should be enabled for Azure Front Door entry-points](https://www.azadvertizer.net/azpolicyadvertizer/055aa869-bc98-4af8-bafc-23f1ab6ffe2c.html) | effect | 1.*.* | NS-6 |
| `azure-firewall-policy-enable-threat-intelligence` | [Azure Firewall Policy should enable Threat Intelligence](https://www.azadvertizer.net/azpolicyadvertizer/da79a7e2-8aa1-45ed-af81-ba050c153564.html) | effect | 1.*.* |  |
| `vpn-gateways-use-only-azure-active-directory-azure-ad` | [VPN gateways should use only Azure Active Directory (Azure AD) authentication for point-to-site users](https://www.azadvertizer.net/azpolicyadvertizer/21a6bc25-125e-4d13-b82d-2e19b7208ab7.html) | effect | 1.*.* | IM-1 |
| `azure-vpn-gateways-not-use-basic-sku` | [Azure VPN gateways should not use 'basic' SKU](https://www.azadvertizer.net/azpolicyadvertizer/e345b6c3-24bd-4c93-9bbb-7e5e49a17b78.html) | auditEffect | 1.*.* | NS-8 |
| `network-watcher-enabled` | [Network Watcher should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/b6e2945c-0b7b-40f5-9233-7a5323b5cdc6.html) | auditIfNotExistsEffect | 3.*.* | IR-4 |

## guardrails-storage

**Guardrails: Storage**, version 1.0.0. Storage accounts require secure transfer and TLS 1.2, refuse anonymous blob access and shared key authorisation, deny network access by default while letting trusted Microsoft services in, and cannot replicate objects to another tenant. Azure Files requires encryption in transit, and classic storage accounts are flagged for migration.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `effect` | `"Audit"` | Audit, Deny, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `secure-transfer-storage-accounts-enabled` | [Secure transfer to storage accounts should be enabled](https://www.azadvertizer.net/azpolicyadvertizer/404c3081-a854-4457-ae30-26a93ef643f9.html) | effect | 2.*.* | DP-3 |
| `storage-accounts-specified-minimum-tls-version` | [Storage accounts should have the specified minimum TLS version](https://www.azadvertizer.net/azpolicyadvertizer/fe83a0eb-a853-422d-aac2-1bffd182c5d0.html) | effect | 1.*.* | DP-3 |
| `storage-account-public-access-disallowed` | [Storage account public access should be disallowed](https://www.azadvertizer.net/azpolicyadvertizer/4fa4b6c0-31ca-4c0d-b10d-24b96f62a751.html) | effect | 3.*.* | NS-2 |
| `storage-accounts-prevent-shared-key-access` | [Storage accounts should prevent shared key access](https://www.azadvertizer.net/azpolicyadvertizer/8c6a50c6-9ffd-4ae7-986f-5fa6111f9a54.html) | effect | 2.*.* | IM-1 |
| `storage-accounts-restrict-network-access` | [Storage accounts should restrict network access](https://www.azadvertizer.net/azpolicyadvertizer/34c877ad-507e-4c82-993e-3452a6e0ad3c.html) | effect | 1.*.* | NS-2 |
| `storage-accounts-allow-access-from-trusted-microsoft-services` | [Storage accounts should allow access from trusted Microsoft services](https://www.azadvertizer.net/azpolicyadvertizer/c9d007d0-c057-4772-b18c-01e546713bcd.html) | effect | 1.*.* | NS-2 |
| `storage-accounts-prevent-cross-tenant-object-replication` | [Storage accounts should prevent cross tenant object replication](https://www.azadvertizer.net/azpolicyadvertizer/92a89a79-6c52-4a7e-a03f-61306fc49312.html) | effect | 1.*.* | PV-2 |
| `encryption-transit-required-azure-files-smb-nfs-protocols` | [Encryption in transit should be required for Azure Files SMB and NFS protocols](https://www.azadvertizer.net/azpolicyadvertizer/e5612cea-18dc-40b0-9390-8bf77072d5df.html) | effect | 1.*.* |  |
| `storage-accounts-migrated-new-azure-resource-manager-resources` | [Storage accounts should be migrated to new Azure Resource Manager resources](https://www.azadvertizer.net/azpolicyadvertizer/37e0d2fe-28a5-43d6-a273-67d37d1f5606.html) | effect | 1.*.* | AM-2 |

## guardrails-tagging

**Guardrails: Tagging**, version 1.1.0. Resource groups and resources carry the tag (Environment by default) with a value in it, and the value comes from the allowed list.

| Parameter | Default | Allowed |
| --- | --- | --- |
| `tagName` | `"Environment"` | any |
| `allowedValues` | `["prd", "ppd", "tst", "dev"]` | any |
| `effect` | `"Audit"` | Audit, Deny, Disabled |

| Reference id | Member | Effect from | Version | Benchmark controls |
| --- | --- | --- | --- | --- |
| `require-tag-on-resource-groups` | [require-tag-on-resource-groups](../library/definitions/tags/require-tag-on-resource-groups.json) (this library's) | effect |  |  |
| `require-tag` | [require-tag](../library/definitions/tags/require-tag.json) (this library's) | effect |  |  |
| `tag-value-allowed-on-resource-groups` | [tag-value-allowed-on-resource-groups](../library/definitions/tags/tag-value-allowed-on-resource-groups.json) (this library's) | effect |  |  |
| `tag-value-allowed` | [tag-value-allowed](../library/definitions/tags/tag-value-allowed.json) (this library's) | effect |  |  |

## This library's own definitions

Written where no built-in does the job, each with its tests in
[tests/definitions](../tests/definitions).

| Definition | Display name | Effects | Test cases | In |
| --- | --- | --- | --- | --- |
| [audit-empty-app-service-plans](../library/definitions/cost/audit-empty-app-service-plans.json) | App Service plans should host at least one app | Audit, Disabled (default Audit) | 9 | [guardrails-cost](#guardrails-cost) |
| [audit-unassociated-public-ips](../library/definitions/cost/audit-unassociated-public-ips.json) | Public IP addresses should be associated with a resource | Audit, Disabled (default Audit) | 5 | [guardrails-cost](#guardrails-cost) |
| [audit-unattached-disks](../library/definitions/cost/audit-unattached-disks.json) | Managed disks should be attached to a virtual machine | Audit, Disabled (default Audit) | 12 | [guardrails-cost](#guardrails-cost) |
| [audit-subscriptions-without-budget](../library/definitions/governance/audit-subscriptions-without-budget.json) | Subscriptions should have a budget | AuditIfNotExists, Disabled (default AuditIfNotExists) | 4 | [guardrails-cost](#guardrails-cost) |
| [deny-management-ports-from-internet](../library/definitions/network/deny-management-ports-from-internet.json) | Network security group rules should not open management ports to the internet | Audit, Deny, Disabled (default Audit) | 70 | [guardrails-network](#guardrails-network) |
| [deny-subnet-without-nsg](../library/definitions/network/deny-subnet-without-nsg.json) | Subnets should have a network security group | Audit, Deny, Disabled (default Audit) | 13 | [guardrails-network](#guardrails-network) |
| [deny-vnet-peering-outside-hub](../library/definitions/network/deny-vnet-peering-outside-hub.json) | Virtual networks should only peer with the allowed networks | Audit, Deny, Disabled (default Audit) | 7 | assign it on its own |
| [require-tag-on-resource-groups](../library/definitions/tags/require-tag-on-resource-groups.json) | Resource groups should have the required tag | Audit, Deny, Disabled (default Audit) | 9 | [guardrails-tagging](#guardrails-tagging) |
| [require-tag](../library/definitions/tags/require-tag.json) | Resources should have the required tag | Audit, Deny, Disabled (default Audit) | 11 | [guardrails-tagging](#guardrails-tagging) |
| [tag-value-allowed-on-resource-groups](../library/definitions/tags/tag-value-allowed-on-resource-groups.json) | Resource group tag values should come from an allowed list | Audit, Deny, Disabled (default Audit) | 6 | [guardrails-tagging](#guardrails-tagging) |
| [tag-value-allowed](../library/definitions/tags/tag-value-allowed.json) | Tag values should come from an allowed list | Audit, Deny, Disabled (default Audit) | 7 | [guardrails-tagging](#guardrails-tagging) |
