# Rollout: from Audit to Deny

Every guardrail is assigned at Audit. Deny is where the value is, and also where a guardrail
breaks a deployment nobody knew about, so each moves on its own, in this order:

1. **Audit.** Assign it (terraform/main.tf does, for every guardrail). Wait for a compliance scan,
   or start one in a subscription with `az policy state trigger-scan --subscription NAME`.
2. **Read the results.** In the portal (Policy, Compliance) or with
   `az policy state summarize --management-group NAME --filter "policyAssignmentName eq 'guardrails-storage'"`
   (with `--policy-assignment` the command reads the current subscription instead, where nothing is
   assigned). Each non-compliant resource is put right, or exempted with a reason and an end
   ([exemptions.md](exemptions.md)). Tell the teams it affects what is coming and when.
3. **Deny.** In a pull request of its own, set the guardrail's `effect` to `Deny` in
   terraform/main.tf. Its members that can only report go on reporting.
4. **Watch.** A denied deployment says which assignment denied it and links to
   [guardrails.md](guardrails.md). If it is a case nobody thought of, an exemption is quicker and
   safer than moving the guardrail back.

To move one member and not the rest, override it in the assignment rather than the whole
initiative (the module's `overrides`, with the member's reference id):

```hcl
policy_assignments = {
  "guardrails-storage" = {
    set_definition_key = "guardrails-storage"
    parameters         = { effect = "Audit" }
    overrides = [{
      value     = "Deny"
      selectors = [{ kind = "policyDefinitionReferenceId", in = ["secure-transfer-storage-accounts-enabled"] }]
    }]
  }
}
```

An override sets the effect of the chosen members whatever the parameters say, so it is also the
way to switch one member off (`Disabled`) while the rest deny.

## What Deny stops that Audit does not show

Deny judges every request, not only new resources, and whoever makes it:

- **Network.** A virtual network is judged with all its subnets. While one of them has no network
  security group, every change to the network itself (its address space or DNS servers, say) is
  denied.
- **Tagging.** Azure services and other policies create resources without your tags.
  `require-tag` leaves out the types that Azure Backup, Network Watcher and the Defender for Endpoint
  policies create, and `require-tag-on-resource-groups` the groups of the first two. To leave out more,
  give the member its `excludedTypes` or `excludedResourceGroups` in
  [guardrails-tagging.yaml](../initiatives/guardrails-tagging.yaml).

## Not every guardrail denies

Cost and Defender for Cloud only report, and so does every member whose effect in
[guardrails.md](guardrails.md) comes from `auditEffect` or `auditIfNotExistsEffect`, about half of
them. Read them like a report, and act on them with the teams that own the resources.

## Guardrails that deploy

Defender for Endpoint (`guardrails-endpoint`) does more than report: its members can install the
MDE agent (the `MDE.Windows` or `MDE.Linux` extension) on Azure virtual machines and on the
machines Azure Arc connects from anywhere else. It moves in its own steps, each an apply of its
own:

1. **Audit.** As deployed, it reports the machines without a working agent (AuditIfNotExists).
   Read them as for any guardrail, and exempt what should never have one.
2. **Deploy.** Set the repository variable `DEPLOY_GUARDRAILS` to `["guardrails-endpoint"]` and run
   the Deploy workflow on main (from your own machine, `-var 'deploy=["guardrails-endpoint"]'`). Its
   assignment is given a managed identity with the roles its members deploy with (Contributor), and
   Azure installs the agent on every machine created or changed from then on.
3. **Remediate.** Once a compliance scan has run under DeployIfNotExists, set `REMEDIATE_GUARDRAILS`
   (the root's `remediate`) to the same, and run the workflow again. That makes a remediation task
   per member, which installs the agent on the machines that already existed. A task runs once, when
   it is made: to run one again, take the guardrail out of `remediate` for an apply and put it back.
4. **Watch.** Each machine shows in the Defender portal, under Devices, within hours (up to 12 for
   the first in a tenant). A machine whose extension fails stays non-compliant; the extension's own
   status on the machine says why.

What has to be in place first:

- **Defender for Servers** (Plan 1 or Plan 2) on the subscriptions, which licenses the machines for
  MDE. The policies read the agent's onboarding package from Defender for Cloud
  (`Microsoft.Security/mdeOnboardings`). Defender for Servers' own endpoint protection setting
  installs the same extension on most machines without this guardrail; the guardrail adds a report
  on every machine, a choice of scope, and VMs built from generalised images, which that setting
  leaves out. A machine the setting has already provisioned has the same extension, so the
  guardrail finds it compliant.
- **Linux machines** need Python 3, and `/opt/microsoft/mdatp` on a file system not mounted
  `noexec`. A machine onboarded to MDE in another tenant must be offboarded from it first.

What Microsoft's policies leave out, which their [test cases](../tests/builtins/cases) show:
operating systems MDE does not support (Windows Server 2008, CentOS and RHEL 6), Windows desktop
images (Intune's job) including current Virtual Desktop multi-session ones (only the older `evd`
SKUs are covered), Marketplace appliances (firewalls and the like), AKS and OpenShift nodes,
machines Defender for Cloud's multicloud connector brought in, and, for now, **Windows Server 2025
Arc machines**, which the Windows Arc policy does not list. Those need the agent another way:
the Defender for Servers setting, or the onboarding package through your own configuration
management.
