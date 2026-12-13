#Requires -Version 7.4
# What is installed and imported is mocked: these check the script installs only the pinned
# version, and only when it is missing.
[Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseDeclaredVarsMoreThanAssignments', '',
    Justification = 'Pester shares what BeforeAll sets with the It blocks, which the analyser cannot see.')]
param()

BeforeAll {
    $script = Join-Path $PSScriptRoot '..' 'Import-LibreDevOpsHelpers.ps1'
}

Describe 'Import-LibreDevOpsHelpers' {
    BeforeEach {
        Mock Install-PSResource {}
        Mock Import-Module {}
    }

    It 'installs the pinned version when only another is installed, then imports it' {
        Mock Get-Module { } -ParameterFilter { -not $ListAvailable }
        Mock Get-Module { [pscustomobject]@{ Name = 'LibreDevOpsHelpers'; Version = [version]'3.0.1' } } -ParameterFilter { $ListAvailable }

        & $script -Version 3.3.0

        Should -Invoke Install-PSResource -Times 1 -Exactly -ParameterFilter {
            $Name -eq 'LibreDevOpsHelpers' -and $Version -eq '3.3.0' -and $Scope -eq 'CurrentUser'
        }
        Should -Invoke Import-Module -Times 1 -Exactly -ParameterFilter { $RequiredVersion -eq '3.3.0' }
    }

    It 'imports the pinned version without installing when it is there' {
        Mock Get-Module { } -ParameterFilter { -not $ListAvailable }
        Mock Get-Module { [pscustomobject]@{ Name = 'LibreDevOpsHelpers'; Version = [version]'3.3.0' } } -ParameterFilter { $ListAvailable }

        & $script -Version 3.3.0

        Should -Invoke Install-PSResource -Times 0 -Exactly
        Should -Invoke Import-Module -Times 1 -Exactly
    }

    It 'does nothing when the pinned version is already imported' {
        Mock Get-Module { [pscustomobject]@{ Name = 'LibreDevOpsHelpers'; Version = [version]'3.3.0' } } -ParameterFilter { -not $ListAvailable }

        & $script -Version 3.3.0

        Should -Invoke Install-PSResource -Times 0 -Exactly
        Should -Invoke Import-Module -Times 0 -Exactly
    }
}
