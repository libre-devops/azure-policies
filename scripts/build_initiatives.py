# /// script
# requires-python = ">=3.11"
# ///
"""Write library/initiatives/*.json, the initiatives, from initiatives/*.yaml, their manifests.

A manifest names its members: a built-in by its display name or GUID, or one of this library's
own definitions by name. A member's other parameters are given as values, or as
`[parameters('x')]` to read a parameter the manifest declares for the whole initiative. What the
build knows of each built-in (its version, its effect parameter, the parameters it requires, the
Microsoft cloud security benchmark controls it maps to) comes from initiatives/builtins.lock.json,
so a build needs no network and no sign-in.

With --refresh, the lock file is written again from a snapshot of Azure's built-ins: either the
file --snapshot names, or one listed now with `az policy definition list` and
`az policy set-definition list` (signed in to any tenant). A refresh refuses a built-in Microsoft
has deprecated, and one still in preview unless its member says why it is used anyway (`preview`,
a reason), and its diff is the review of what Microsoft changed.

Each member's effect is wired to one of four initiative parameters, chosen by the effects the
member allows: `effect` (Audit, Deny or Disabled) for those that can deny, `denyActionEffect` for
those that block an action such as a delete, and `auditIfNotExistsEffect` and `auditEffect` for
those that only report. A member marked `deploy: true` that can deploy a missing resource reads
`deployIfNotExistsEffect` instead (AuditIfNotExists by default), and the roles it needs are listed
in the initiative's metadata, under deployIfNotExists, for whoever assigns it to grant the
assignment's identity. A member whose effect is fixed at one that denies or changes resources is
refused.
Every member is pinned to its major version (a preview one to its major preview version), so a
breaking change in a built-in waits for a refresh.

A built-in is tested when tests/builtins/cases/<its reference id>.yaml exists: the refresh keeps
its definition in the lock file, and the build writes it to tests/builtins/definitions, as the
version the initiative pins, for `just test` to run the cases against.

With --check, nothing is written: it fails if
an initiative is out of step with its manifest or the lock file, or no manifest makes it. The same
run writes docs/guardrails.md, the catalogue of every initiative and member, and the README's
summary between its BEGIN_GUARDRAILS and END_GUARDRAILS markers.
"""

import argparse
import json
import re
import shlex
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFESTS = ROOT / "initiatives"
LOCK = MANIFESTS / "builtins.lock.json"
DEFINITIONS = ROOT / "library" / "definitions"
INITIATIVES = ROOT / "library" / "initiatives"
TESTS = ROOT / "tests" / "definitions"
BUILTIN_CASES = ROOT / "tests" / "builtins" / "cases"
BUILTIN_DEFINITIONS = ROOT / "tests" / "builtins" / "definitions"
CATALOGUE = ROOT / "docs" / "guardrails.md"
README = ROOT / "README.md"
BUILTIN_PAGE = "https://www.azadvertizer.net/azpolicyadvertizer/{}.html"
CONTROL_PREFIX = "Azure_Security_Benchmark_v3.0_"
CATALOGUE_INTRO = """# Guardrails

<!-- Written by `just build` from initiatives/*.yaml: edit those, not this page. -->

The initiatives in [library/initiatives](../library/initiatives), with the built-ins as checked on
{checked}. terraform/main.tf assigns each one at Audit, and [rollout.md](rollout.md) says how one
moves to Deny. An exemption names a member by its reference id: see [exemptions.md](exemptions.md).

Each built-in is pinned to its major version, so a breaking change in one waits for
`just refresh-builtins`. The benchmark controls are the Microsoft cloud security benchmark's, as its
initiative maps them.
"""
DEFINITIONS_INTRO = """## This library's own definitions

Written where no built-in does the job, each with its tests in
[tests/definitions](../tests/definitions).

| Definition | Display name | Effects | Test cases | In |
| --- | --- | --- | --- | --- |"""
SOURCE = "https://github.com/libre-devops/azure-policies"

BUILTIN_PREFIX = "/providers/Microsoft.Authorization/policyDefinitions/"
# The module's policy library swaps this placeholder for wherever it creates the definition.
LIBRARY_PREFIX = (
    "/providers/Microsoft.Management/managementGroups/placeholder"
    "/providers/Microsoft.Authorization/policyDefinitions/"
)
# The benchmark whose control groups each built-in carries into the initiatives.
BENCHMARK = "e3ec7e09-768c-4b64-882c-fcada3772047"

GUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
EFFECTS = {
    "append",
    "audit",
    "auditaction",
    "auditifnotexists",
    "deny",
    "denyaction",
    "deployifnotexists",
    "disabled",
    "manual",
    "modify",
}
# The initiative's effect parameters: the first whose values a member allows, every one exactly
# as written, takes that member.
EFFECT_GROUPS = (
    (
        "effect",
        ["Audit", "Deny", "Disabled"],
        "Audit",
        "Audit, Deny or Disabled, for every member that can deny. Start with Audit, read the "
        "compliance results, then move to Deny.",
    ),
    (
        "denyActionEffect",
        ["AuditAction", "DenyAction", "Disabled"],
        "AuditAction",
        "AuditAction, DenyAction or Disabled, for the members that can block an action (such as a "
        "delete) rather than a resource. Start with AuditAction.",
    ),
    (
        "auditIfNotExistsEffect",
        ["AuditIfNotExists", "Disabled"],
        "AuditIfNotExists",
        "AuditIfNotExists or Disabled, for the members that report a missing related resource.",
    ),
    (
        "auditEffect",
        ["Audit", "Disabled"],
        "Audit",
        "Audit or Disabled, for the members that can only report.",
    ),
)
# The effect parameter of the members marked deploy: true. It starts at AuditIfNotExists, so an
# initiative that can deploy reports until its assignment is given an identity and moved on.
DEPLOY_GROUP = (
    "deployIfNotExistsEffect",
    ["DeployIfNotExists", "AuditIfNotExists", "Disabled"],
    "AuditIfNotExists",
    "DeployIfNotExists, AuditIfNotExists or Disabled, for the members that can deploy what is "
    "missing. Start with AuditIfNotExists; DeployIfNotExists needs the assignment to have a "
    "managed identity holding the roles in metadata.deployIfNotExists.roleDefinitionIds.",
)
ALL_GROUPS = (DEPLOY_GROUP, *EFFECT_GROUPS)
EFFECT_NAMES = {group[0] for group in ALL_GROUPS}
# Names for the roles a deploying member asks for, where the catalogue can say one.
ROLE_NAMES = {
    "b24988ac-6180-42a0-ab88-20f7382dd24c": "Contributor",
    "9980e02c-c2be-4d73-94e8-173b1dc7cf3c": "Virtual Machine Contributor",
    "cd570a14-e51a-42ad-bac8-bafd67325302": "Azure Connected Machine Resource Administrator",
    "92aaf0da-9dab-42b6-94a3-d43ce8d16293": "Log Analytics Contributor",
    "749f88d5-cbae-40b8-bcfc-e573ddc772fa": "Monitoring Contributor",
    "18d7d88d-d35e-4fb5-a5c3-7773c20a72d9": "User Access Administrator",
}
# Left out of reference ids made from display names, which are otherwise long.
FILLER = {"a", "an", "and", "be", "for", "have", "in", "of", "on", "should", "the", "to", "your"}
MANIFEST_KEYS = {"name", "displayName", "description", "category", "version", "members"}
OPTIONAL_KEYS = {"parameters"}
PARAMETER_REFERENCE = re.compile(r"\[parameters\('([^']+)'\)\]")
MEMBER_KEYS = {"builtin", "deploy", "library", "parameters", "preview", "referenceId"}


class BuildError(Exception):
    """A manifest, the lock file or a definition that cannot be built from."""


def read_yaml(ldo: list[str], path: Path) -> dict:
    """One YAML file as JSON, read by ldo."""
    shown = subprocess.run(
        [*ldo, "yaml", "show", str(path), "--json", "--compact"],
        capture_output=True,
        text=True,
        check=False,
    )
    if shown.returncode != 0:
        raise BuildError(f"{path.relative_to(ROOT)}: {shown.stderr.strip()}")
    return json.loads(shown.stdout)


def check_manifest(path: Path, manifest: dict) -> None:
    """Fail on a manifest whose shape the build does not read."""
    where = path.relative_to(ROOT)
    unknown = sorted(set(manifest) - MANIFEST_KEYS - OPTIONAL_KEYS)
    if unknown:
        raise BuildError(f"{where}: unknown keys {', '.join(unknown)}")
    missing = sorted(MANIFEST_KEYS - set(manifest))
    if missing:
        raise BuildError(f"{where}: missing {', '.join(missing)}")
    if manifest["name"] != path.stem:
        raise BuildError(f"{where}: name {manifest['name']!r} should be the file's name")
    clashes = sorted(set(manifest.get("parameters") or {}) & EFFECT_NAMES)
    if clashes:
        raise BuildError(
            f"{where}: parameters {', '.join(clashes)} are the build's own effect parameters"
        )
    for index, member in enumerate(manifest["members"]):
        unknown = sorted(set(member) - MEMBER_KEYS)
        if unknown:
            raise BuildError(f"{where}: member {index} has unknown keys {', '.join(unknown)}")
        if ("builtin" in member) == ("library" in member):
            raise BuildError(f"{where}: member {index} needs one of builtin or library")
        check_member_flags(f"{where}: member {index}", member)


def check_member_flags(where: str, member: dict) -> None:
    """Fail on a member's deploy or preview that is not as the build reads it."""
    if "deploy" in member and not isinstance(member["deploy"], bool):
        raise BuildError(f"{where}: deploy is true or false")
    if "preview" in member:
        reason = member["preview"]
        if "builtin" not in member:
            raise BuildError(f"{where}: preview is for a built-in still in preview")
        if not isinstance(reason, str) or len(reason.split()) < 4:
            raise BuildError(f"{where}: preview is the reason a built-in in preview is used anyway")


def read_manifests(ldo: list[str]) -> list[dict]:
    """Every manifest, checked."""
    manifests = []
    for path in sorted(MANIFESTS.glob("*.yaml")):
        manifest = read_yaml(ldo, path)
        check_manifest(path, manifest)
        manifests.append(manifest)
    return manifests


def effect_parameter(parameters: dict) -> tuple[str, dict] | None:
    """The parameter that sets a definition's effect, if it has one."""
    if "effect" in parameters:
        return "effect", parameters["effect"]
    for name, parameter in parameters.items():
        allowed = parameter.get("allowedValues") or []
        if allowed and all(str(value).lower() in EFFECTS for value in allowed):
            return name, parameter
    return None


def fixed_effect(rule: dict) -> str | None:
    """A definition's effect when its rule names one rather than reading a parameter."""
    effect = str(rule.get("then", {}).get("effect", ""))
    return None if effect.startswith("[") else effect


def describe_effect(properties: dict) -> dict:
    """How a definition's effect is set: by which parameter and to what, or fixed."""
    parameters = properties.get("parameters") or {}
    found = effect_parameter(parameters)
    if found is None:
        return {"fixed": fixed_effect(properties.get("policyRule") or {})}
    name, parameter = found
    return {
        "parameter": name,
        "allowedValues": parameter.get("allowedValues") or [],
        "defaultValue": parameter.get("defaultValue"),
    }


def required_parameters(properties: dict, effect: dict) -> list[str]:
    """The parameters without a default, other than the effect."""
    required = []
    for name, parameter in (properties.get("parameters") or {}).items():
        if name != effect.get("parameter") and "defaultValue" not in parameter:
            required.append(name)
    return sorted(required)


def az_json(*command: str) -> list[dict]:
    """The output of an az command that lists, as JSON."""
    listed = subprocess.run(
        ["az", *command, "-o", "json"], capture_output=True, text=True, check=False
    )
    if listed.returncode != 0:
        raise BuildError(f"az {' '.join(command)}: {listed.stderr.strip()}")
    return json.loads(listed.stdout)


def load_snapshot(snapshot: Path | None) -> tuple[list[dict], list[dict]]:
    """Azure's built-in definitions and initiatives, from a file or listed now with az."""
    if snapshot is not None:
        data = json.loads(snapshot.read_text(encoding="utf-8"))
        return data["definitions"], data["initiatives"]
    built_in = "[?policyType=='BuiltIn']"
    return (
        az_json("policy", "definition", "list", "--query", built_in),
        az_json("policy", "set-definition", "list", "--query", built_in),
    )


def is_retired(definition: dict) -> str:
    """Why a built-in cannot be used (deprecated or in preview), or nothing."""
    metadata = definition.get("metadata") or {}
    version = str(definition.get("version") or "")
    if metadata.get("deprecated") or "deprecated" in version:
        return "deprecated"
    if metadata.get("preview") or "preview" in version:
        return "in preview"
    return ""


def resolve(given: str, definitions: list[dict], preview_reason: str = "") -> dict:
    """The one built-in a manifest names, by GUID or by display name. One in preview is refused
    unless its member gives a reason, and the reason is refused once it is not in preview."""
    if GUID.fullmatch(given):
        found = [d for d in definitions if d["name"] == given]
    else:
        found = [d for d in definitions if d.get("displayName") == given]
        current = [d for d in found if not is_retired(d)]
        found = current or found
    if not found:
        raise BuildError(f"no built-in is called {given!r}")
    if len(found) > 1:
        ids = ", ".join(d["name"] for d in found)
        raise BuildError(f"{given!r} names more than one built-in ({ids}): give its GUID")
    retired = is_retired(found[0])
    if retired == "in preview" and preview_reason:
        return found[0]
    if retired:
        raise BuildError(f"{given!r} ({found[0]['name']}) is {retired}")
    if preview_reason:
        raise BuildError(f"{given!r} ({found[0]['name']}) is no longer in preview: drop preview")
    return found[0]


def benchmark_groups(initiatives: list[dict]) -> tuple[dict, dict]:
    """The benchmark's control groups, and the groups each of its members maps to."""
    benchmark = next((s for s in initiatives if s["name"] == BENCHMARK), None)
    if benchmark is None:
        raise BuildError(f"the snapshot has no initiative {BENCHMARK} (the benchmark)")
    groups = {g["name"]: g for g in benchmark.get("policyDefinitionGroups") or []}
    members: dict[str, list[str]] = {}
    for reference in benchmark["policyDefinitions"]:
        guid = reference["policyDefinitionId"].rsplit("/", 1)[-1].lower()
        members.setdefault(guid, []).extend(reference.get("groupNames") or [])
    return groups, members


def deploy_roles(rule: dict) -> list[str]:
    """The GUIDs of the roles a definition's deployment asks for, if it deploys."""
    details = (rule.get("then") or {}).get("details")
    if not isinstance(details, dict):
        return []
    return sorted(
        {str(role).rsplit("/", 1)[-1].lower() for role in details.get("roleDefinitionIds") or []}
    )


def lock_entry(definition: dict, mapped: list[str], tested: bool) -> dict:
    """What the build needs to know of one built-in, and its whole definition when it is tested."""
    effect = describe_effect(definition)
    entry = {
        "displayName": definition["displayName"],
        "version": definition.get("version"),
        "mode": definition.get("mode"),
        "effect": effect,
        "requiredParameters": required_parameters(definition, effect),
        "otherParameters": sorted(
            name
            for name in definition.get("parameters") or {}
            if name != effect.get("parameter")
            and name not in required_parameters(definition, effect)
        ),
        "groups": sorted(set(mapped)),
    }
    if is_retired(definition) == "in preview":
        entry["preview"] = True
    roles = deploy_roles(definition.get("policyRule") or {})
    if roles:
        entry["roles"] = roles
    if tested:
        entry["definition"] = saved_definition(definition)
    return entry


def saved_definition(definition: dict) -> dict:
    """A built-in as Azure exports a definition, for the tests to read."""
    keys = ("displayName", "description", "policyType", "mode", "version", "metadata", "parameters")
    properties = {key: definition[key] for key in keys if key in definition}
    properties["policyRule"] = definition["policyRule"]
    return {
        "id": BUILTIN_PREFIX + definition["name"],
        "name": definition["name"],
        "properties": properties,
    }


def tested_references() -> set[str]:
    """The reference ids of the built-ins with test cases."""
    return {path.stem for path in BUILTIN_CASES.glob("*.yaml")}


def refresh(manifests: list[dict], snapshot: Path | None) -> dict:
    """The lock file, written again from a snapshot of the built-ins."""
    definitions, initiatives = load_snapshot(snapshot)
    groups, mapped = benchmark_groups(initiatives)
    builtins: dict[str, dict] = {}
    problems = []
    tested = tested_references()
    for manifest in manifests:
        for member in manifest["members"]:
            if "builtin" not in member:
                continue
            try:
                definition = resolve(member["builtin"], definitions, member.get("preview", ""))
            except BuildError as problem:
                problems.append(f"{manifest['name']}: {problem}")
                continue
            keep = member.get("referenceId") in tested or "definition" in builtins.get(
                definition["name"], {}
            )
            builtins[definition["name"]] = lock_entry(
                definition, mapped.get(definition["name"], []), keep
            )
    if problems:
        raise BuildError("\n".join(problems))
    used = {name for entry in builtins.values() for name in entry["groups"]}
    return {
        "checkedOn": datetime.now(UTC).date().isoformat(),
        "builtins": dict(sorted(builtins.items())),
        "groups": {
            name: {"additionalMetadataId": groups[name].get("additionalMetadataId")}
            for name in sorted(used)
        },
    }


def library_definitions() -> dict[str, dict]:
    """This library's own definitions, by name."""
    found = {}
    for path in sorted(DEFINITIONS.rglob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        found[document.get("name") or path.stem] = document["properties"]
    return found


def slug(text: str) -> str:
    """A reference id from a display name: lower case, hyphenated, without the words that say
    nothing (should, be, the ...), and cut to at most 64 characters at a hyphen."""
    words = [word for word in re.split(r"[^a-z0-9]+", text.lower()) if word and word not in FILLER]
    while len("-".join(words)) > 64:
        words.pop()
    return "-".join(words)


def lookup_builtin(given: str, lock: dict) -> tuple[str, dict]:
    """A built-in from the lock file, by GUID or display name."""
    for guid, entry in lock["builtins"].items():
        if given in (guid, entry["displayName"]):
            return guid, entry
    raise BuildError(f"{given!r} is not in {LOCK.relative_to(ROOT)}: run just refresh-builtins")


def effect_group(effect: dict, where: str, deploy: bool = False) -> str | None:
    """The initiative parameter that sets a member's effect, or None when it is fixed."""
    if deploy:
        name, values, _default, _description = DEPLOY_GROUP
        if "parameter" in effect and all(value in effect["allowedValues"] for value in values):
            return name
        allowed = ", ".join(map(str, effect.get("allowedValues") or [effect.get("fixed")]))
        raise BuildError(
            f"{where}: deploy is for a member that can deploy, and its effects are {allowed}"
        )
    if "parameter" not in effect:
        fixed = str(effect.get("fixed", "")).lower()
        if fixed in {"deployifnotexists", "modify", "append"}:
            raise BuildError(
                f"{where}: its effect is fixed at {effect['fixed']}, which changes resources"
            )
        if fixed in {"deny", "denyaction"}:
            raise BuildError(
                f"{where}: its effect is fixed at {effect['fixed']}, so it cannot only report"
            )
        return None
    for name, values, _default, _description in EFFECT_GROUPS:
        if all(value in effect["allowedValues"] for value in values):
            return name
    allowed = ", ".join(map(str, effect["allowedValues"]))
    raise BuildError(f"{where}: no effect parameter of this build takes its effects ({allowed})")


def member_parameters(member: dict, effect: dict, required: list[str], where: str) -> dict:
    """The parameter values a member is given: its effect, then the manifest's own."""
    given = member.get("parameters") or {}
    missing = [name for name in required if name not in given]
    if missing:
        raise BuildError(f"{where}: needs parameters {', '.join(missing)}")
    values = {}
    group = effect_group(effect, where, member.get("deploy", False))
    if group is not None:
        values[effect["parameter"]] = {"value": f"[parameters('{group}')]"}
    for name, value in sorted(given.items()):
        values[name] = {"value": value}
    return values


def builtin_reference(member: dict, lock: dict, where: str) -> tuple[dict, str | None, list[str]]:
    """One built-in member's reference, the effect parameter it reads, and the roles it deploys
    with."""
    guid, entry = lookup_builtin(member["builtin"], lock)
    where = f"{where}: {entry['displayName']}"
    unknown = sorted(
        set(member.get("parameters") or {})
        - set(entry["requiredParameters"])
        - set(entry["otherParameters"])
    )
    if unknown:
        raise BuildError(f"{where}: has no parameters {', '.join(unknown)}")
    if entry.get("preview") and not member.get("preview"):
        raise BuildError(f"{where}: is in preview: give preview, the reason it is used anyway")
    major = str(entry["version"]).split(".")[0]
    reference = {
        "policyDefinitionReferenceId": member.get("referenceId") or slug(entry["displayName"]),
        "policyDefinitionId": BUILTIN_PREFIX + guid,
        "definitionVersion": f"{major}.*.*-preview" if entry.get("preview") else f"{major}.*.*",
        "parameters": member_parameters(
            member, entry["effect"], entry["requiredParameters"], where
        ),
    }
    if entry["groups"]:
        reference["groupNames"] = entry["groups"]
    deploy = member.get("deploy", False)
    roles = entry.get("roles", []) if deploy else []
    return reference, effect_group(entry["effect"], where, deploy), roles


def library_reference(
    member: dict, library: dict, where: str
) -> tuple[dict, str | None, list[str]]:
    """One of this library's own definitions as a member, the effect parameter it reads, and the
    roles it deploys with."""
    name = member["library"]
    if name not in library:
        raise BuildError(f"{where}: no definition in library/definitions is called {name!r}")
    properties = library[name]
    effect = describe_effect(properties)
    where = f"{where}: {name}"
    unknown = sorted(set(member.get("parameters") or {}) - set(properties.get("parameters") or {}))
    if unknown:
        raise BuildError(f"{where}: has no parameters {', '.join(unknown)}")
    reference = {
        "policyDefinitionReferenceId": member.get("referenceId") or name,
        "policyDefinitionId": LIBRARY_PREFIX + name,
        "parameters": member_parameters(
            member, effect, required_parameters(properties, effect), where
        ),
    }
    deploy = member.get("deploy", False)
    roles = deploy_roles(properties.get("policyRule") or {}) if deploy else []
    return reference, effect_group(effect, where, deploy), roles


def referenced_parameters(references: list[dict]) -> set[str]:
    """The initiative parameters the members' values read, other than the effect parameters."""
    found = set()
    for reference in references:
        for given in reference["parameters"].values():
            found.update(PARAMETER_REFERENCE.findall(json.dumps(given["value"])))
    return found - EFFECT_NAMES


class Members:
    """An initiative's member references, and what they need of it: the effect parameters they
    read, the benchmark groups they map to, and the members that deploy and with which roles."""

    def __init__(self, manifest: dict, lock: dict, library: dict) -> None:
        where = manifest["name"]
        self.references: list[dict] = []
        self.groups: set[str] = set()
        self.parameters: set[str] = set()
        self.roles: set[str] = set()
        self.deploying: list[str] = []
        for member in manifest["members"]:
            if "builtin" in member:
                reference, parameter, roles = builtin_reference(member, lock, where)
            else:
                reference, parameter, roles = library_reference(member, library, where)
            if member.get("deploy"):
                self.deploying.append(reference["policyDefinitionReferenceId"])
                self.roles.update(roles)
            self.references.append(reference)
            self.groups.update(reference.get("groupNames", []))
            if parameter is not None:
                self.parameters.add(parameter)


def build(manifest: dict, lock: dict, library: dict) -> dict:
    """One initiative from its manifest."""
    where = manifest["name"]
    members = Members(manifest, lock, library)
    references, groups_used, parameters_used = (
        members.references,
        members.groups,
        members.parameters,
    )
    ids = [reference["policyDefinitionReferenceId"] for reference in references]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise BuildError(
            f"{where}: reference ids repeat ({', '.join(repeated)}): give a referenceId"
        )
    declared = manifest.get("parameters") or {}
    undeclared = sorted(referenced_parameters(references) - set(declared))
    if undeclared:
        raise BuildError(
            f"{where}: members read parameters the manifest does not declare: "
            + ", ".join(undeclared)
        )
    parameters = dict(declared)
    for name, values, default, description in ALL_GROUPS:
        if name in parameters_used:
            parameters[name] = {
                "type": "String",
                "metadata": {"displayName": name, "description": description},
                "allowedValues": values,
                "defaultValue": default,
            }
    properties = {
        "displayName": manifest["displayName"],
        "description": manifest["description"],
        "policyType": "Custom",
        "metadata": {
            "category": manifest["category"],
            "version": manifest["version"],
            "source": SOURCE,
            "builtInsCheckedOn": lock["checkedOn"],
        },
        "parameters": parameters,
        "policyDefinitions": references,
    }
    if members.deploying:
        properties["metadata"]["deployIfNotExists"] = {
            "referenceIds": members.deploying,
            "roleDefinitionIds": sorted(members.roles),
        }
    if groups_used:
        properties["policyDefinitionGroups"] = [
            {"name": name, **lock["groups"][name]} for name in sorted(groups_used)
        ]
    return {"name": manifest["name"], "properties": properties}


def as_text(document: dict) -> str:
    """A JSON document as it is written to a file."""
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def effect_source(reference: dict) -> str:
    """The initiative parameter a member's effect reads, or "fixed"."""
    for given in reference["parameters"].values():
        read = PARAMETER_REFERENCE.findall(json.dumps(given["value"]))
        if read and read[0] in EFFECT_NAMES:
            return read[0]
    return "fixed"


def row(*cells: object) -> str:
    """One row of a markdown table."""
    return "| " + " | ".join(str(cell) for cell in cells) + " |"


def member_row(reference: dict, lock: dict, library_paths: dict[str, Path]) -> str:
    """One member as a row of the catalogue."""
    guid = reference["policyDefinitionId"].rsplit("/", 1)[-1]
    if reference["policyDefinitionId"].startswith(BUILTIN_PREFIX):
        title = f"[{lock['builtins'][guid]['displayName']}]({BUILTIN_PAGE.format(guid)})"
        version = reference["definitionVersion"]
        cases = BUILTIN_CASES / f"{reference['policyDefinitionReferenceId']}.yaml"
        if cases.exists():
            title += f" ([tests](../{cases.relative_to(ROOT).as_posix()}))"
    else:
        path = library_paths[guid].relative_to(ROOT).as_posix()
        title = f"[{guid}](../{path}) (this library's)"
        version = ""
    controls = ", ".join(
        name.removeprefix(CONTROL_PREFIX) for name in reference.get("groupNames", [])
    )
    reference_id = f"`{reference['policyDefinitionReferenceId']}`"
    return row(reference_id, title, effect_source(reference), version, controls)


def initiative_section(initiative: dict, lock: dict, library_paths: dict[str, Path]) -> list[str]:
    """One initiative's part of the catalogue."""
    properties = initiative["properties"]
    lines = [
        f"## {initiative['name']}",
        "",
        f"**{properties['displayName']}**, version {properties['metadata']['version']}. "
        + properties["description"],
        "",
        "| Parameter | Default | Allowed |",
        "| --- | --- | --- |",
    ]
    for name, parameter in properties["parameters"].items():
        allowed = ", ".join(map(str, parameter.get("allowedValues", []))) or "any"
        lines.append(f"| `{name}` | `{json.dumps(parameter.get('defaultValue'))}` | {allowed} |")
    lines += [
        "",
        "| Reference id | Member | Effect from | Version | Benchmark controls |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [
        member_row(reference, lock, library_paths) for reference in properties["policyDefinitions"]
    ]
    deploys = properties["metadata"].get("deployIfNotExists")
    if deploys:
        roles = ", ".join(
            f"{ROLE_NAMES.get(role, role)} (`{role}`)" for role in deploys["roleDefinitionIds"]
        )
        lines += [
            "",
            f"With `deployIfNotExistsEffect` at DeployIfNotExists, "
            f"{', '.join(f'`{ref}`' for ref in deploys['referenceIds'])} deploy what is missing, "
            f"through the assignment's managed identity, which needs {roles}.",
        ]
    return [*lines, ""]


def definition_row(ldo: list[str], path: Path, used_by: dict[str, list[str]]) -> str:
    """One of this library's own definitions as a row of the catalogue."""
    properties = json.loads(path.read_text(encoding="utf-8"))["properties"]
    tests = (TESTS / path.relative_to(DEFINITIONS)).with_suffix(".yaml")
    cases = len(read_yaml(ldo, tests).get("cases") or []) if tests.exists() else 0
    effect = describe_effect(properties)
    effects = (
        effect.get("fixed")
        or f"{', '.join(effect['allowedValues'])} (default {effect['defaultValue']})"
    )
    where = path.relative_to(ROOT).as_posix()
    initiatives = (
        ", ".join(f"[{name}](#{name})" for name in used_by.get(path.stem, []))
        or "assign it on its own"
    )
    return row(f"[{path.stem}](../{where})", properties["displayName"], effects, cases, initiatives)


def catalogue(ldo: list[str], initiatives: list[dict], lock: dict) -> str:
    """docs/guardrails.md: every initiative and member, and this library's own definitions."""
    library_paths = {path.stem: path for path in DEFINITIONS.rglob("*.json")}
    used_by: dict[str, list[str]] = {}
    for initiative in initiatives:
        for reference in initiative["properties"]["policyDefinitions"]:
            if reference["policyDefinitionId"].startswith(LIBRARY_PREFIX):
                used_by.setdefault(reference["policyDefinitionId"].rsplit("/", 1)[-1], []).append(
                    initiative["name"]
                )
    lines = [CATALOGUE_INTRO.format(checked=lock["checkedOn"]), summary(initiatives, "#"), ""]
    for initiative in initiatives:
        lines += initiative_section(initiative, lock, library_paths)
    lines += [DEFINITIONS_INTRO]
    lines += [definition_row(ldo, path, used_by) for path in sorted(DEFINITIONS.rglob("*.json"))]
    return "\n".join(lines) + "\n"


def summary(initiatives: list[dict], link: str) -> str:
    """The table of initiatives, each linked to its part of the catalogue."""
    lines = ["| Initiative | What it covers | Members |", "| --- | --- | --- |"]
    for initiative in initiatives:
        properties = initiative["properties"]
        title = properties["displayName"].removeprefix("Guardrails: ")
        first_sentence = properties["description"].split(". ")[0].rstrip(".") + "."
        members = len(properties["policyDefinitions"])
        lines.append(row(f"[{title}]({link}{initiative['name']})", first_sentence, members))
    return "\n".join(lines)


def readme(initiatives: list[dict]) -> str:
    """README.md with its summary of the initiatives brought up to date."""
    text = README.read_text(encoding="utf-8")
    start, end = "<!-- BEGIN_GUARDRAILS -->", "<!-- END_GUARDRAILS -->"
    if start not in text or end not in text:
        raise BuildError(f"README.md needs the markers {start} and {end}")
    before, rest = text.split(start, 1)
    after = rest.split(end, 1)[1]
    return f"{before}{start}\n{summary(initiatives, 'docs/guardrails.md#')}\n{end}{after}"


def builtin_tests(manifests: list[dict], lock: dict) -> dict[Path, str]:
    """Each tested built-in's definition, as the lock file keeps it, by the path it is tested at."""
    files, problems = {}, []
    tested = tested_references()
    for manifest in manifests:
        for member in manifest["members"]:
            reference = member.get("referenceId")
            if "builtin" not in member or reference not in tested:
                continue
            guid, entry = lookup_builtin(member["builtin"], lock)
            if "definition" not in entry:
                problems.append(
                    f"{manifest['name']}: {reference} has tests but the lock file keeps no "
                    "definition for it: run just refresh-builtins"
                )
                continue
            files[BUILTIN_DEFINITIONS / f"{reference}.json"] = as_text(entry["definition"])
            tested.discard(reference)
    for reference in sorted(tested):
        problems.append(
            f"{BUILTIN_CASES.relative_to(ROOT)}/{reference}.yaml: no built-in member has the "
            f"reference id {reference}"
        )
    if problems:
        raise BuildError("\n".join(problems))
    return files


def written(ldo: list[str], manifests: list[dict], lock: dict) -> dict[Path, str]:
    """Every initiative file, tested built-in, the catalogue and the README, by path, as they
    should read."""
    library = library_definitions()
    problems, files, initiatives = [], {}, []
    for manifest in manifests:
        try:
            initiative = build(manifest, lock, library)
        except BuildError as problem:
            problems.append(str(problem))
            continue
        initiatives.append(initiative)
        files[INITIATIVES / f"{manifest['name']}.json"] = as_text(initiative)
    if problems:
        raise BuildError("\n".join(problems))
    files.update(builtin_tests(manifests, lock))
    files[CATALOGUE] = catalogue(ldo, initiatives, lock)
    files[README] = readme(initiatives)
    return files


def made_folders() -> list[Path]:
    """The folders every file in which the build writes, so one it no longer makes is removed."""
    return [INITIATIVES, BUILTIN_DEFINITIONS]


def out_of_step(files: dict[Path, str]) -> list[str]:
    """The initiative files that differ from what the manifests make, or that none makes."""
    stale = []
    for path, text in files.items():
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(
                f"{path.relative_to(ROOT)} is out of step with the manifests: run just build"
            )
    for folder in made_folders():
        for path in sorted(folder.glob("*.json")):
            if path not in files:
                stale.append(f"{path.relative_to(ROOT)} is made by nothing: run just build")
    return stale


def main() -> int:
    """Build, refresh or check the initiatives."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ldo", required=True, help="the command that runs ldo")
    parser.add_argument("--refresh", action="store_true", help="write the lock file again first")
    parser.add_argument("--snapshot", type=Path, help="built-ins saved earlier, for --refresh")
    parser.add_argument("--check", action="store_true", help="write nothing; fail if out of step")
    given = parser.parse_args()
    try:
        manifests = read_manifests(shlex.split(given.ldo))
        if given.refresh:
            LOCK.write_text(as_text(refresh(manifests, given.snapshot)), encoding="utf-8")
        lock = json.loads(LOCK.read_text(encoding="utf-8"))
        files = written(shlex.split(given.ldo), manifests, lock)
    except BuildError as problem:
        print(problem, file=sys.stderr)
        return 1
    if given.check:
        stale = out_of_step(files)
        for line in stale:
            print(line, file=sys.stderr)
        return 1 if stale else 0
    for folder in made_folders():
        folder.mkdir(parents=True, exist_ok=True)
        for path in sorted(folder.glob("*.json")):
            if path not in files:
                path.unlink()
    for path, text in files.items():
        path.write_text(text, encoding="utf-8")
    count = sum(1 for path in files if path.parent == INITIATIVES)
    print(f"{count} initiatives, {len(lock['builtins'])} built-ins checked on {lock['checkedOn']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
