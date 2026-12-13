# Writing a policy

Start with a built-in. Azure has close to three thousand, kept up to date by Microsoft, and the
guardrails here are mostly built-ins gathered into initiatives. Write a definition of your own only
where none does the job, or where the built-in that does always denies (as Require a tag on
resources does) and you want to start at Audit.

## Adding a built-in to a guardrail

1. Find it in the portal (Policy, Definitions) or with
   `az policy definition list --query "[?policyType=='BuiltIn' && contains(displayName, 'TLS')].displayName"`.
2. Add its display name to the guardrail's manifest in [initiatives](../initiatives):

   ```yaml
   members:
     - builtin: Storage accounts should have the specified minimum TLS version
   ```

3. Run `just refresh-builtins` (signed in with `az login` to any tenant), which looks it up and
   writes what the build needs into `initiatives/builtins.lock.json`, then `just build`.

The build refuses a built-in that is deprecated or in preview, one whose effect is fixed at one
that changes resources, and a display name two built-ins share (give the GUID instead). It pins the
member to its major version, so a breaking change in it waits for the next refresh, and wires its
effect to the initiative's `effect`, `denyActionEffect`, `auditIfNotExistsEffect` or `auditEffect`
parameter by the effects it allows. Bump the manifest's `version`: a member added or removed is a
minor change, an effect tightened a major one.

A member's other parameters are given as values, or read from a parameter the manifest declares
for the whole initiative (see [guardrails-tagging.yaml](../initiatives/guardrails-tagging.yaml)):

```yaml
parameters:
  tagName:
    type: String
    defaultValue: Environment
    metadata: {displayName: Tag name, description: The tag every resource must carry.}
members:
  - library: require-tag
    parameters:
      tagName: "[parameters('tagName')]"
```

## Writing a definition

1. Copy [templates/definition.json](../templates/definition.json) to
   `library/definitions/<area>/<name>.json` and set `name` to the file's name. The JSON is Azure's
   own, so the portal's export and `az policy definition show` work as a starting point too.
2. Say what it flags and why in `description`: that is what the portal shows a person denied.
3. Default the effect to Audit (or AuditIfNotExists): every definition starts by reporting.
4. Use only aliases that exist. `ldo azure policy aliases Microsoft.Network/virtualNetworks` lists
   a type's, and the [Azure Policy extension for VS Code](https://learn.microsoft.com/azure/governance/policy/how-to/extension-for-vscode)
   shows them for a resource you have. A type no definition read before goes in the `aliases`
   recipe in the justfile; `just aliases` then fetches it into `tests/aliases.json`.
5. Read a resource two ways when it can be written two ways. A network security group's rules can
   be created on their own (`Microsoft.Network/networkSecurityGroups/securityRules`) or inside the
   group (`.../securityRules[*]`), and Terraform does both; see
   [deny-management-ports-from-internet.json](../library/definitions/network/deny-management-ports-from-internet.json).
6. Write its tests at `tests/definitions/<area>/<name>.yaml`, from
   [templates/definition-tests.yaml](../templates/definition-tests.yaml): every way the rule
   triggers, and the lookalikes it must leave alone. Each resource is written as Azure Resource
   Manager holds it (`az resource show --ids ...` gives one), and `expect` is the effect, or
   `compliant`, or `not_applicable` for a resource Azure would not evaluate it against (another
   type, or one its type and name conditions leave out).
7. `just lint` and `just test`. When a case fails,
   `ldo azure policy eval <definition> <resource> --aliases tests/aliases.json --explain` shows
   each condition, the value it compared and its result. To use it in a guardrail, add `- library: <name>` to a manifest and `just build`;
   to assign it on its own, add it to `terraform/main.tf`.

## Changing a definition

Bump `metadata.version`. A change that flags more than before is a major one: put it through
[rollout](rollout.md) again, as the same assignment now reports or denies things it did not.
