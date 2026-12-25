# Contributing to Libre DevOps repositories

Your contributions mean a lot to us, and we welcome the community at every opportunity, whether
you are reporting an issue, reviewing code, proposing a fix, suggesting a feature, or interested
in becoming a maintainer.

## Development happens on GitHub

We use GitHub to host the code, track issues and feature requests, and review pull requests.
The most effective way to propose a change is a pull request following the
[GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow).

## Workflow

1. Fork the repository and branch from `main`.
2. Make your change, keeping it consistent with the
   [Libre DevOps standards](https://libredevops.org/docs/documents).
3. For a guardrail, change its manifest in `initiatives/`; for a definition, start from
   `templates/` and write its tests beside it. [Writing a policy](docs/writing-a-policy.md) walks
   through both.
4. Run `just build`, and commit `library/initiatives/`, `docs/guardrails.md` and `README.md` with
   your change. After `just refresh-builtins`, commit `initiatives/builtins.lock.json` too, and say
   in the pull request what Microsoft changed.
5. Run `just check`, which runs everything CI does: the JSON, YAML, schema and house rule checks
   and the definitions' test cases ([ldo](https://github.com/libre-devops/ldo-cli)), the same through
   [LibreDevOpsHelpers](https://www.powershellgallery.com/packages/LibreDevOpsHelpers), the
   Terraform and its tests, and the PowerShell.

## Keep PowerShell clean

The scripts in `scripts/` follow the
[PowerShell standards](https://libredevops.org/docs/documents/powershell-standards/):
comment-based help, `$ErrorActionPreference = 'Stop'`, approved verbs, and no `Write-Host`.
`just pwsh-check` runs PSScriptAnalyzer with `PSScriptAnalyzerSettings.psd1` and the Pester tests
in `scripts/tests`; a test never reaches a tenant, so anything that would is mocked.

## Pull requests

- Keep changes focused and the history readable: a definition and its tests in one pull request,
  and a guardrail moving to Deny in one of its own.
- Fill in the pull request template, including how the change was tested.
- Ensure CI is green before review. The people in [CODEOWNERS](.github/CODEOWNERS) review every
  change.

## Reporting issues

Open an issue with what you saw and what you expected. For a definition that flags the wrong
thing, include the resource as `az resource show` gives it (with anything identifying removed), so
it can become a test case. Include versions where they matter: Terraform, the module, ldo and
LibreDevOpsHelpers.

## Licence

By contributing, you agree that your contributions are licensed under the
[MIT License](./LICENSE).
