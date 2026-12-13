# Exemptions

An exemption takes a scope out of a guardrail, or out of some of its members, until a day. It is a
file in [exemptions](../exemptions), reviewed like any change:

```yaml
assignment: guardrails-storage
scope: /subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-legacy-sftp
category: Waiver
reason: The SFTP partner integration signs in with a shared key until it moves to Entra ID.
owner: integration-team@example.com
expires: "2027-03-31"
ticket: CHG-1234
references:
  - storage-accounts-prevent-shared-key-access
```

- `category` is `Waiver` while the resource is put right, or `Mitigated` when something else does
  the job (a firewall in front of it, say).
- `references` are the members' reference ids, which [guardrails.md](guardrails.md) lists. Leave
  it out to exempt the scope from the whole guardrail, which should be rare.
- `expires` is the last day it applies, quoted (unquoted, Terraform reads a date as a timestamp),
  and at most a year ahead.

`just lint` checks each against [its schema](../schema/exemption.schema.json), that the guardrail
and members exist, and the date. The first plan after the date fails until the file is renewed,
with a new reason, or deleted: an exemption never lapses unnoticed, and never lasts for ever.

## When to ask for one

When a resource cannot meet a guardrail yet and there is a plan for it to, or something else covers
what the guardrail asks. Not when a guardrail is wrong: change the guardrail instead, in a pull
request, so it is right for everyone.
