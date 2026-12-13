#Requires -Version 7.4
<#
.SYNOPSIS
    Checks the repository's own PowerShell: PSScriptAnalyzer with the repository's settings, then
    the Pester tests.

.DESCRIPTION
    Installs the pinned versions of PSScriptAnalyzer and Pester when they are missing, analyses
    every script under scripts/ against PSScriptAnalyzerSettings.psd1, and runs the Pester tests
    in scripts/tests. Any finding of warning or error severity, or any failing test, throws.

.PARAMETER Root
    The repository's root. Defaults to the folder above this script.

.EXAMPLE
    ./scripts/Test-PowerShell.ps1

.OUTPUTS
    None. Throws on a finding or a failing test.
#>
[CmdletBinding()]
[OutputType([void])]
param(
    [ValidateNotNullOrEmpty()]
    [string]$Root = (Join-Path $PSScriptRoot '..')
)

$ErrorActionPreference = 'Stop'

$pinned = [ordered]@{ PSScriptAnalyzer = '1.25.0'; Pester = '6.3.0' }
foreach ($name in $pinned.Keys) {
    $version = [version]$pinned[$name]
    if (-not (Get-Module -ListAvailable -Name $name | Where-Object { $_.Version -eq $version })) {
        Write-Information "Installing $name $version from the PowerShell Gallery."
        Install-PSResource -Name $name -Version $pinned[$name] -Scope CurrentUser -TrustRepository -Quiet
    }
    Import-Module -Name $name -RequiredVersion $version -Force
}

$settings = Join-Path $Root 'PSScriptAnalyzerSettings.psd1'
$findings = Get-ChildItem -Path (Join-Path $Root 'scripts') -Recurse -File -Filter '*.ps1' |
    ForEach-Object { Invoke-ScriptAnalyzer -Path $_.FullName -Settings $settings } |
    Where-Object { $_.Severity -in 'Warning', 'Error', 'ParseError' }
if ($findings) {
    $findings | Format-Table -Property ScriptName, Line, Severity, RuleName, Message -AutoSize -Wrap |
        Out-String -Width 200 | Write-Information -InformationAction Continue
    throw "PSScriptAnalyzer found $(@($findings).Count) problem(s)."
}
Write-Information 'PSScriptAnalyzer: no findings.' -InformationAction Continue

$configuration = New-PesterConfiguration
$configuration.Run.Path = Join-Path $Root 'scripts' 'tests'
$configuration.Run.Throw = $true
$configuration.Output.Verbosity = 'Detailed'
Invoke-Pester -Configuration $configuration
