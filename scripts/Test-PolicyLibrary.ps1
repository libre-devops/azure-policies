#Requires -Version 7.4
<#
.SYNOPSIS
    Checks the library's files through LibreDevOpsHelpers: each definition and initiative as JSON,
    each manifest, test file, exemption and template as YAML against its schema, and each
    definition against its test cases.

.DESCRIPTION
    The same early validation `just lint` and `just test` run with ldo, through the PowerShell
    module, for a machine or a pipeline with PowerShell and no Python. Test-LdoJson names JSON that Azure or
    Terraform would read differently from what was meant (a repeated key, a number too big to
    keep), and Test-LdoYaml names YAML that Terraform's yamldecode reads differently (an unquoted
    date, yes or on), then checks each file against its schema in schema/, with line and column.
    Invoke-LdoAzurePolicyTest runs the cases offline, against the aliases in tests/aliases.json.

.PARAMETER Root
    The repository's root. Defaults to the folder above this script.

.EXAMPLE
    ./scripts/Test-PolicyLibrary.ps1

.OUTPUTS
    None. Throws when a file has a finding or a case fails, so a build stops.
#>
[CmdletBinding()]
[OutputType([void])]
param(
    [ValidateNotNullOrEmpty()]
    [string]$Root = (Join-Path $PSScriptRoot '..')
)

$ErrorActionPreference = 'Stop'

& (Join-Path $PSScriptRoot 'Import-LibreDevOpsHelpers.ps1')

# Each folder, the files in it, and the schema they follow (none for the JSON Azure defines).
$checks = @(
    @{ Path = 'library'; Filter = '*.json' }
    @{ Path = 'templates'; Filter = 'definition.json' }
    @{ Path = 'initiatives'; Filter = '*.yaml'; Schema = 'initiative.schema.json' }
    @{ Path = 'templates'; Filter = 'initiative.yaml'; Schema = 'initiative.schema.json' }
    @{ Path = 'tests'; Filter = '*.yaml'; Schema = 'definition-tests.schema.json' }
    @{ Path = 'templates'; Filter = 'definition-tests.yaml'; Schema = 'definition-tests.schema.json' }
    @{ Path = 'exemptions'; Filter = '*.yaml'; Schema = 'exemption.schema.json' }
    @{ Path = 'templates'; Filter = 'exemption.yaml'; Schema = 'exemption.schema.json' }
)

$count = 0
$findings = foreach ($check in $checks) {
    $files = Get-ChildItem -Path (Join-Path $Root $check.Path) -Recurse -File -Filter $check.Filter
    foreach ($file in $files) {
        $count++
        if ($check.Schema) {
            Test-LdoYaml -Path $file.FullName -SchemaPath (Join-Path $Root 'schema' $check.Schema) -Strict
        }
        else {
            Test-LdoJson -Path $file.FullName -Strict
        }
    }
}
if ($findings) {
    $findings | Format-Table -Property File, Line, Column, Severity, Rule, Message -AutoSize -Wrap |
        Out-String -Width 200 | Write-Information -InformationAction Continue
    throw "LibreDevOpsHelpers found $(@($findings).Count) problem(s) in the library."
}
Write-Information "LibreDevOpsHelpers: $count file(s), no findings." -InformationAction Continue

# Each folder of definitions and its test cases: the library's own, then the built-ins with cases.
$suites = @(
    @{ Path = 'library/definitions'; Tests = 'tests/definitions' }
    @{ Path = 'tests/builtins/definitions'; Tests = 'tests/builtins/cases' }
)
$aliases = Join-Path $Root 'tests' 'aliases.json'
$failed = foreach ($suite in $suites) {
    Invoke-LdoAzurePolicyTest -Path (Join-Path $Root $suite.Path) -TestPath (Join-Path $Root $suite.Tests) -AliasPath $aliases |
        Where-Object { -not $_.Passed }
}
if ($failed) {
    throw "$(@($failed).Count) test case(s) failed: $(@($failed | ForEach-Object { "$($_.Definition): $($_.Case)" }) -join '; ')"
}
