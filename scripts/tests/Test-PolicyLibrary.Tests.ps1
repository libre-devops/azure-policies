#Requires -Version 7.4
# Runs the real check on the repository and on a copy with a broken exemption: nothing here
# reaches a tenant.
[Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseDeclaredVarsMoreThanAssignments', '',
    Justification = 'Pester shares what BeforeAll sets with the It blocks, which the analyser cannot see.')]
param()

BeforeAll {
    $script = Join-Path $PSScriptRoot '..' 'Test-PolicyLibrary.ps1'
    $repository = Join-Path $PSScriptRoot '..' '..'
}

Describe 'Test-PolicyLibrary' {
    It 'passes the repository as it is' {
        { & $script -Root $repository -InformationAction SilentlyContinue } | Should -Not -Throw
    }

    It 'stops on an exemption its schema refuses' {
        $root = Join-Path $TestDrive 'repository'
        foreach ($folder in 'exemptions', 'initiatives', 'library', 'schema', 'templates', 'tests') {
            Copy-Item -Path (Join-Path $repository $folder) -Destination (Join-Path $root $folder) -Recurse
        }
        Set-Content -Path (Join-Path $root 'exemptions' 'bad.yaml') -Value @(
            'assignment: guardrails-storage'
            'scope: /subscriptions/00000000-0000-0000-0000-000000000000'
            'category: Waived'
            'reason: Too short.'
            'owner: platform'
            'expires: 2027-01-01'
        )
        { & $script -Root $root -InformationAction SilentlyContinue } | Should -Throw '*problem(s) in the library*'
    }
}
