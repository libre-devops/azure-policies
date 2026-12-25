# PowerShell

[LibreDevOpsHelpers](https://www.powershellgallery.com/packages/LibreDevOpsHelpers) runs the same
early validation and test cases as ldo, for a machine or a pipeline with PowerShell and no Python.
[Test-PolicyLibrary.ps1](../scripts/Test-PolicyLibrary.ps1) imports the version this repository
pins, checks every file and runs every case:

```powershell
./scripts/Test-PolicyLibrary.ps1      # or: just gate
```

| What | ldo | LibreDevOpsHelpers |
| ---- | --- | ------------------ |
| A definition or initiative is JSON Azure reads as meant | `ldo json check library --strict` | `Test-LdoJson -Path library/definitions/cost/audit-unattached-disks.json -Strict` |
| A manifest follows its schema | `ldo yaml check initiatives --strict --schema schema/initiative.schema.json` | `Test-LdoYaml -Path initiatives/guardrails-storage.yaml -SchemaPath schema/initiative.schema.json -Strict` |
| An exemption follows its schema | `ldo yaml check exemptions/NAME.yaml --strict --schema schema/exemption.schema.json` | `Test-LdoYaml -Path exemptions/NAME.yaml -SchemaPath schema/exemption.schema.json -Strict` |
| Each definition gives its test cases their outcomes | `ldo azure policy test library/definitions --tests tests/definitions --aliases tests/aliases.json` | `Invoke-LdoAzurePolicyTest -Path library/definitions -TestPath tests/definitions -AliasPath tests/aliases.json` |
| Why a resource gets the outcome it does | `ldo azure policy eval DEFINITION RESOURCE --aliases tests/aliases.json --explain` | `(Test-LdoAzurePolicyDefinition -Path DEFINITION -ResourcePath RESOURCE -AliasPath tests/aliases.json -Explain).Trace` |
| One value from a file | `ldo yaml get initiatives/guardrails-storage.yaml version` | `Get-LdoYamlValue -Path initiatives/guardrails-storage.yaml -Field version` |
| A file as objects | `ldo yaml show exemptions/NAME.yaml --json` | `ConvertFrom-LdoYaml -Path exemptions/NAME.yaml` |

Each finding comes back as an object with its file, line, column, rule and message, so it can be
filtered or written out like any other:

```powershell
Import-Module LibreDevOpsHelpers
Get-ChildItem exemptions -Filter *.yaml |
    ForEach-Object { Test-LdoYaml -Path $_.FullName -SchemaPath schema/exemption.schema.json -Strict } |
    Where-Object Severity -eq 'error'
```
