# Exemptions

An exemption takes a scope out of a guardrail, or out of some of its members, until a day. It is a
`.yaml` file in [exemptions](../exemptions), reviewed like any change:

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

- `reason` is what the portal shows beside the exemption: 512 characters at most.
- `category` is `Waiver` while the resource is put right, or `Mitigated` when something else does
  the job (a firewall in front of it, say).
- `references` are the members' reference ids, which [guardrails.md](guardrails.md) lists. Leave
  it out to exempt the scope from the whole guardrail, which should be rare.
- `expires` is the last day it applies, quoted (unquoted, Terraform reads a date as a timestamp),
  and at most a year ahead.

`just lint` checks each against [its schema](../schema/exemption.schema.json), that the guardrail
and members exist, and the date. CI runs every Monday too, and fails once an exemption ends within
two weeks (`just exemptions-due`), so it is renewed, with a new reason, or deleted while it still
applies. After the date Azure judges the resource again, and every plan fails until the file is
renewed or deleted. GitHub stops scheduled runs in a public repository that nothing has changed in
for 60 days.

## When to ask for one

When a resource cannot meet a guardrail yet and there is a plan for it to, or something else covers
what the guardrail asks. Not when a guardrail is wrong: change the guardrail instead, in a pull
request, so it is right for everyone.
