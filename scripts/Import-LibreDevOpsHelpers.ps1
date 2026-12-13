#Requires -Version 7.4
<#
.SYNOPSIS
    Imports LibreDevOpsHelpers at the version this repository pins, installing it first if need be.

.DESCRIPTION
    The repository's PowerShell scripts call this first, so each runs the same version of the
    module on every machine and in CI. Another version already installed is left alone and not
    used: moving every script on to a new version is a change to the default here, in one pull
    request, which CI then proves.

.PARAMETER Version
    The version of LibreDevOpsHelpers to import. Defaults to the version this repository pins.

.EXAMPLE
    ./scripts/Import-LibreDevOpsHelpers.ps1

.OUTPUTS
    None. The module's commands are imported into the session.
#>
[CmdletBinding()]
[OutputType([void])]
param(
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string]$Version = '3.4.1'
)

$ErrorActionPreference = 'Stop'

if (Get-Module -Name LibreDevOpsHelpers | Where-Object { $_.Version -eq [version]$Version }) {
    return
}
$installed = Get-Module -ListAvailable -Name LibreDevOpsHelpers |
    Where-Object { $_.Version -eq [version]$Version }
if (-not $installed) {
    Write-Information "Installing LibreDevOpsHelpers $Version from the PowerShell Gallery."
    Install-PSResource -Name LibreDevOpsHelpers -Version $Version -Scope CurrentUser -TrustRepository -Quiet
}
Import-Module -Name LibreDevOpsHelpers -RequiredVersion $Version -Global
