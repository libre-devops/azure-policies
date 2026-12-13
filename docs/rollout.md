# Rollout: from Audit to Deny

Every guardrail is assigned at Audit. Deny is where the value is, and also where a guardrail
breaks a deployment nobody knew about, so each moves on its own, in this order:

1. **Audit.** Assign it (terraform/main.tf does, for every guardrail). Wait for a compliance scan,
   or start one in a subscription with `az policy state trigger-scan --subscription NAME`.
2. **Read the results.** In the portal (Policy, Compliance) or with
   `az policy state summarize --management-group NAME --policy-assignment guardrails-storage`. Each non-compliant
   resource is put right, or exempted with a reason and an end ([exemptions.md](exemptions.md)).
   Tell the teams it affects what is coming and when.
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

## Not every guardrail denies

Cost, Defender for Cloud and parts of Identity and access only report: their members are
AuditIfNotExists, which Azure checks after the fact. Read them like a report, and act on them with
the teams that own the resources.
