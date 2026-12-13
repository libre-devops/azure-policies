## What this changes

<!-- The guardrail, definition or exemption added, changed or removed, and why. -->

## How it was tested

- [ ] Each new or changed definition has cases for every way it triggers and for the lookalikes it must leave alone
- [ ] `just build` was run, and the initiatives, `docs/guardrails.md` and `README.md` are committed with the change
- [ ] `just check` passes on my machine
- [ ] A guardrail moving to Deny has been at Audit long enough to read its compliance results, and the exceptions are exemptions

## For the reviewer

- [ ] A new definition starts at Audit and its description says what it flags and why
- [ ] An exemption has a reason the next reader understands, an owner, and an end within a year
- [ ] After `just refresh-builtins`, the lock file's diff (versions moved, members gone) is explained above
