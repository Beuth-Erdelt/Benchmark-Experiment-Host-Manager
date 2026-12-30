"""
Translate a catalog-backed ``experiment.yml`` into a bexhoma CLI invocation.

This module implements Phase 1 of the catalog contract proposed in
``dev/Design-Catalog-Contract.md`` (see also GitHub issue #764): it resolves
an ``experiment.yml`` against ``catalog.yaml`` (workload parameters, system
knobs, profiles, ``derive:`` formulas) and emits the argument vector an
existing bexhoma entry script already understands. No entry script or
execution code path is changed by this module — it only produces the CLI
arguments a human would otherwise have had to type by hand, so the result
can be run as ``python <entry script> <argv...>`` exactly like any other invocation.

This module itself carries no workload- or DBMS-specific knowledge: catalog
loading, ``derive:``/knob resolution, and validation are all generic.
:func:`build_argv` dispatches by ``experiment['workload']['name']`` to the
argv builder of the benchmark registered under that name
(:mod:`bexhoma.benchmarks.registry`). Extending to another workload means
giving its benchmark an argv builder, not changing the resolution logic here.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import hashlib
import json
import operator
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import yaml

from bexhoma.object_storage import NEEDS_CEPH_GATEWAY, NEEDS_OBJECT_STORAGE

__all__ = [
    "CATALOG_CONTRACT_VERSION",
    "DERIVE_INPUTS",
    "SpecError",
    "ResolvedKnob",
    "ResolvedSystem",
    "load_catalog",
    "load_experiment",
    "load_environment",
    "load_cluster_config",
    "metrics_source_sha256",
    "check_environment_current",
    "evaluate_derive_expression",
    "parse_memory_quantity",
    "normalize_memory_knob",
    "parse_cpu_quantity",
    "resolve_system_definition",
    "resolve_profile",
    "resolve_system",
    "DEFAULT_ARG_STYLE",
    "ARG_STYLE_MYSQL_FLAG",
    "ARG_STYLE_ENV_VAR",
    "ARG_STYLES_VIA_SET",
    "effective_post_load",
    "ddl_declarations",
    "ddl_selection",
    "validate_ddl",
    "validate_experiment",
    "validate_environment",
    "usable_storage_classes",
    "storage_class_cells",
    "removes_existing_storage",
    "removes_storage_per_repetition",
    "build_argv",
    "entry_script_for_workload",
    "build_command",
    "translate",
]

#: Bump whenever experiment_schema/catalog_concepts/workloads/systems shape
#: changes -- must equal contracts/contract_catalog.yml's catalog_contract_version
#: (see tests/test_naming_conformance.py).
CATALOG_CONTRACT_VERSION = "1.17.0"

#: Names a ``derive:`` expression is allowed to reference.
DERIVE_INPUTS = ("memory_limit", "cpu_limit", "max_cpu_limit", "storage_class", "scaling_factor", "clients")

#: Kubernetes-style memory quantity unit suffixes, longest first so "Ki" is
#: tried before the decimal "K" would otherwise wrongly match its prefix.
_MEMORY_UNITS: tuple[tuple[str, int], ...] = (
    ("Ki", 1024), ("Mi", 1024 ** 2), ("Gi", 1024 ** 3), ("Ti", 1024 ** 4),
    ("K", 1000), ("M", 1000 ** 2), ("G", 1000 ** 3), ("T", 1000 ** 4),
)

#: Kubernetes-style CPU quantity suffix for millicores (e.g. "500m" == 0.5 cores).
_CPU_MILLICORE_SUFFIX = "m"
_MILLICORES_PER_CORE = 1000

#: environment.yml roles a placement: entry can pin to a Kubernetes node.
_PLACEMENT_ROLES = ("sut", "loading", "benchmarking")

_DERIVE_BINARY_OPS: dict[type, Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_DERIVE_UNARY_OPS: dict[type, Callable[[float], float]] = {
    ast.USub: operator.neg,
}

#: Header fields every experiment.yml must carry, independent of workload/system.
_REQUIRED_HEADER_FIELDS = ("title", "hypothesis", "discriminates")

#: Fallback ``arg_style`` for a knob/system that doesn't declare one.
DEFAULT_ARG_STYLE = "pg-guc"
#: MySQL/MariaDB server option, written by ``--set`` as ``--key=value``.
ARG_STYLE_MYSQL_FLAG = "mysql-flag"
#: Container environment variable, written by ``--set ...container[dbms].env.NAME``.
ARG_STYLE_ENV_VAR = "env-var"
#: Arg styles that become a plain ``--set ...container[dbms].KNOB=VALUE``; the
#: manifest patcher picks ``-c`` pairs or ``--key=value`` from the template.
ARG_STYLES_VIA_SET = (DEFAULT_ARG_STYLE, ARG_STYLE_MYSQL_FLAG)
_KNOB_TYPE_MEMORY = "memory"
_KNOB_TYPE_INT = "int"
_KNOB_TYPE_FLOAT = "float"


class SpecError(Exception):
    """Raised when catalog.yaml or experiment.yml is malformed, or the
    experiment is invalid against the catalog (unsupported workload/system
    pairing, illegal parameter value, unmet profile precondition, ...)."""


@dataclass
class ResolvedKnob:
    """A single system knob after profile/derive/override resolution.

    :ivar name: Knob name, as declared in the catalog.
    :ivar value: Final resolved value.
    :ivar arg_style: How this knob is applied — e.g. ``"pg-guc"`` or ``"env-var"``.
    :ivar env_var: Environment variable name, only set when ``arg_style == "env-var"``.
    :ivar type: The knob's catalog ``type:`` (``int``, ``memory``, ``enum``, ``bool``, ...).
    """
    name: str
    value: Any
    arg_style: str
    env_var: Optional[str] = None
    type: Optional[str] = None


def render_knob_value(knob: ResolvedKnob) -> str:
    """Return the text a knob value is written as into the SUT's manifest.

    YAML reads ``on``/``off`` and ``true``/``false`` as booleans, in the catalog
    and in an experiment.yml alike. ``str()`` would write ``False``, which a
    DBMS may accept but a template's own shell test (``= "true"``) does not.
    A boolean of a ``type: enum`` knob is written ``on``/``off``, the spelling
    such enums use; any other boolean ``true``/``false``.

    :param knob: Resolved knob.
    :return: The value as written by ``--set``.
    :rtype: str
    """
    if isinstance(knob.value, bool):
        if knob.type == "enum":
            return "on" if knob.value else "off"
        return "true" if knob.value else "false"
    return str(knob.value)


@dataclass
class ResolvedSystem:
    """A fully resolved ``systems:`` entry from an experiment.yml.

    :ivar name: System name, as declared in the catalog.
    :ivar deployment: Kubernetes Deployment name, used to build ``--set`` selectors.
    :ivar knobs: Final knob values, keyed by knob name.
    :ivar physical_design: The system's physical-design support, from the catalog.
    :ivar storage_class: Storage class the experiment resolved to, when the profile
        declares a ``requires.storage_class`` precondition (``None`` for ephemeral,
        even though the precondition was satisfied).
    """
    name: str
    deployment: str
    knobs: dict[str, ResolvedKnob] = field(default_factory=dict)
    physical_design: dict[str, Any] = field(default_factory=dict)
    storage_class: Optional[str] = None


def load_catalog(path: str) -> dict[str, Any]:
    """Load ``catalog.yaml``.

    :param path: Path to the catalog file.
    :return: Parsed catalog, with ``workloads``/``systems`` top-level keys.
    :rtype: dict[str, Any]
    """
    with open(path, "r", encoding="utf-8") as catalog_file:
        return yaml.safe_load(catalog_file)


def load_experiment(path: str) -> dict[str, Any]:
    """Load an ``experiment.yml``.

    :param path: Path to the experiment spec file.
    :return: Parsed experiment spec.
    :rtype: dict[str, Any]
    """
    with open(path, "r", encoding="utf-8") as experiment_file:
        return yaml.safe_load(experiment_file)


def load_environment(path: str) -> dict[str, Any]:
    """Load an ``environment.yml``.

    :param path: Path to the environment descriptor file, as produced by
        :func:`bexhoma.environment.write_environment_yml`.
    :return: Parsed environment descriptor, with ``nodes``/``excluded_nodes``/
        ``storage_classes``/``resource_limits`` top-level keys.
    :rtype: dict[str, Any]
    """
    with open(path, "r", encoding="utf-8") as environment_file:
        return yaml.safe_load(environment_file)


def load_cluster_config(path: str) -> dict[str, Any]:
    """Load a ``cluster.config`` (a Python literal), as ``bexhoma.clusters.Kubernetes`` reads it.

    :param path: Path to the cluster configuration file.
    :return: The parsed configuration.
    :rtype: dict[str, Any]
    """
    with open(path, "r", encoding="utf-8") as config_file:
        return ast.literal_eval(config_file.read())


def metrics_source_sha256(definitions: dict[str, Any]) -> str:
    """Fingerprint ``cluster.config``'s hardware metric definitions (``monitor.metrics``).

    ``environment.yml`` records it as ``monitoring.source_sha256``, so a file
    generated from other definitions than the current ``cluster.config`` can be
    detected (:func:`check_environment_current`).

    :param definitions: ``monitor.metrics`` from ``cluster.config``.
    :return: SHA-256 hex digest of the definitions in a canonical form.
    :rtype: str
    """
    canonical = json.dumps(definitions, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def check_environment_current(environment: dict[str, Any], cluster_config: dict[str, Any]) -> None:
    """Reject an ``environment.yml`` whose monitoring section predates ``cluster.config``.

    ``environment.yml`` is not refreshed on its own, so this is the guard
    against metric definitions that changed since it was generated: its
    ``monitoring`` entries (``available``, ``required``, ...) would describe
    metrics that are no longer the ones collected.

    :param environment: Parsed environment descriptor.
    :param cluster_config: Parsed ``cluster.config`` (see :func:`load_cluster_config`).
    :raises SpecError: When ``monitoring.source_sha256`` is missing or differs.
    """
    definitions = (cluster_config.get("credentials", {}).get("k8s", {})
                   .get("monitor", {}).get("metrics", {}))
    recorded = (environment.get("monitoring") or {}).get("source_sha256")
    if recorded != metrics_source_sha256(definitions):
        reason = ("has no monitoring.source_sha256" if recorded is None
                  else "was generated from other metric definitions than cluster.config has now")
        raise SpecError(
            f"environment.yml is stale: it {reason}; regenerate it with "
            "'bexhoma environment create --refresh monitoring'")


def _eval_derive_node(node: ast.AST, inputs: dict[str, float]) -> float:
    """Recursively evaluate one node of a whitelisted derive-expression AST.

    :param node: AST node, restricted to arithmetic BinOp/UnaryOp/Constant/Name.
    :param inputs: Values available for ``ast.Name`` lookups.
    :return: Evaluated numeric result.
    :rtype: float
    :raises SpecError: On any disallowed construct or unknown name.
    """
    if isinstance(node, ast.BinOp) and type(node.op) in _DERIVE_BINARY_OPS:
        left = _eval_derive_node(node.left, inputs)
        right = _eval_derive_node(node.right, inputs)
        return _DERIVE_BINARY_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _DERIVE_UNARY_OPS:
        return _DERIVE_UNARY_OPS[type(node.op)](_eval_derive_node(node.operand, inputs))
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in inputs:
            raise SpecError(f"derive expression references unknown input '{node.id}'")
        return inputs[node.id]
    raise SpecError(f"derive expression contains a disallowed construct: {ast.dump(node)}")


def evaluate_derive_expression(expression: str, inputs: dict[str, Any]) -> float:
    """Evaluate a ``derive:`` formula.

    Deliberately minimal: arithmetic over exactly :data:`DERIVE_INPUTS`, no
    functions, no conditionals — see ``dev/Design-Catalog-Contract.md``.

    :param expression: Formula text, e.g. ``"0.75 * memory_limit"``.
    :param inputs: Numeric values for the declared derive inputs.
    :return: Evaluated result.
    :rtype: float
    :raises SpecError: When the expression uses anything outside the whitelist.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise SpecError(f"invalid derive expression {expression!r}: {error}") from error
    return _eval_derive_node(tree.body, inputs)


def parse_memory_quantity(value: str) -> int:
    """Parse a Kubernetes-style memory quantity into bytes.

    :param value: A quantity such as ``"64Gi"``, ``"512Mi"``, or a plain byte count.
    :return: Number of bytes.
    :rtype: int
    :raises SpecError: When the value cannot be parsed.
    """
    text = str(value).strip()
    for suffix, multiplier in _MEMORY_UNITS:
        if text.endswith(suffix):
            number = text[: -len(suffix)]
            try:
                return int(float(number) * multiplier)
            except ValueError as error:
                raise SpecError(f"invalid memory quantity {value!r}") from error
    try:
        return int(text)
    except ValueError as error:
        raise SpecError(f"invalid memory quantity {value!r}") from error


def normalize_memory_knob(
    knob_name: str,
    value: Any,
    memory_units: list[str],
    memory_formatter: Callable[[int], Any],
) -> Any:
    """Bring a ``type: memory`` knob value into the system's own unit syntax.

    Implements ``catalog_concepts.memory_knob_format``: an integer with one of
    the system's ``memory_units`` and a bare integer pass through unchanged; a
    Kubernetes quantity (``40Gi``) is converted to bytes and rewritten by
    ``memory_formatter``. Anything else is rejected here, so it fails
    validation instead of stopping the DBMS from starting.

    :param knob_name: Knob name, for the error message.
    :param value: The value from a profile's ``knobs:`` or ``systems[].override``.
    :param memory_units: The system's own unit suffixes, e.g. ``["MB", "GB"]``.
    :param memory_formatter: Formats a byte count in the system's own units.
    :return: The value to apply.
    :raises SpecError: When the value matches none of the accepted forms.
    """
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    text = str(value).strip()
    if text.isdigit():
        return text
    for unit in memory_units:
        if text.endswith(unit) and text[: -len(unit)].isdigit():
            return text
    for suffix, _ in _MEMORY_UNITS:
        if text.endswith(suffix):
            try:
                return memory_formatter(parse_memory_quantity(text))
            except SpecError:
                break
    accepted = ", ".join(memory_units) if memory_units else "none declared"
    raise SpecError(
        f"memory knob '{knob_name}'={value!r} is not a valid value: use an "
        f"integer with one of the system's units ({accepted}), e.g. 40GB, or "
        f"a Kubernetes quantity such as 40Gi (see "
        f"catalog_concepts.memory_knob_format)"
    )


def check_numeric_knob(knob_name: str, value: Any, knob_type: str) -> None:
    """Reject a ``type: int`` or ``type: float`` knob value that is no number.

    A value from a profile's ``knobs:`` or ``systems[].override`` is applied
    as written: only a profile's ``derive:`` formulas are evaluated. A formula
    such as ``"cpu_limit - 1"`` written as a value would reach the DBMS
    as-is and stop it from starting, so it fails validation here. A string
    that reads as the number (``"16"``) is accepted.

    :param knob_name: Knob name, for the error message.
    :param value: The value from a profile's ``knobs:`` or ``systems[].override``.
    :param knob_type: The knob's catalog ``type:``, ``int`` or ``float``.
    :raises SpecError: When the value is not a number of that type.
    """
    if isinstance(value, bool):
        valid = False
    elif knob_type == _KNOB_TYPE_INT:
        valid = isinstance(value, int) or (
            isinstance(value, str) and value.strip().lstrip("+-").isdigit())
    else:
        try:
            float(value)
            valid = isinstance(value, (int, float, str))
        except (TypeError, ValueError):
            valid = False
    if not valid:
        raise SpecError(
            f"{knob_type} knob '{knob_name}'={value!r} is not a number: knob values "
            f"are applied as written, formulas are evaluated only in a profile's "
            f"derive: -- give a number, or a profile whose derive sets this knob"
        )


def parse_cpu_quantity(value: Any) -> float:
    """Parse a Kubernetes-style CPU quantity into whole cores.

    :param value: A quantity such as ``8``, ``"8"``, or millicore ``"500m"``.
    :return: Number of cores.
    :rtype: float
    :raises SpecError: When the value cannot be parsed.
    """
    text = str(value).strip()
    if text.endswith(_CPU_MILLICORE_SUFFIX):
        try:
            return float(text[: -len(_CPU_MILLICORE_SUFFIX)]) / _MILLICORES_PER_CORE
        except ValueError as error:
            raise SpecError(f"invalid cpu quantity {value!r}") from error
    try:
        return float(text)
    except ValueError as error:
        raise SpecError(f"invalid cpu quantity {value!r}") from error


def resolve_system_definition(catalog: dict[str, Any], system_name: str) -> dict[str, Any]:
    """Resolve a system's catalog entry, merging any ``extends:`` base.

    :param catalog: Parsed catalog.
    :param system_name: System name to resolve.
    :return: Merged system definition (``knobs``, ``profiles``, ``physical_design``, ...).
    :rtype: dict[str, Any]
    :raises SpecError: When the system or its ``extends:`` base does not exist.
    """
    systems = catalog.get("systems", {})
    if system_name not in systems:
        raise SpecError(f"unknown system '{system_name}'")
    entry = systems[system_name]
    base_name = entry.get("extends")
    if base_name is None:
        return dict(entry)
    base = resolve_system_definition(catalog, base_name)
    merged = dict(base)
    merged["knobs"] = {**base.get("knobs", {}), **entry.get("knobs", {})}
    merged["profiles"] = {**base.get("profiles", {}), **entry.get("profiles", {})}
    for key, value in entry.items():
        if key not in ("knobs", "profiles", "extends"):
            merged[key] = value
    return merged


def _resolve_profile(catalog: dict[str, Any], definition: dict[str, Any], profile_name: str) -> dict[str, Any]:
    """Resolve a profile, following a ``ref:`` pointer to another system's profile if present.

    A profile with a ``ref:`` may declare its own ``knobs:``/``derive:``/``requires:``
    next to it; those are merged over the referenced profile's, so a system
    keeps parity with the referenced profile and adds the knobs only it has.

    :param catalog: Parsed catalog.
    :param definition: Merged system definition the profile was requested on.
    :param profile_name: Profile name.
    :return: Profile dict with ``knobs``/``derive``/``requires`` keys.
    :rtype: dict[str, Any]
    :raises SpecError: When the profile, or a ``ref:`` it points to, does not exist.
    """
    profiles = definition.get("profiles", {})
    if profile_name not in profiles:
        raise SpecError(f"unknown profile '{profile_name}' for system '{definition.get('deployment', '?')}'")
    profile = profiles[profile_name]
    ref = profile.get("ref")
    if ref is None:
        return profile
    ref_system, separator, ref_profile = ref.partition(".profiles.")
    if not separator:
        raise SpecError(f"malformed profile ref {ref!r}, expected 'System.profiles.name'")
    ref_definition = resolve_system_definition(catalog, ref_system)
    merged = dict(_resolve_profile(catalog, ref_definition, ref_profile))
    for key in ("knobs", "derive", "requires"):
        if key in profile:
            merged[key] = {**merged.get(key, {}), **profile[key]}
    return merged


def resolve_profile(catalog: dict[str, Any], system_name: str, profile_name: str) -> dict[str, Any]:
    """Resolve a system's named profile, ``extends:`` and ``ref:`` followed.

    :param catalog: Parsed catalog.
    :param system_name: System the profile is requested on.
    :param profile_name: Profile name.
    :return: Profile dict with ``knobs``/``derive``/``requires`` keys.
    :rtype: dict[str, Any]
    :raises SpecError: When the system or the profile does not exist.
    """
    return _resolve_profile(catalog, resolve_system_definition(catalog, system_name), profile_name)


def resolve_system(
    catalog: dict[str, Any],
    system_spec: dict[str, Any],
    resources: dict[str, Any],
    memory_formatter: Callable[[int], Any] = str,
) -> ResolvedSystem:
    """Resolve one ``systems:`` entry of an experiment.yml against the catalog.

    Applies, in order: the named profile's literal ``knobs:``, its
    ``derive:`` formulas evaluated against ``resources``, and finally the
    spec's own ``override:``. Knobs the profile/override never mention keep
    whatever default is already baked into the system's shipped k8s
    template — this function only resolves values an experiment.yml
    actually chose to set.

    :param catalog: Parsed catalog.
    :param system_spec: One entry of experiment.yml's ``systems:`` list
        (``name``, optional ``profile``, optional ``override``).
    :param resources: Experiment resource limits — ``memory_limit``,
        ``cpu_limit``, ``max_cpu_limit`` (the largest cpu limit of the sweep,
        ``cpu_limit`` when absent), ``storage_class``, ``scaling_factor``, and
        ``clients`` (the largest ``workload.rounds`` entry, 1 when absent).
    :param memory_formatter: Formats a byte count for a ``type: memory``
        knob — derived, or given as a Kubernetes quantity such as ``40Gi`` —
        into the value the target system actually expects (e.g. a
        PostgreSQL-style ``"20480MB"`` GUC string). Callers
        translating for a specific system pass its own formatter; defaults
        to a plain byte-count string when none is given.
    :return: The resolved system.
    :rtype: ResolvedSystem
    :raises SpecError: When a profile's ``requires:`` precondition is unmet,
        or the system/profile/a knob name is unknown.
    """
    system_name = system_spec["name"]
    definition = resolve_system_definition(catalog, system_name)
    known_knobs = definition.get("knobs", {})
    resolved = ResolvedSystem(
        name=system_name,
        deployment=definition["deployment"],
        physical_design=definition.get("physical_design", {}),
    )

    profile_name = system_spec.get("profile")
    values: dict[str, Any] = {}
    if profile_name is not None:
        profile = _resolve_profile(catalog, definition, profile_name)
        if "requires" in profile and "storage_class" in profile["requires"]:
            required_storage_class = profile["requires"]["storage_class"]
            allowed_storage_classes = (
                required_storage_class if isinstance(required_storage_class, list) else [required_storage_class]
            )
            resource_storage_class = resources.get("storage_class")
            if resource_storage_class not in allowed_storage_classes:
                raise SpecError(
                    f"system '{system_name}' profile '{profile_name}' requires "
                    f"storage_class in {allowed_storage_classes}, got "
                    f"'{resource_storage_class}'"
                )
            resolved.storage_class = resource_storage_class
        values.update(profile.get("knobs", {}))
        derive_inputs = {
            "memory_limit": parse_memory_quantity(resources["memory_limit"]),
            "cpu_limit": float(resources.get("cpu_limit", 0)),
            # The sweep's largest cpu limit; a single cell is its own largest.
            "max_cpu_limit": float(resources.get("max_cpu_limit") or resources.get("cpu_limit", 0)),
            "storage_class": resources.get("storage_class"),
            "scaling_factor": float(resources.get("scaling_factor", 0)),
            "clients": float(resources.get("clients") or 1),
        }
        for knob_name, expression in profile.get("derive", {}).items():
            raw_value = evaluate_derive_expression(expression, derive_inputs)
            knob_type = known_knobs.get(knob_name, {}).get("type")
            if knob_type == _KNOB_TYPE_MEMORY:
                values[knob_name] = memory_formatter(int(raw_value))
            elif knob_type == _KNOB_TYPE_INT:
                values[knob_name] = int(raw_value)
            else:
                values[knob_name] = raw_value

    values.update(system_spec.get("override", {}))

    for knob_name, value in values.items():
        if knob_name not in known_knobs:
            raise SpecError(f"system '{system_name}' has no knob '{knob_name}'")
        knob_meta = known_knobs[knob_name]
        if knob_meta.get("type") == _KNOB_TYPE_MEMORY:
            value = normalize_memory_knob(
                knob_name, value, definition.get("memory_units", []), memory_formatter
            )
        elif knob_meta.get("type") in (_KNOB_TYPE_INT, _KNOB_TYPE_FLOAT):
            check_numeric_knob(knob_name, value, knob_meta["type"])
        resolved.knobs[knob_name] = ResolvedKnob(
            name=knob_name,
            value=value,
            arg_style=knob_meta.get("arg_style", definition.get("arg_style", DEFAULT_ARG_STYLE)),
            env_var=knob_meta.get("env_var"),
            type=knob_meta.get("type"),
        )
    return resolved


def effective_post_load(system_spec: dict[str, Any], shared_post_load: dict[str, Any]) -> dict[str, Any]:
    """Resolve the post_load dict that actually applies to one ``systems:`` entry.

    A system's own ``post_load:`` is a *selection* override — legal even when
    the system fully supports the shared default — that lets one experiment
    apply post-load steps to some named systems and not others. Omitting it
    falls back to the shared ``loading.post_load`` default, so today's
    single-block experiment.yml files keep resolving exactly as before. See
    "Validation ordering" in ``dev/Design-Catalog-Contract.md``.

    :param system_spec: One entry of experiment.yml's ``systems:`` list.
    :param shared_post_load: The top-level ``loading.post_load`` default.
    :return: The post_load dict this system actually resolves to.
    :rtype: dict[str, Any]
    """
    return system_spec.get("post_load", shared_post_load)


def ddl_declarations(catalog: dict[str, Any], system_name: str, workload_name: str) -> dict[str, Any]:
    """Return the DDL parameters a system declares for a workload (capability).

    Mirrors the ``ddl-parameters.config`` of the workload's script folder for
    that system (see :mod:`bexhoma.ddl_parameters`); empty when it has none.

    :param catalog: Parsed catalog.
    :param system_name: System name.
    :param workload_name: Workload name.
    :return: ``{key: {type, values, default, ...}}``.
    :rtype: dict[str, Any]
    """
    definition = resolve_system_definition(catalog, system_name)
    return (definition.get("ddl") or {}).get(workload_name) or {}


def ddl_selection(experiment: dict[str, Any]) -> dict[str, list[Any]]:
    """Collect the DDL values the experiment selects, one list per key.

    A list sweeps the key. Systems must agree on a key (see
    :func:`validate_ddl`), so the first system that sets it gives the values.

    :param experiment: Parsed experiment spec.
    :return: ``{key: [values]}`` in the order of ``systems:``.
    :rtype: dict[str, list[Any]]
    """
    selection: dict[str, list[Any]] = {}
    for system_spec in experiment.get("systems", []):
        for key, value in (system_spec.get("ddl") or {}).items():
            selection.setdefault(key, list(value) if isinstance(value, list) else [value])
    return selection


def validate_ddl(catalog: dict[str, Any], experiment: dict[str, Any]) -> None:
    """Check every ``systems[].ddl`` against the catalog's DDL capability.

    A key must be declared for the system and workload, every value legal
    (one of ``values``, or an integer within ``min``/``max`` for
    ``type: int``), a list non-empty.
    ``-xddl`` applies to every configuration that declares the key, so all
    systems of the experiment that declare a key must select the same values.
    A sweep (a list with several values) creates configurations next to the
    systems, which a resource sweep (its ``--set`` scopes name configurations
    by position) and a storage class (one volume name for all values of a
    system) cannot follow.

    :param catalog: Parsed catalog.
    :param experiment: Parsed experiment spec.
    :raises SpecError: On any violation.
    """
    workload_name = experiment["workload"]["name"]
    system_specs = experiment.get("systems", [])
    selected: dict[str, list[Any]] = {}
    for system_spec in system_specs:
        ddl = system_spec.get("ddl")
        if ddl is None:
            continue
        if not isinstance(ddl, dict):
            raise SpecError(f"systems[{system_spec['name']}].ddl must be an object {{key: value}}")
        declared = ddl_declarations(catalog, system_spec["name"], workload_name)
        for key, value in ddl.items():
            if key not in declared:
                raise SpecError(
                    f"system '{system_spec['name']}' declares no DDL parameter '{key}' for workload "
                    f"'{workload_name}'; declared: {sorted(declared) or 'none'}")
            values = value if isinstance(value, list) else [value]
            if not values:
                raise SpecError(f"systems[{system_spec['name']}].ddl.{key} is an empty list")
            declaration = declared[key]
            for entry in values:
                if declaration.get("type") == _KNOB_TYPE_INT:
                    if isinstance(entry, bool) or not isinstance(entry, int):
                        raise SpecError(f"ddl.{key}={entry!r} must be an integer")
                    low, high = declaration.get("min"), declaration.get("max")
                    if (low is not None and entry < low) or (high is not None and entry > high):
                        raise SpecError(f"ddl.{key}={entry} is outside [{low}, {high}]")
                elif str(entry) not in [str(legal) for legal in declaration.get("values", [])]:
                    raise SpecError(f"ddl.{key}={entry!r} is not one of {declaration.get('values')}")
            if key in selected and [str(v) for v in selected[key]] != [str(v) for v in values]:
                raise SpecError(
                    f"systems select different values for DDL parameter '{key}'; -xddl applies one "
                    "value list to every system declaring the key -- run the other values in a "
                    "follow-up experiment")
            selected[key] = values
    for system_spec in system_specs:
        for key in ddl_declarations(catalog, system_spec["name"], workload_name):
            if key in selected and key not in (system_spec.get("ddl") or {}):
                raise SpecError(
                    f"system '{system_spec['name']}' also declares DDL parameter '{key}' and would "
                    f"get the value of another system; set systems[{system_spec['name']}].ddl.{key} "
                    "to the same value")
    if any(len(values) > 1 for values in selected.values()):
        resources = experiment.get("resources") or {}
        swept = [name for name in ("cpu", "memory", "storage_class")
                 if isinstance(resources.get(name), list) and len(resources[name]) > 1]
        if swept:
            raise SpecError(
                f"a DDL sweep cannot be combined with a resources sweep ({', '.join(swept)}) -- "
                "sweep one of them per experiment")
        if any(cell is not None for cell in storage_class_cells(resources)):
            raise SpecError(
                "a DDL sweep needs ephemeral storage: all values of a system would share one "
                "volume name, so resources.storage_class must be unset -- sweep on a storage "
                "class with one experiment per value")


def _validate_run_fields(experiment: dict[str, Any]) -> None:
    """Validate the optional top-level fields of how the experiment runs (step of :func:`validate_experiment`).

    ``follow_up_of`` is a string, ``max_sut``/``max_sut_experiment`` are
    non-negative integers (0 = no limit), ``fail_fast`` is a bool.

    :param experiment: Parsed experiment spec.
    :raises SpecError: On a field of the wrong type.
    """
    follow_up_of = experiment.get("follow_up_of")
    if follow_up_of is not None and not isinstance(follow_up_of, str):
        raise SpecError("'follow_up_of' must be a string (a prior run's experiment_code)")
    for cap_field in ("max_sut", "max_sut_experiment"):
        cap = experiment.get(cap_field)
        if cap is not None and (isinstance(cap, bool) or not isinstance(cap, int) or cap < 0):
            raise SpecError(f"'{cap_field}' must be a non-negative integer (0 = no limit)")
    fail_fast = experiment.get("fail_fast")
    if fail_fast is not None and not isinstance(fail_fast, bool):
        raise SpecError("'fail_fast' must be true or false")


def validate_experiment(catalog: dict[str, Any], experiment: dict[str, Any]) -> None:
    """Validate an experiment spec against the catalog before translation.

    Checks, in order: every field in :data:`_REQUIRED_HEADER_FIELDS` is
    present and non-empty (``title``, ``hypothesis``, ``discriminates`` — an
    experiment.yml must state what it's testing and which factor it isolates
    before anything else is resolved); the optional ``follow_up_of``, if
    present, is a string; the optional ``max_sut``/``max_sut_experiment``
    concurrent-SUT caps, if present, are non-negative integers (0 = no
    limit); the optional ``fail_fast``, if present, is a bool;
    ``observe.metrics`` is a non-empty list of keys exactly when
    hardware monitoring is switched on; the workload exists; every named
    system is in the workload's ``supports:`` list; and, for each system's
    *effective* post_load (its own ``systems[].post_load`` override — a
    selection choice — or else the shared ``loading.post_load`` default),
    that every option is a legal workload parameter (legality) and that the
    system's ``physical_design`` actually supports the requested value
    (support); finally every ``systems[].ddl`` selection against the
    system's DDL capability (:func:`validate_ddl`). See "Validation
    ordering" in ``dev/Design-Catalog-Contract.md``.

    :param catalog: Parsed catalog.
    :param experiment: Parsed experiment spec.
    :raises SpecError: On any validation failure.
    """
    for field_name in _REQUIRED_HEADER_FIELDS:
        if not experiment.get(field_name):
            raise SpecError(f"experiment.yml is missing required header field '{field_name}'")
    if not isinstance(experiment["discriminates"], list):
        raise SpecError("'discriminates' must be a list of factor names")
    _validate_run_fields(experiment)

    resources = experiment.get("resources") or {}
    storage_class_cells(resources)
    for remove_field in ("remove_existing", "remove_per_repetition"):
        remove_value = (resources.get("storage") or {}).get(remove_field)
        if remove_value is not None and not isinstance(remove_value, bool):
            raise SpecError(f"resources.storage.{remove_field} must be true or false")
    storage = resources.get("storage") or {}
    if storage.get("remove_per_repetition") is True and storage.get("remove_existing") is False:
        raise SpecError(
            "resources.storage.remove_per_repetition deletes the volume before every "
            "repetition, including the first, but remove_existing is false; drop one of them")

    observe = experiment.get("observe") or {}
    metrics = observe.get("metrics")
    hardware_monitoring = observe.get("monitoring_sut") or observe.get("monitoring_cluster")
    if metrics is not None:
        if not isinstance(metrics, list) or not all(isinstance(key, str) for key in metrics):
            raise SpecError("observe.metrics must be a list of hardware metric keys")
        if not hardware_monitoring:
            raise SpecError(
                "observe.metrics only takes effect with observe.monitoring_sut or observe.monitoring_cluster")
    if hardware_monitoring and not metrics:
        raise SpecError(
            "hardware monitoring is on, but observe.metrics names no metric; list the hardware "
            "metrics the hypothesis relies on, even those that are active by default")

    workload_name = experiment["workload"]["name"]
    workloads = catalog.get("workloads", {})
    if workload_name not in workloads:
        raise SpecError(f"unknown workload '{workload_name}'")
    workload = workloads[workload_name]

    system_specs = experiment.get("systems", [])
    supported = workload.get("supports", [])
    for system_spec in system_specs:
        if system_spec["name"] not in supported:
            raise SpecError(f"workload '{workload_name}' does not support system '{system_spec['name']}'")

    shared_post_load = experiment.get("loading", {}).get("post_load", {})
    catalog_post_load = workload.get("loading", {}).get("post_load", {})
    for system_spec in system_specs:
        system_name = system_spec["name"]
        post_load = effective_post_load(system_spec, shared_post_load)
        for option_name, value in post_load.items():
            if option_name not in catalog_post_load:
                raise SpecError(f"unknown post_load option '{option_name}' for workload '{workload_name}'")
            option = catalog_post_load[option_name]
            if option.get("type") == "enum" and value not in option.get("values", []):
                raise SpecError(f"post_load.{option_name}={value!r} is not one of {option.get('values')}")
            definition = resolve_system_definition(catalog, system_name)
            physical_design = definition.get("physical_design")
            if physical_design is None:
                raise SpecError(
                    f"system '{system_name}' has no physical_design concept; "
                    f"cannot honor post_load.{option_name}"
                )
            supported_value = physical_design.get(option_name)
            if isinstance(supported_value, list):
                if value not in supported_value:
                    raise SpecError(
                        f"system '{system_name}' does not support post_load.{option_name}={value!r}"
                    )
            elif value and not supported_value:
                raise SpecError(f"system '{system_name}' does not support post_load.{option_name}")

    validate_ddl(catalog, experiment)


def _node_allocatable_ceiling(
    environment: dict[str, Any],
    node_name: Optional[str],
    nodes_by_name: dict[str, dict[str, Any]],
) -> tuple[Optional[float], Optional[int], str]:
    """Resolve the CPU/memory ceiling a ``resources:`` block must fit under.

    :param environment: Parsed environment descriptor.
    :param node_name: The ``placement.sut`` node name, or ``None`` when unpinned.
    :param nodes_by_name: ``environment["nodes"]`` indexed by node name.
    :return: ``(max_cpu_cores, max_memory_bytes, ceiling_scope)``; either
        ceiling is ``None`` when the environment descriptor doesn't record it.
    :rtype: tuple[Optional[float], Optional[int], str]
    """
    if node_name is not None and node_name in nodes_by_name:
        allocatable = nodes_by_name[node_name]["allocatable"]
        return (
            parse_cpu_quantity(allocatable["cpu"]),
            parse_memory_quantity(allocatable["memory"]),
            f"node '{node_name}'",
        )
    resource_limits = environment.get("resource_limits", {})
    max_cpu = resource_limits.get("max_allocatable_cpu")
    max_memory = resource_limits.get("max_allocatable_memory")
    return (
        parse_cpu_quantity(max_cpu) if max_cpu is not None else None,
        parse_memory_quantity(max_memory) if max_memory is not None else None,
        "the cluster's max_allocatable_* ceiling",
    )


def validate_environment(environment: dict[str, Any], experiment: dict[str, Any],
                         cluster_config: Optional[dict[str, Any]] = None) -> None:
    """Validate an experiment spec against the cluster's ``environment.yml``.

    Checks, in order: when ``cluster_config`` is given, that
    ``environment.yml`` is not stale against it (see
    :func:`check_environment_current`); every node named under ``placement:`` exists in
    ``environment.yml`` and is not excluded (tainted); every
    ``resources.cpu``/``resources.memory`` sweep cell's ``request``/``limit``
    fits under the allocatable capacity of the ``placement.sut`` node (or the
    cluster-wide ``resource_limits`` ceiling, when no SUT node is pinned);
    when set, ``resources.storage_class`` names a storage class the
    cluster marks usable (see :func:`usable_storage_classes`); and every ``observe.metrics`` key is a hardware
    metric in ``monitoring.hardware`` that has data in Prometheus.

    This is independent of :func:`validate_experiment`: that function checks
    an experiment against what the catalog *permits*; this one checks it
    against what the cluster actually *has*. Neither function depends on the
    other, so callers that only have one of the two files can still validate
    what they have.

    :param environment: Parsed environment descriptor, as returned by
        :func:`load_environment`.
    :param experiment: Parsed experiment spec.
    :param cluster_config: Parsed ``cluster.config`` the experiment would run
        with; ``None`` skips the staleness check.
    :raises SpecError: On any validation failure.
    """
    if cluster_config is not None:
        check_environment_current(environment, cluster_config)
    nodes_by_name = {node["name"]: node for node in environment.get("nodes", [])}
    excluded_node_names = {node["name"] for node in environment.get("excluded_nodes", [])}

    placement = experiment.get("placement", {})
    for role in _PLACEMENT_ROLES:
        node_name = placement.get(role)
        if node_name is None:
            continue
        if node_name in excluded_node_names:
            raise SpecError(f"placement.{role} node '{node_name}' is excluded from scheduling (tainted)")
        if node_name not in nodes_by_name:
            raise SpecError(f"placement.{role} node '{node_name}' is not in environment.yml's nodes")

    resources = experiment.get("resources", {})
    cpu_cells = resources.get("cpu", {})
    cpu_cells = cpu_cells if isinstance(cpu_cells, list) else [cpu_cells]
    memory_cells = resources.get("memory", {})
    memory_cells = memory_cells if isinstance(memory_cells, list) else [memory_cells]

    max_cpu, max_memory, ceiling_scope = _node_allocatable_ceiling(
        environment, placement.get("sut"), nodes_by_name
    )

    for cell in cpu_cells:
        for key in ("request", "limit"):
            value = cell.get(key)
            if value is None or max_cpu is None:
                continue
            if parse_cpu_quantity(value) > max_cpu:
                raise SpecError(
                    f"resources.cpu.{key}={value!r} exceeds {ceiling_scope}'s allocatable cpu ({max_cpu} cores)"
                )
    for cell in memory_cells:
        for key in ("request", "limit"):
            value = cell.get(key)
            if value is None or max_memory is None:
                continue
            if parse_memory_quantity(value) > max_memory:
                raise SpecError(
                    f"resources.memory.{key}={value!r} exceeds {ceiling_scope}'s "
                    f"allocatable memory ({max_memory} bytes)"
                )

    usable = usable_storage_classes(environment)
    for storage_class in storage_class_cells(resources):
        if storage_class is not None and storage_class not in usable:
            raise SpecError(
                f"resources.storage_class '{storage_class}' is not a usable storage class in "
                f"environment.yml; usable: {', '.join(usable) or 'none'}"
            )

    _validate_metrics(environment, (experiment.get("observe") or {}).get("metrics") or [],
                      storage_class_cells(resources))


def storage_class_cells(resources: dict[str, Any]) -> list[Optional[str]]:
    """Return ``resources.storage_class`` as one entry per listed cell.

    A single value (or an absent field) is one entry, broadcast to every
    resource cell like a single cpu/memory dict; a list sweeps the class,
    paired by position with the cpu/memory lists. ``None`` means ephemeral
    node-local storage.

    :param resources: The experiment's ``resources:`` block.
    :return: The listed storage classes, at least one.
    :rtype: list[Optional[str]]
    :raises SpecError: When the value is neither a class name, null, nor a
        non-empty list of them.
    """
    value = resources.get("storage_class")
    cells = value if isinstance(value, list) else [value]
    if not cells or not all(cell is None or (isinstance(cell, str) and cell) for cell in cells):
        raise SpecError(
            "resources.storage_class must be a storage class name, null, or a non-empty list of them")
    return cells


def removes_existing_storage(resources: dict[str, Any]) -> bool:
    """Whether the run deletes existing SUT volumes before loading (``-rsr``).

    ``resources.storage.remove_existing`` defaults to true whenever some cell
    asks for a storage class, so the run loads into a fresh volume and
    measures its own loading; without a class there is no volume to remove.

    :param resources: The experiment's ``resources:`` block.
    :return: True when ``-rsr`` is to be emitted.
    :rtype: bool
    """
    if not any(cell is not None for cell in storage_class_cells(resources)):
        return False
    return (resources.get("storage") or {}).get("remove_existing", True) is not False


def removes_storage_per_repetition(resources: dict[str, Any]) -> bool:
    """Whether the run deletes the SUT volumes before every repetition (``-rsrp``).

    ``resources.storage.remove_per_repetition`` defaults to false; without a
    storage class there is no volume to remove.

    :param resources: The experiment's ``resources:`` block.
    :return: True when ``-rsrp`` is to be emitted.
    :rtype: bool
    """
    if not any(cell is not None for cell in storage_class_cells(resources)):
        return False
    return (resources.get("storage") or {}).get("remove_per_repetition", False) is True


def usable_storage_classes(environment: dict[str, Any]) -> list[str]:
    """Return the storage classes an experiment may put its SUT volume on.

    The cluster may list classes bexhoma cannot use -- legacy provisioners,
    classes meant for other workloads -- so ``environment.yml`` marks each one
    ``usable``: declared in the cluster config, the only classes ``-rst``
    accepts. A file written before that flag existed carries the same fact
    as a non-null ``alias``.

    :param environment: Parsed environment descriptor.
    :return: Names of the usable classes, sorted.
    :rtype: list[str]
    """
    return sorted(
        entry["name"] for entry in environment.get("storage_classes", [])
        if isinstance(entry, dict) and "name" in entry
        and entry.get("usable", entry.get("alias") is not None)
    )


def _storage_misses_need(environment: dict[str, Any], storage_class: Optional[str], needs: str) -> str:
    """Why a storage cell cannot serve a metric with ``needs``, or ``""`` when it can.

    Bexhoma switches such a metric off for that configuration at run time
    (``bexhoma.ceph_storage``). Support that ``environment.yml`` could not
    check counts as possible.

    :param environment: Parsed environment descriptor.
    :param storage_class: One ``resources.storage_class`` cell (``None`` = ephemeral).
    :param needs: ``ceph_pool`` or ``ceph_volume``.
    :return: The reason, empty when the cell can serve it.
    :rtype: str
    """
    if storage_class is None:
        return "ephemeral storage has no Ceph volume"
    entry = next((entry for entry in environment.get("storage_classes", [])
                  if isinstance(entry, dict) and entry.get("name") == storage_class), None)
    ceph = (entry or {}).get("ceph")
    if not ceph:
        return f"{storage_class} is not a Ceph storage class"
    if ceph.get("pool_metrics") is False:
        return f"Prometheus has no Ceph metrics for {storage_class}'s pool {ceph.get('pool')}"
    if needs == "ceph_volume":
        if ceph.get("kind") != "rbd":
            return f"{storage_class} is {ceph.get('kind') or 'not RBD'}, which has no per-volume statistics"
        if ceph.get("volume_metrics") is False:
            return f"Prometheus has no per-volume statistics for {storage_class}'s pool {ceph.get('pool')}"
    return ""


def _validate_metrics(environment: dict[str, Any], metrics: list[str],
                      storage_cells: Optional[list[Optional[str]]] = None) -> None:
    """Check ``observe.metrics`` against ``environment.yml``'s ``monitoring.hardware``.

    A metric that ``needs`` Ceph storage (``ceph_pool``/``ceph_volume``) must
    be servable by at least one of the experiment's storage cells; in a
    storage-class sweep the other cells simply report it as not applicable.
    Otherwise bexhoma would switch it off for every configuration, and a
    metric the hypothesis relies on would silently never be collected.
    For the same reason a metric that needs object storage is refused: no
    system of an experiment spec uses a bucket yet.

    :param environment: Parsed environment descriptor.
    :param metrics: The experiment's ``observe.metrics`` (keys to switch on).
    :param storage_cells: The experiment's ``resources.storage_class`` cells;
        ``None`` skips the storage check.
    :raises SpecError: When the environment has no metric list, a key is unknown,
        a metric has no data, or no storage cell can serve a metric.
    """
    if not metrics:
        return
    hardware = (environment.get("monitoring") or {}).get("hardware")
    if not hardware:
        raise SpecError(
            "observe.metrics is set, but environment.yml has no monitoring.hardware section; "
            "regenerate it with 'bexhoma environment create'")
    for key in metrics:
        metric = hardware.get(key)
        if metric is None:
            raise SpecError(
                f"observe.metrics: {key} is not a hardware metric in environment.yml's "
                f"monitoring.hardware; known: {sorted(hardware)}")
        if metric.get("available") is False:
            raise SpecError(
                f"observe.metrics: {key} has no data in Prometheus "
                "(available: false when environment.yml was generated), so it would only collect empty readings")
        needs = metric.get("needs")
        if needs in (NEEDS_OBJECT_STORAGE, NEEDS_CEPH_GATEWAY):
            raise SpecError(
                f"observe.metrics: {key} needs a system with object storage ({needs}), which an "
                "experiment.yml cannot select yet. It would be switched off for every configuration")
        if needs and storage_cells is not None:
            reasons = [_storage_misses_need(environment, cell, needs) for cell in storage_cells]
            if all(reasons):
                raise SpecError(
                    f"observe.metrics: {key} needs a Ceph storage class ({needs}), and no "
                    f"resources.storage_class cell provides one: {'; '.join(dict.fromkeys(reasons))}. "
                    "It would be switched off for every configuration")


def build_argv(catalog: dict[str, Any], experiment: dict[str, Any]) -> list[str]:
    """Validate an experiment spec, then translate it into its workload's CLI argument vector.

    Carries no workload-specific knowledge itself: it validates
    ``experiment`` against ``catalog`` and dispatches, by
    ``experiment['workload']['name']``, to that workload's own argv builder.
    The builder is the ``argv_builder`` of the benchmark registered under that
    name (:mod:`bexhoma.benchmarks.registry`) — extending to another workload
    means giving its benchmark an argv builder, not changing this module.

    :param catalog: Parsed catalog.
    :param experiment: Parsed experiment spec.
    :return: Argument vector, usable as ``python <entry_script>.py`` followed by these tokens.
    :rtype: list[str]
    :raises SpecError: When ``experiment`` fails validation or resolution, or
        no argv builder exists yet for its workload.
    """
    validate_experiment(catalog, experiment)
    workload_name = experiment["workload"]["name"]
    # imported here: the registry's descriptors import the benchmarks, which import this package
    from bexhoma.benchmarks import registry
    descriptor = registry.descriptor_of(workload_name)
    if descriptor is None or descriptor.argv_builder is None:
        raise SpecError(f"no argv builder implemented yet for workload '{workload_name}'")
    return descriptor.argv_builder(catalog, experiment)


def entry_script_for_workload(workload_name: str) -> str:
    """Return the entry script a catalog-driven workload's argv runs through.

    :param workload_name: ``experiment['workload']['name']``.
    :return: Entry script filename of the benchmark registered under that name;
        for a name without an argv builder, the script of the first registered
        benchmark that has one, so :func:`build_command` still renders.
    :rtype: str
    """
    from bexhoma.benchmarks import registry
    catalog_driven = [d for d in registry.descriptors() if d.argv_builder is not None]
    descriptor = registry.descriptor_of(workload_name)
    if descriptor is None or descriptor not in catalog_driven:
        descriptor = catalog_driven[0]
    return descriptor.entry_script


def build_command(argv: list[str], entry_script: str = "tpch.py") -> str:
    """Render an argument vector as a copy-pasteable shell command.

    :param argv: Argument vector, as returned by :func:`build_argv`.
    :param entry_script: Entry script to invoke — see
        :func:`entry_script_for_workload`.
    :return: A single command string.
    :rtype: str
    """
    quoted = [f'"{token}"' if " " in token else token for token in argv]
    return " ".join(["python", entry_script, *quoted])


def translate(experiment_path: str, catalog_path: str) -> list[str]:
    """Load, validate, and translate an experiment.yml into the argument vector of its entry script.

    :param experiment_path: Path to the experiment spec.
    :param catalog_path: Path to ``catalog.yaml``.
    :return: Argument vector, usable as ``python <entry script>`` followed by these tokens.
    :rtype: list[str]
    """
    catalog = load_catalog(catalog_path)
    experiment = load_experiment(experiment_path)
    return build_argv(catalog, experiment)
