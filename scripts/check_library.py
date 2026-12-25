# /// script
# requires-python = ">=3.11"
# ///
"""Check the house rules for this library's own definitions, their tests and the exemptions.

Each definition in library/definitions/<area>/ is named after its file, says what it does in no
more characters than Azure takes, starts at a reporting effect (Audit, AuditIfNotExists,
AuditAction), and has its tests at the same path under tests/definitions. Each test file gives only
parameters the definition has, all those it requires, and expects only effects the definition can
give; the same goes for the cases of the built-ins in tests/builtins/cases, against the definitions
the build writes beside them. Each exemption names an initiative and members it has, ends within a
year, and follows schema/exemption.schema.json (checked here, as `ldo yaml check` refuses a folder
with no files, which exemptions/ often is). YAML files end in .yaml, and are read as JSON through
`ldo yaml show --json`, so this needs nothing beyond the standard library.
"""

import argparse
import json
import shlex
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFINITIONS = ROOT / "library" / "definitions"
INITIATIVES = ROOT / "library" / "initiatives"
TESTS = ROOT / "tests" / "definitions"
BUILTIN_CASES = ROOT / "tests" / "builtins" / "cases"
BUILTIN_DEFINITIONS = ROOT / "tests" / "builtins" / "definitions"
EXEMPTIONS = ROOT / "exemptions"

# Effects that act on a resource, which no definition may start at.
ACTING = {"deny", "denyaction", "deployifnotexists", "modify", "append"}
OUTCOMES = {"compliant", "not_applicable", "failed"}
LONGEST_EXEMPTION = timedelta(days=366)
# The most characters Azure takes. One more, and the apply stops there.
LONGEST_TEXT = {"displayName": 128, "description": 512}


def read_yaml(ldo: list[str], path: Path) -> dict:
    """One YAML file as JSON, read by ldo."""
    shown = subprocess.run(
        [*ldo, "yaml", "show", str(path), "--json", "--compact"],
        capture_output=True,
        text=True,
        check=False,
    )
    if shown.returncode != 0:
        raise SystemExit(f"{path.relative_to(ROOT)}: {shown.stderr.strip()}")
    return json.loads(shown.stdout)


def effect_values(properties: dict) -> set[str]:
    """The effects a definition can give, in lower case."""
    rule_effect = str(properties["policyRule"]["then"].get("effect", ""))
    parameter = rule_effect.removeprefix("[parameters('").removesuffix("')]")
    if parameter == rule_effect:
        return {rule_effect.lower()}
    allowed = (properties.get("parameters") or {}).get(parameter, {}).get("allowedValues") or []
    return {str(value).lower() for value in allowed}


def effect_default(properties: dict) -> str:
    """The effect a definition gives when assigned without parameters."""
    rule_effect = str(properties["policyRule"]["then"].get("effect", ""))
    parameter = rule_effect.removeprefix("[parameters('").removesuffix("')]")
    if parameter == rule_effect:
        return rule_effect
    return str((properties.get("parameters") or {}).get(parameter, {}).get("defaultValue", ""))


def check_lengths(where: Path, properties: dict) -> list[str]:
    """The texts of a definition that Azure would refuse as too long."""
    lengths = {key: len(properties.get(key) or "") for key in LONGEST_TEXT}
    return [
        f"{where}: {key} is {length} characters: Azure takes {LONGEST_TEXT[key]}"
        for key, length in lengths.items()
        if length > LONGEST_TEXT[key]
    ]


def check_definition(path: Path, document: dict) -> list[str]:
    """What is wrong with one definition."""
    where = path.relative_to(ROOT)
    problems = []
    properties = document.get("properties") or {}
    if document.get("name") != path.stem:
        problems.append(f"{where}: name should be {path.stem!r}, the file's name")
    if path.parent.parent != DEFINITIONS:
        problems.append(f"{where}: should sit one folder deep, in its area")
    for key in ("displayName", "description", "mode", "policyRule"):
        if not properties.get(key):
            problems.append(f"{where}: has no {key}")
    problems.extend(check_lengths(where, properties))
    metadata = properties.get("metadata") or {}
    if not metadata.get("category") or not metadata.get("version"):
        problems.append(f"{where}: metadata needs a category and a version")
    for name, parameter in (properties.get("parameters") or {}).items():
        described = parameter.get("metadata") or {}
        if not described.get("displayName") or not described.get("description"):
            problems.append(f"{where}: parameter {name} needs a displayName and a description")
    if properties.get("policyRule") and effect_default(properties).lower() in ACTING:
        problems.append(
            f"{where}: starts at {effect_default(properties)}: default to a reporting effect"
        )
    return problems


def required_parameters(properties: dict) -> set[str]:
    """The parameters a definition has no default for."""
    parameters = properties.get("parameters") or {}
    return {name for name, parameter in parameters.items() if "defaultValue" not in parameter}


def check_case(where: str, case: dict, properties: dict, given: dict) -> list[str]:
    """What is wrong with one test case."""
    problems = []
    known = set(properties.get("parameters") or {})
    values = {**given, **(case.get("parameters") or {})}
    unknown = sorted(set(values) - known)
    if unknown:
        problems.append(f"{where}: {case['name']}: no parameters {', '.join(unknown)}")
    missing = sorted(required_parameters(properties) - set(values))
    if missing:
        problems.append(f"{where}: {case['name']}: needs parameters {', '.join(missing)}")
    expect = str(case["expect"])
    if expect not in OUTCOMES and expect.lower() not in effect_values(properties):
        problems.append(f"{where}: {case['name']}: the definition cannot give {expect}")
    return problems


def check_tests(ldo: list[str], path: Path, properties: dict) -> list[str]:
    """What is wrong with one definition's tests."""
    where = str(path.relative_to(ROOT))
    tests = read_yaml(ldo, path)
    cases = tests.get("cases") or []
    problems = []
    names = [case["name"] for case in cases]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        problems.append(f"{where}: case names repeat: {', '.join(repeated)}")
    for case in cases:
        problems.extend(check_case(where, case, properties, tests.get("parameters") or {}))
    outcomes = {str(case["expect"]) for case in cases}
    if not outcomes - OUTCOMES or "compliant" not in outcomes:
        problems.append(f"{where}: needs a case that triggers the rule and one that is compliant")
    return problems


def check_library(ldo: list[str]) -> list[str]:
    """Every definition and its tests."""
    problems = []
    seen: dict[str, Path] = {}
    for path in sorted(DEFINITIONS.rglob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        problems.extend(check_definition(path, document))
        if path.stem in seen:
            problems.append(
                f"{path.relative_to(ROOT)}: its name is taken by "
                + str(seen[path.stem].relative_to(ROOT))
            )
        seen[path.stem] = path
        tests = (TESTS / path.relative_to(DEFINITIONS)).with_suffix(".yaml")
        if not tests.exists():
            problems.append(f"{path.relative_to(ROOT)}: has no tests at {tests.relative_to(ROOT)}")
        else:
            problems.extend(check_tests(ldo, tests, document.get("properties") or {}))
    for tests in sorted(TESTS.rglob("*.yaml")):
        if not (DEFINITIONS / tests.relative_to(TESTS)).with_suffix(".json").exists():
            problems.append(f"{tests.relative_to(ROOT)}: tests a definition that does not exist")
    return problems


def check_builtin_tests(ldo: list[str]) -> list[str]:
    """Each tested built-in's cases, against the definition the build wrote for them."""
    problems = []
    for tests in sorted(BUILTIN_CASES.glob("*.yaml")):
        definition = BUILTIN_DEFINITIONS / f"{tests.stem}.json"
        if not definition.exists():
            problems.append(
                f"{tests.relative_to(ROOT)}: has no definition at "
                f"{definition.relative_to(ROOT)}: run just build"
            )
            continue
        properties = json.loads(definition.read_text(encoding="utf-8"))["properties"]
        problems.extend(check_tests(ldo, tests, properties))
    return problems


def check_endings() -> list[str]:
    """The .yml files, which Terraform, the build and these checks pass over without a word."""
    return [
        f"{path.relative_to(ROOT)}: should end in .yaml: nothing here reads a .yml file"
        for folder in ("exemptions", "initiatives", "tests")
        for path in sorted((ROOT / folder).rglob("*.yml"))
    ]


def check_expiry(where: str, given: str, today: date, due_within: int) -> list[str]:
    """What is wrong with the last day of an exemption."""
    try:
        expires = date.fromisoformat(given)
    except ValueError:
        return [f"{where}: expires is {given}, which is no day"]
    left = expires - today
    if left < timedelta(0):
        return [f"{where}: expired on {expires}: renew it with a new reason, or delete it"]
    if left < timedelta(days=due_within):
        return [
            f"{where}: ends on {expires}, {left.days} days from now:"
            " renew it with a new reason, or delete it"
        ]
    if left > LONGEST_EXEMPTION:
        return [f"{where}: runs past a year from today: ask again nearer the time"]
    return []


def check_exemption(path: Path, exemption: dict, today: date, due_within: int) -> list[str]:
    """What is wrong with one exemption, beyond what its schema checks."""
    where = path.relative_to(ROOT)
    initiative = INITIATIVES / f"{exemption.get('assignment')}.json"
    if not initiative.exists():
        return [f"{where}: no initiative is called {exemption.get('assignment')!r}"]
    members = json.loads(initiative.read_text(encoding="utf-8"))["properties"]["policyDefinitions"]
    known = {member["policyDefinitionReferenceId"] for member in members}
    problems = [
        f"{where}: {exemption['assignment']} has no member {reference!r}"
        " (docs/guardrails.md lists them)"
        for reference in exemption.get("references") or []
        if reference not in known
    ]
    return [*problems, *check_expiry(str(where), str(exemption["expires"]), today, due_within)]


def check_exemption_schema(ldo: list[str], paths: list[Path]) -> list[str]:
    """The exemptions against their schema, through ldo, which refuses a folder with none."""
    if not paths:
        return []
    checked = subprocess.run(
        [
            *ldo,
            "yaml",
            "check",
            *map(str, paths),
            "--strict",
            "--schema",
            str(ROOT / "schema" / "exemption.schema.json"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if checked.returncode == 0:
        return []
    return [checked.stdout.strip() or checked.stderr.strip()]


def check_exemptions(ldo: list[str], today: date, due_within: int) -> list[str]:
    """Every exemption: its schema, and then the rest."""
    exemptions = sorted(EXEMPTIONS.glob("*.yaml"))
    problems = check_exemption_schema(ldo, exemptions)
    if problems:
        return problems
    for path in exemptions:
        problems.extend(check_exemption(path, read_yaml(ldo, path), today, due_within))
    return problems


def main() -> int:
    """Check the library and the exemptions."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ldo", required=True, help="the command that runs ldo")
    parser.add_argument(
        "--as-of", type=date.fromisoformat, default=date.today(), help="judge expiry on this day"
    )
    parser.add_argument(
        "--exemptions-due",
        type=int,
        metavar="DAYS",
        help="check only the exemptions, and report one that ends within this many days",
    )
    given = parser.parse_args()
    ldo = shlex.split(given.ldo)
    if given.exemptions_due is None:
        problems = [*check_endings(), *check_library(ldo), *check_builtin_tests(ldo)]
    else:
        problems = []
    problems.extend(check_exemptions(ldo, given.as_of, given.exemptions_due or 0))
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
