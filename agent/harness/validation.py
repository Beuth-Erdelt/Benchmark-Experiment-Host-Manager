"""Turn the dry-run validator's prose output into a structured verdict.

Wraps :mod:`bexhoma.spec` -- the same resolution path ``validate_experiment.py``
uses -- in the JSON envelope the agent reads back after every ``validate`` call.
Touches no cluster and spawns no subprocess, so the design loop can run offline.

Authors: Leonhard Liu
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import ast
import itertools
import math
import operator
import os
import re
from typing import Any, NamedTuple

import yaml

from bexhoma import spec, spec_argv

__all__ = [
    "PARSE_STAGE",
    "CATALOG_STAGE",
    "ENVIRONMENT_STAGE",
    "active_queries",
    "count_runs",
    "describe_tuning_differences",
    "knob_number",
    "resolved_configurations",
    "tuning_differences",
    "validate_spec",
]

#: The specification or a contract file could not be read or parsed as YAML.
PARSE_STAGE = "parse"
#: The specification does not resolve against ``contract_catalog.yml``.
CATALOG_STAGE = "catalog"
#: The specification resolves, but does not fit the cluster in ``environment.yml``.
ENVIRONMENT_STAGE = "environment"
#: The specification is legal and would run, but could not support its own claim.
METHODOLOGY_STAGE = "methodology"

#: Display path of the specification's top level, where nested blocks are named
#: by their own key rather than by a dotted path from the root.
_ROOT_PATH = "experiment.yml"
#: Suffix marking a block that repeats, so ``systems[0]`` and the schema's
#: ``systems[]`` compare equal when locating a misplaced field.
_INDEX_SUFFIX = "[]"
_INDEXED = re.compile(r"\[\d+\]")

#: Every ``type:`` the catalog is allowed to declare. The first group is
#: enforced by :func:`_check_value`; the second is recognised but left to
#: Patrick's resolver. A type outside this set is a typo in the contract, which
#: would otherwise switch that field's check off silently.
_KNOWN_TYPES = frozenset({
    "int", "str", "bool", "object", "list", "enum",
    "list[int]", "list[str]", "list[float]", "object or list[object]",
    "str or null or list[str or null]",
    "float", "memory", "quantity", "duration",
})

#: Rounds an experiment runs when it declares no concurrency sweep -- one round
#: of one client, which is what tpch.py falls back to.
#: Fewest repetitions from which a spread can be estimated at all, used when the
#: catalog names no minimum of its own for the workload (handbook M5.1).
_SPREAD_FLOOR = 2

#: Words that state adequacy instead of a testable outcome. A hypothesis built
#: only from these cannot be refuted by any measurement (handbook M1.1).
_ADEQUACY_STEMS = (
    "acceptab", "adequat", "reasonab", "satisfactor", "sufficient", "successful",
    "smooth", "properly", "correctly", "perform well", "performs well",
    "scale well", "scales well", "handle", "handles", "cope", "copes",
    "good performance", "fine",
)

#: Ways a hypothesis can name an outcome some measurement could contradict: a
#: direction, a margin, or a number to fall on one side of.
_COMPARATIVE_MARKERS = (
    "faster", "slower", "higher", "lower", "better", "worse", "more", "less",
    "fewer", "greater", "smaller", "shorter", "longer", "cheaper",
    "outperform", "beat", "exceed", "exceeds", "above", "below", "at least",
    "at most", "no more than", "no less than", "within", "than", "double",
    "doubles", "halve", "halves", "unchanged", "flat", "rises", "rise",
    "falls", "fall", "grows", "grow", "drops", "drop", "degrade", "degrades",
    "improve", "improves", "increase", "increases", "decrease", "decreases",
    "differ", "differs", "same", "equal",
)

_DEFAULT_ROUNDS = [1]
_DEFAULT_REPETITIONS = 1
#: The resources fields that sweep: lists paired by position, one entry per
#: configuration, a single value broadcast to all of them.
_SWEPT_RESOURCES = ("cpu", "memory", "storage_class")
#: Resources a knob's ``bounds:`` may name, each with the ``derive:`` input
#: that carries its limit (``catalog_concepts.knob_bounds``).
_BOUND_LIMIT_INPUTS = {"cpu": "cpu_limit", "memory": "memory_limit"}

#: What a ``memory_budget`` formula may use besides numbers and names: the four
#: arithmetic operators and the two functions an upper bound needs.
_BUDGET_BINARY_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
}
_BUDGET_FUNCTIONS = {"min": min, "max": max}
#: Bytes per unit of the memory suffixes systems declare in ``memory_units``;
#: binary, as PostgreSQL reads them.
_SYSTEM_MEMORY_UNITS = {"B": 1, "kB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4}
_GIBIBYTE_BYTES = 1024 ** 3

#: The workload whose benchmarking phase splits a finite operation count across
#: its pods and reports the sum of their rates as the phase rate.
_SPLIT_WORK_WORKLOAD = "ycsb"
_DEFAULT_BENCHMARKING_PODS = 1


def active_queries(experiment: Any) -> frozenset[int] | None:
    """Return the queries an experiment restricts its workload to.

    :param experiment: A parsed specification.
    :return: The set in ``workload.params.active_queries``, or ``None`` when the
        experiment names none and so runs every query of its benchmark.
    """
    workload = experiment.get("workload") if isinstance(experiment, dict) else None
    params = workload.get("params") if isinstance(workload, dict) else None
    queries = params.get("active_queries") if isinstance(params, dict) else None
    if not isinstance(queries, list):
        return None
    try:
        return frozenset(queries)
    except TypeError:  # an unhashable entry; the catalog check names it
        return frozenset()


def _error(kind: str, message: str, stage: str = CATALOG_STAGE) -> dict[str, str]:
    """Build one verdict error entry.

    :param kind: Stable name of the refusal, so a reader can tell refusals
        apart without depending on the wording of ``message``.
    :param message: What is wrong and how to fix it, for the model.
    :param stage: The check that refused it.
    """
    return {"stage": stage, "kind": kind, "message": message}


def _check_int(value: Any, definition: dict[str, Any], path: str) -> dict[str, str] | None:
    """Check one value is an integer within the ``min``/``max`` its definition declares."""
    # bool is a subclass of int in Python, so it has to be excluded explicitly.
    if isinstance(value, bool) or not isinstance(value, int):
        return _error("wrong_type", f"{path} must be an integer, not {type(value).__name__}")
    minimum, maximum = definition.get("min"), definition.get("max")
    if minimum is not None and value < minimum:
        return _error("below_minimum", f"{path}={value} is below the declared minimum of {minimum}")
    if maximum is not None and value > maximum:
        return _error("above_maximum", f"{path}={value} is above the declared maximum of {maximum}")
    return None


def _check_value(value: Any, definition: Any, path: str) -> dict[str, str] | None:
    """Check one field's value against the type and bounds the catalog declares.

    Enforces the primitive types used by ``experiment_schema``. Domain-specific
    values such as Kubernetes quantities remain Patrick's resolver's job.

    :param value: The value the experiment supplied.
    :param definition: The catalog's definition of this field, which is a plain
        string for fields the catalog documents without a full definition.
    :param path: Dotted path of the field, for the error message.
    :return: An error entry, or ``None`` when the value fits.
    :rtype: dict[str, str] | None
    """
    if not isinstance(definition, dict):
        return None
    declared = definition.get("type")
    if declared is not None and declared not in _KNOWN_TYPES:
        return _error("unrecognised_type",
                      f"{path}: the catalog declares unrecognised type {declared!r}")
    if declared == "int":
        return _check_int(value, definition, path)
    if declared == "str" and not isinstance(value, str):
        return _error("wrong_type", f"{path} must be a string, not {type(value).__name__}")
    if declared == "bool" and not isinstance(value, bool):
        return _error("wrong_type", f"{path} must be a boolean, not {type(value).__name__}")
    if declared == "object" and not isinstance(value, dict):
        return _error("wrong_type", f"{path} must be an object, not {type(value).__name__}")
    if declared == "list" and not isinstance(value, list):
        return _error("wrong_type", f"{path} must be a list, not {type(value).__name__}")
    if declared == "enum" and value not in definition.get("values", []):
        return _error("not_allowed_value",
                      f"{path}={value!r} is not one of {definition.get('values', [])}")
    if declared in ("list[int]", "list[str]"):
        if not isinstance(value, list):
            item_name = "integers" if declared == "list[int]" else "strings"
            return _error("wrong_type",
                          f"{path} must be a list of {item_name}, not {type(value).__name__}")
        if not value:
            return _error("empty_list", f"{path} must not be empty")
        for index, item in enumerate(value):
            item_path = f"{path}[{index}]"
            if declared == "list[int]":
                if error := _check_int(item, definition, item_path):
                    return error
            elif not isinstance(item, str):
                return _error("wrong_type",
                              f"{item_path} must be a string, not {type(item).__name__}")
    if declared == "list[float]":
        if not isinstance(value, list):
            return _error("wrong_type",
                          f"{path} must be a list of numbers, not {type(value).__name__}")
        if not value:
            return _error("empty_list", f"{path} must not be empty")
        for index, item in enumerate(value):
            # bool is a subclass of int, so an accidental true/false must not pass.
            if isinstance(item, bool) or not isinstance(item, (int, float)):
                return _error("wrong_type",
                    f"{path}[{index}] must be a number, not {type(item).__name__}")
    if declared == "object or list[object]":
        cells = value if isinstance(value, list) else [value]
        if not cells or any(not isinstance(cell, dict) for cell in cells):
            return _error("wrong_type", f"{path} must be an object or a non-empty list of objects")
    if declared == "str or null or list[str or null]":
        cells = value if isinstance(value, list) else [value]
        if not cells or any(cell is not None and not isinstance(cell, str) for cell in cells):
            return _error("wrong_type",
                          f"{path} must be a string, null, or a non-empty list of them")
    return None


def _schema_locations(
    catalog: dict[str, Any], experiment: Any,
) -> dict[str, list[str]]:
    """Index every field name the contract defines against the blocks it is legal in.

    Walks the experiment schema and the contract of the workload this
    specification names, so a field rejected in one block can be pointed at the
    block that accepts it.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param experiment: Loaded experiment.yml, read only for its workload name.
    :return: Field name to the sorted display paths defining it.
    :rtype: dict[str, list[str]]
    """
    found: dict[str, set[str]] = {}

    def walk(fields: Any, path: str) -> None:
        if not isinstance(fields, dict):
            return
        for name, definition in fields.items():
            found.setdefault(name, set()).add(path)
            if not isinstance(definition, dict):
                continue
            child = name if path == _ROOT_PATH else f"{path}.{name}"
            walk(definition.get("fields"), child)
            walk(definition.get("item_fields"), f"{child}{_INDEX_SUFFIX}")

    schema = catalog.get("experiment_schema", {}).get("fields", {})
    walk(schema, _ROOT_PATH)

    workload = experiment.get("workload") if isinstance(experiment, dict) else None
    name = workload.get("name") if isinstance(workload, dict) else None
    contract = catalog.get("workloads", {}).get(name, {})
    if isinstance(contract, dict):
        walk(contract.get("params"), "workload.params")
        loading = contract.get("loading")
        walk(loading, "loading")
        if isinstance(loading, dict):
            walk(loading.get("post_load"), "loading.post_load")
        walk(contract.get("benchmarking"), "benchmarking")

    return {field: sorted(paths) for field, paths in found.items()}


def _defined_elsewhere(
    name: str, path: str, locations: dict[str, list[str]] | None,
) -> str:
    """Name the blocks defining ``name``, other than the one it was written in."""
    if not locations:
        return ""
    here = _INDEXED.sub(_INDEX_SUFFIX, path)
    others = [where for where in locations.get(name, []) if where != here]
    return " or ".join(others)


def _check_fields(
    value: Any, allowed: Any, path: str,
    locations: dict[str, list[str]] | None = None,
) -> dict[str, str] | None:
    """Reject unknown keys, then check each known key's value against its definition.

    :param value: The block being checked.
    :param allowed: The field definitions legal in this block.
    :param path: Display path of the block, used in messages.
    :param locations: Field name to the paths the contract defines it at, used
        to point a misplaced field at the block it belongs in.
    """
    if not isinstance(value, dict):
        return _error("wrong_type", f"{path} must be an object")
    unknown = set(value) - set(allowed)
    if unknown:
        name = sorted(unknown)[0]
        message = f"{path} contains unknown field '{name}'"
        # A field that is legal elsewhere is misplaced rather than invented, and
        # the schema already knows where it belongs. Saying so turns a rejection
        # the author has to search the contract to resolve into one they can act
        # on, the way an unavailable storage class names the classes that exist.
        if elsewhere := _defined_elsewhere(name, path, locations):
            message += f"; the contract defines '{name}' under {elsewhere}"
        return _error("unknown_field", message)
    for name, definition in allowed.items():
        if isinstance(definition, dict) and definition.get("required") and not value.get(name):
            return _error("missing_field", f"{path} is missing required field '{name}'")
    for name, item in value.items():
        # YAML's null says "no value" just as plainly as leaving the key out,
        # and the catalog documents null as meaning unset for the fields whose
        # profiles accept it. Only a required field may not be null, which the
        # missing-field check above already rejects.
        if item is None:
            continue
        error = _check_value(item, allowed[name], f"{path}.{name}")
        if error:
            return error
    return None


def _check_requests_fit_limits(resources: dict[str, Any]) -> dict[str, str] | None:
    """Reject a resource cell that requests more than its own limit allows."""
    for resource, parse in (("cpu", spec.parse_cpu_quantity), ("memory", spec.parse_memory_quantity)):
        cells = resources.get(resource, {})
        for index, cell in enumerate(cells if isinstance(cells, list) else [cells]):
            request, limit = cell.get("request"), cell.get("limit")
            if request is None or limit is None:
                continue
            try:
                if parse(request) > parse(limit):
                    return _error("request_exceeds_limit",
                                  f"resources.{resource}[{index}].request={request!r} "
                                  f"exceeds its own limit={limit!r}")
            except (spec.SpecError, TypeError, ValueError) as error:
                return _error("invalid_quantity", str(error))
    return None


class _Expansion(NamedTuple):
    """How many of each factor an experiment expands to.

    :ivar systems: Systems under test crossed by the experiment.
    :ivar resource_cells: Cells of the CPU/memory sweep, one when there is none.
    :ivar rounds: Entries of the parallel-client sweep.
    :ivar repetitions: Times the whole round list repeats.
    """

    systems: int
    resource_cells: int
    rounds: int
    repetitions: int


def _ddl_cells(experiment: dict[str, Any]) -> int:
    """Count the configurations a ``systems[].ddl`` sweep creates per system.

    Every listed value of a key is one configuration, keys are crossed
    (``-xddl`` sweeps their product); systems agree on shared keys
    (:func:`bexhoma.spec.validate_ddl`), so each key counts once.

    :param experiment: A loaded experiment.yml.
    :return: Configurations per system, 1 without a sweep.
    :rtype: int
    """
    counts: dict[str, int] = {}
    for system in experiment.get("systems") or []:
        ddl = system.get("ddl") if isinstance(system, dict) else None
        for key, value in (ddl.items() if isinstance(ddl, dict) else ()):
            if isinstance(value, list) and value:
                counts.setdefault(key, len(value))
    return math.prod(counts.values()) if counts else 1


def _expansion(experiment: dict[str, Any]) -> _Expansion:
    """Measure the factors an experiment varies.

    Both the run count and the repetitions rule need these four numbers, and
    they have to agree about them, so they are counted once here. A DDL sweep
    adds configurations per system like a resource sweep (the two are never
    combined, see :func:`bexhoma.spec.validate_ddl`), so it counts as cells.

    :param experiment: A loaded experiment.yml.
    :return: The four factor sizes.
    :rtype: _Expansion
    """
    resources = experiment.get("resources") or {}
    # A sweep is a list of cells; anything else is a single fixed cell.
    cells = [resources.get(resource) for resource in _SWEPT_RESOURCES]
    workload = experiment.get("workload") or {}
    return _Expansion(
        systems=len(experiment.get("systems") or []),
        resource_cells=max(
            (len(cell) for cell in cells if isinstance(cell, list) and cell),
            default=1,
        ) * _ddl_cells(experiment),
        rounds=len(workload.get("rounds") or _DEFAULT_ROUNDS),
        repetitions=workload.get("repetitions") or _DEFAULT_REPETITIONS,
    )


def _check_workload_shape(
    catalog: dict[str, Any], experiment: Any, schema: dict[str, Any],
    locations: dict[str, list[str]] | None = None,
) -> dict[str, str] | None:
    """Check the workload block and the loading block its contract governs."""
    workload = experiment.get("workload", {})
    if error := _check_fields(workload, schema["workload"]["fields"], "workload",
                              locations):
        return error
    contract = catalog.get("workloads", {}).get(workload.get("name"), {})
    if error := _check_fields(
        workload.get("params", {}), contract.get("params", {}), "workload.params",
        locations,
    ):
        return error

    loading = experiment.get("loading", {})
    # The workload's own loading block carries the bounds (pods/threads min: 1);
    # the schema block carries the shape. Merge so both are enforced from where
    # each is declared, rather than duplicating the bounds into the schema.
    loading_fields = {**schema["loading"]["fields"], **contract.get("loading", {})}
    if error := _check_fields(loading, loading_fields, "loading", locations):
        return error
    if error := _check_fields(loading.get("post_load", {}),
                              contract.get("loading", {}).get("post_load", {}),
                              "loading.post_load", locations):
        return error

    # benchmarking: is optional and, today, only ycsb declares bounds for it;
    # a workload with no benchmarking contract still accepts the schema's
    # bare pods/threads shape, exactly like loading before any workload
    # declared post_load options for it.
    benchmarking = experiment.get("benchmarking", {})
    benchmarking_fields = {
        **schema["benchmarking"]["fields"], **contract.get("benchmarking", {}),
    }
    return _check_fields(benchmarking, benchmarking_fields, "benchmarking", locations)


def _check_systems_shape(
    experiment: Any, schema: dict[str, Any],
    locations: dict[str, list[str]] | None = None,
) -> dict[str, str] | None:
    """Check each system entry, and refuse treatments Bexhoma would merge."""
    systems = experiment.get("systems", [])
    if not isinstance(systems, list):
        return _error("wrong_type", "systems must be a list")
    item_fields = schema["systems"]["item_fields"]
    for index, system in enumerate(systems):
        if error := _check_fields(system, item_fields, f"systems[{index}]",
                                  locations):
            return error
    names = [system["name"] for system in systems]
    if repeated := sorted({name for name in names if names.count(name) > 1}):
        return _error("repeated_system",
            "systems repeats system name(s) "
            f"{repeated}, but the Bexhoma TPC-H runtime collapses same-named "
            "entries into one configuration; run one treatment in this experiment "
            "and use a follow-up experiment for the other treatment",
            METHODOLOGY_STAGE,
        )
    return None


def _check_resources_shape(
    experiment: Any, schema: dict[str, Any],
    locations: dict[str, list[str]] | None = None,
) -> dict[str, str] | None:
    """Check the resource block, each sweep cell, storage, and request/limit sanity."""
    fields = schema["resources"]["fields"]
    resources = experiment.get("resources", {})
    if error := _check_fields(resources, fields, "resources", locations):
        return error
    for resource in ("cpu", "memory"):
        cells = resources.get(resource, {})
        for index, cell in enumerate(cells if isinstance(cells, list) else [cells]):
            if error := _check_fields(cell, fields[resource]["item_fields"],
                                      f"resources.{resource}[{index}]", locations):
                return error
    if error := _check_fields(resources.get("storage", {}),
                              fields["storage"]["fields"], "resources.storage",
                              locations):
        return error
    return _check_requests_fit_limits(resources)


def _check_declared_factors(
    experiment: Any, schema: dict[str, Any],
) -> dict[str, str] | None:
    """Require ``discriminates`` to name exactly the factors the experiment varies."""
    declared = experiment.get("discriminates", [])
    if not isinstance(declared, list):
        return _error("wrong_type", "discriminates must be a list")
    allowed = set(schema["discriminates"].get("values", []))
    if allowed and (unknown := set(declared) - allowed):
        return _error("unknown_factor",
                      f"discriminates contains unknown factor '{sorted(unknown)[0]}'")

    resources = experiment.get("resources", {})
    expansion = _expansion(experiment)
    varied = set()
    if expansion.systems > 1:
        varied.add("system")
    if expansion.rounds > 1:
        varied.add("concurrency")
    for resource in ("cpu", "memory"):
        if isinstance(resources.get(resource), list) and len(resources[resource]) > 1:
            varied.add(resource)
    # A storage list varies the backend only when it names two of them; a list
    # repeating one class just broadcasts it alongside another sweep.
    storage_classes = resources.get("storage_class")
    if isinstance(storage_classes, list) and len(set(storage_classes)) > 1:
        varied.add("storage_class")
    if _ddl_cells(experiment) > 1:
        varied.add("ddl")
    if mismatch := varied.symmetric_difference(declared):
        message = ("M2.6: discriminates must name exactly the varied factors; "
                   f"declared {sorted(declared)}, varied {sorted(varied)}; "
                   f"they differ on {sorted(mismatch)}")
        # An experiment that varies nothing cannot satisfy the rule by editing
        # discriminates, which the catalog requires to be a non-empty list, so
        # the only way out is a second treatment.
        if not varied:
            message += (". This experiment runs a single treatment, so there is "
                        "nothing to isolate: add a second system the workload "
                        "supports, a second entry in rounds to vary concurrency, "
                        "a list of cpu, memory or storage_class cells, or a list "
                        "of values in systems[].ddl")
        return _error("factors_mismatch", message, METHODOLOGY_STAGE)
    return None


def resolved_configurations(experiment: dict[str, Any]) -> list[dict[str, Any]]:
    """Resolve the resource sweep into the configurations that will actually run.

    ``resources.cpu``, ``resources.memory`` and ``resources.storage_class``
    are paired by position rather than crossed: configuration *i* takes entry
    *i* of each list, and a single entry is broadcast to every configuration.
    This mirrors the pairing
    :func:`bexhoma.benchmarks.tpch.catalog.build_tpch_argv` performs on the
    same specification, so what is reported here is what Bexhoma will run. A
    design that means to cross them has to enumerate the combinations itself.

    :param experiment: A loaded experiment.yml.
    :return: One ``{"cpu": cell, "memory": cell}`` mapping per configuration,
        plus ``"storage_class"`` (a class name, ``None`` for ephemeral) when
        the specification sets one; empty when two lists with several entries
        differ in length, which Bexhoma refuses, so nothing would run.
    :rtype: list[dict[str, Any]]
    """
    resources = experiment.get("resources") or {}
    swept = {}
    for resource in ("cpu", "memory"):
        cells = resources.get(resource) or {}
        swept[resource] = cells if isinstance(cells, list) else [cells]
    storage_classes = resources.get("storage_class")
    if storage_classes is not None:
        swept["storage_class"] = (
            storage_classes if isinstance(storage_classes, list) and storage_classes
            else [storage_classes]
        )
    count = max(len(cells) for cells in swept.values())
    # The verdict that reports this refusal resolves the configurations too, so
    # raising here would turn a refused design into a crashed tool call.
    if any(len(cells) not in (1, count) for cells in swept.values()):
        return []
    return [
        {
            resource: cells[index] if len(cells) > 1 else cells[0]
            for resource, cells in swept.items()
        }
        for index in range(count)
    ]


def _describe_configuration(configuration: dict[str, Any]) -> str:
    """Render one resolved configuration as a ``cpu=..., memory=...`` line."""
    return ", ".join(
        f"{resource}={_cell_label(cell)}" for resource, cell in configuration.items()
    )


def _cell_label(cell: Any) -> str:
    """Name one resource cell: a cpu/memory dict by its limit, a storage class by name."""
    if isinstance(cell, dict):
        return str(cell.get("limit", cell.get("request", "unset")))
    return str(cell) if cell is not None else STORAGE_EPHEMERAL


#: How an unset or null ``storage_class`` cell -- node-local storage -- is named.
STORAGE_EPHEMERAL = "ephemeral"


def _varies_alone(configurations: list[dict[str, Any]], factor: str) -> bool:
    """Whether two configurations differ in ``factor`` and agree on every other."""
    return any(
        first[factor] != second[factor]
        and all(first[other] == second[other] for other in first if other != factor)
        for first, second in itertools.combinations(configurations, 2)
    )


def _check_factor_attribution(experiment: dict[str, Any]) -> dict[str, str] | None:
    """Require every declared resource factor to vary on its own somewhere.

    ``system`` and ``concurrency`` are crossed with the resource sweep -- every
    system runs in every configuration, and every entry of ``workload.rounds``
    runs in every configuration -- so neither can move in lockstep with
    anything else. Only ``cpu``, ``memory`` and ``storage_class`` share the
    position-paired sweep of :func:`resolved_configurations`, so only they can
    be declared as separate factors while varying together, which leaves a
    difference between configurations attributable to neither.

    :param experiment: A loaded experiment.yml.
    :return: An error entry, or ``None`` when every declared factor is separable.
    :rtype: dict[str, str] | None
    """
    declared = [
        factor for factor in experiment.get("discriminates") or []
        if factor in _SWEPT_RESOURCES
    ]
    if len(declared) < 2:
        return None
    configurations = resolved_configurations(experiment)
    unattributable = sorted(
        factor for factor in declared
        if not _varies_alone(configurations, factor)
    )
    if not unattributable:
        return None
    listing = "\n".join(
        f"  {index + 1}. {_describe_configuration(configuration)}"
        for index, configuration in enumerate(configurations)
    )
    return {
        "stage": METHODOLOGY_STAGE, "kind": "factors_confounded",
        "message": (
            "M2.1: no effect can be attributed to "
            f"{' or '.join(unattributable)}. resources.cpu, resources.memory and "
            "resources.storage_class are paired by position, not crossed, so this "
            "specification resolves "
            f"to {len(configurations)} configuration(s):\n{listing}\n"
            f"No two of them differ in {' or '.join(unattributable)} alone, so a "
            "difference between them could equally be caused by the other "
            "resource. Either enumerate the cross yourself, repeating entries so "
            "that every combination appears: two levels of each resource need four "
            "entries in both lists, with one list alternating and the other "
            "changing every second entry, which resolves to the four "
            "configurations of a full factorial. Or sweep one resource in this "
            "experiment and the other in a follow-up."
        ),
    }


def _check_fresh_storage(experiment: dict[str, Any]) -> dict[str, str] | None:
    """Refuse reused volumes when the storage backend is the factor under test.

    Loading onto each backend is part of what a storage comparison measures.
    A reused volume skips loading and inherits loading times from whichever
    run filled it, so ``remove_existing: false`` would compare one backend's
    fresh load with another's inherited one.

    :param experiment: A loaded experiment.yml.
    :return: An error entry, or ``None``.
    :rtype: dict[str, str] | None
    """
    if "storage_class" not in (experiment.get("discriminates") or []):
        return None
    storage = (experiment.get("resources") or {}).get("storage") or {}
    if storage.get("remove_existing") is not False:
        return None
    return {
        "stage": METHODOLOGY_STAGE, "kind": "reused_storage",
        "message": (
            "storage_class is declared as a factor, but resources.storage."
            "remove_existing is false: a reused volume skips loading and inherits "
            "its loading times, so the backends would not be measured alike. "
            "Remove the field (it defaults to true) or set it to true."
        ),
    }


def _check_contract_shape(
    catalog: dict[str, Any], experiment: Any,
) -> list[dict[str, str]]:
    """Reject fields outside the schema embedded in the agent's catalog.

    Independent sections are checked in full rather than stopping at the first
    fault, so an author sees every structural problem in one verdict instead of
    discovering them one validation at a time.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param experiment: Loaded experiment.yml.
    :return: Every problem found, empty when the shape is legal.
    :rtype: list[dict[str, str]]
    """
    if not isinstance(catalog, dict):
        return [_error("catalog_invalid", "catalog must be an object")]
    schema = catalog.get("experiment_schema", {}).get("fields", {})
    locations = _schema_locations(catalog, experiment)
    # Every section check below indexes into the document, so a top level that
    # is not a well-formed object is reported alone rather than used.
    if top_level_error := _check_fields(experiment, schema, _ROOT_PATH, locations):
        return [top_level_error]

    errors = []
    for error in (
        _check_workload_shape(catalog, experiment, schema, locations),
        _check_systems_shape(experiment, schema, locations),
        *(_check_fields(experiment.get(section, {}),
                        schema[section]["fields"], section, locations)
          # observe: is only in the draft catalog; without it in the schema,
          # the top-level check above has already refused the section.
          for section in ("observe", "placement") if section in schema),
        _check_resources_shape(experiment, schema, locations),
    ):
        if error:
            errors.append(error)

    # The declared-factors rule counts systems, rounds and resource cells, so a
    # section that failed its shape check would make it count nonsense. Only ask
    # once the structure it reads is known to be sound.
    if not errors and (error := _check_declared_factors(experiment, schema)):
        errors.append(error)
    return errors




def count_runs(experiment: dict[str, Any]) -> int:
    """Count the benchmark runs an experiment expands to.

    Every system is crossed against every resource sweep cell to give one
    resolved configuration, and each configuration runs every entry of
    ``workload.rounds`` once per repetition.

    :param experiment: A loaded experiment.yml.
    :return: Total number of benchmark runs.
    :rtype: int
    """
    expansion = _expansion(experiment)
    return (expansion.systems * expansion.resource_cells
            * expansion.rounds * expansion.repetitions)


def _timeout_budget(
    catalog: dict[str, Any], experiment: dict[str, Any],
) -> dict[str, Any]:
    """Estimate the maximum time consumed by declared workload deadlines."""
    workload = experiment.get("workload") or {}
    params = workload.get("params") or {}
    workload_contract = (
        catalog.get("workloads", {}).get(workload.get("name"), {})
    )
    parameter_contract = workload_contract.get("params", {})

    timeout_contract = parameter_contract.get("timeout", {})
    query_timeout = params.get("timeout")
    if query_timeout is None and isinstance(timeout_contract, dict):
        query_timeout = timeout_contract.get("default")

    active_queries = params.get("active_queries")
    if isinstance(active_queries, list):
        query_count = len(active_queries)
    else:
        active_contract = parameter_contract.get("active_queries", {})
        query_count = active_contract.get("max") if isinstance(active_contract, dict) else None

    repeat_contract = parameter_contract.get("query_repeats", {})
    query_repeats = params.get("query_repeats")
    if query_repeats is None and isinstance(repeat_contract, dict):
        query_repeats = repeat_contract.get("default", 1)

    benchmark_minutes = None
    if all(isinstance(value, int) and not isinstance(value, bool) for value in (
        query_timeout, query_count, query_repeats,
    )):
        benchmark_minutes = round(
            count_runs(experiment) * query_count * query_repeats * query_timeout / 60,
            1,
        )

    loading_timeout = (experiment.get("loading") or {}).get("timeout_minutes")
    loading_minutes = None
    if isinstance(loading_timeout, int) and not isinstance(loading_timeout, bool):
        expansion = _expansion(experiment)
        loading_minutes = (
            expansion.systems * expansion.resource_cells
            * expansion.repetitions * loading_timeout
        )

    total_minutes = None
    if benchmark_minutes is not None:
        total_minutes = benchmark_minutes + (loading_minutes or 0)
    return {
        "query_timeout_budget_min": benchmark_minutes,
        "loading_timeout_budget_min": loading_minutes,
        "declared_timeout_budget_min": total_minutes,
        "basis": (
            "Conservative deadline budget, not a runtime prediction: benchmark "
            "phases are sequential, parallel streams within one phase overlap, "
            "and most queries should finish before their timeout."
        ),
    }


def _check_falsifiable_claim(experiment: dict[str, Any]) -> dict[str, str] | None:
    """Refuse a hypothesis no measurement could contradict (handbook M1.1).

    Decidable only in the crude sense the handbook describes: whether the claim
    names any outcome at all. A hypothesis built purely from adequacy language
    is confirmed by every possible run, which makes the experiment unable to
    fail rather than merely likely to succeed.

    :param experiment: Loaded experiment.yml.
    :return: An error object, or ``None`` when the claim names an outcome.
    :rtype: dict[str, str] | None
    """
    hypothesis = experiment.get("hypothesis")
    if not isinstance(hypothesis, str) or not hypothesis.strip():
        return None
    text = hypothesis.lower()
    if any(character.isdigit() for character in text):
        return None
    if any(marker in text for marker in _COMPARATIVE_MARKERS):
        return None
    if not any(stem in text for stem in _ADEQUACY_STEMS):
        return None
    return {
        "stage": METHODOLOGY_STAGE, "kind": "unfalsifiable_hypothesis",
        "message": (
            "M1.1: the hypothesis states adequacy rather than an outcome a "
            "measurement could contradict, so every possible run confirms it. "
            "Say which quantity moves in which direction, or against which "
            "threshold it is judged, so that some result would refute it"
        ),
    }


def _check_fixed_envelope(experiment: dict[str, Any]) -> dict[str, str] | None:
    """Refuse an elastic resource envelope in a comparison (handbook M2.3).

    When the guaranteed allocation is below the permitted maximum, the share an
    arm actually receives depends on what else runs on the machine, so the
    envelope becomes an uncontrolled factor varying exactly where the comparison
    is made.

    :param experiment: Loaded experiment.yml.
    :return: An error object, or ``None`` when every cell is fixed.
    :rtype: dict[str, str] | None
    """
    resources = experiment.get("resources")
    if not isinstance(resources, dict):
        return None
    for name in ("cpu", "memory"):
        cells = resources.get(name)
        for cell in (cells if isinstance(cells, list) else [cells]):
            if not isinstance(cell, dict):
                continue
            request, limit = cell.get("request"), cell.get("limit")
            if request is None or limit is None or str(request) == str(limit):
                continue
            return {
                "stage": METHODOLOGY_STAGE, "kind": "elastic_envelope",
                "message": (
                    f"M2.3: resources.{name} guarantees {request} but permits "
                    f"{limit}, so each arm receives whatever the node happens to "
                    "have free and the envelope varies where the comparison is "
                    "made. Set request and limit to the same value"
                ),
            }
    return None


def _check_repetitions(
    catalog: dict[str, Any],
    experiment: dict[str, Any],
) -> dict[str, str] | None:
    """Refuse a comparison that repeats too few times to support a conclusion.

    The threshold is read from the workload's own ``minimum_for_conclusions``
    field rather than hardcoded, so the catalog stays the single source of truth
    and a workload that needs a different number can say so. Applied only when
    the experiment actually compares something -- systems, resource cells, or
    concurrency levels -- since a single-cell smoke test claims nothing that
    variance could undermine.

    This check lives here rather than in :mod:`bexhoma.spec` on purpose: it is a
    methodological rule for agent-designed experiments, and adding it to the
    shared validator would change what Patrick's command-line tool accepts.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param experiment: Loaded experiment.yml.
    :return: An error object, or ``None`` when the experiment is acceptable.
    :rtype: dict[str, str] | None
    """
    workload = experiment.get("workload") or {}
    declared = (
        catalog.get("workloads", {})
        .get(workload.get("name"), {})
        .get("repetitions", {})
    )
    minimum = declared.get("minimum_for_conclusions") if isinstance(declared, dict) else None
    # A workload that names no minimum is still bound by M5.1: two runs are the
    # fewest from which any spread can be estimated at all.
    source = (
        f"'{workload.get('name')}' declares minimum_for_conclusions={minimum}"
        if minimum else
        f"this agent's policy requires at least {_SPREAD_FLOOR} repetitions, "
        "the fewest from which any spread can be estimated"
    )
    minimum = minimum or _SPREAD_FLOOR

    expansion = _expansion(experiment)
    compares = (expansion.systems > 1 or expansion.resource_cells > 1
                or expansion.rounds > 1)
    repetitions = expansion.repetitions
    if not compares or repetitions >= minimum:
        return None

    return {
        "stage": METHODOLOGY_STAGE, "kind": "too_few_repetitions",
        "message": (
            f"M5.1: workload.repetitions={repetitions} but this experiment "
            f"compares several configurations, and {source}: with fewer "
            "repetitions a difference between them cannot be told apart from "
            f"run-to-run variance. Raise repetitions to at least {minimum}"
        ),
    }


def _format_cpu(cores: float) -> str:
    """Format a CPU requirement in whole or fractional cores."""
    return f"{cores:g} cores"


def _format_memory(num_bytes: int) -> str:
    """Format a byte requirement as GiB when it divides evenly."""
    if num_bytes % _GIBIBYTE_BYTES == 0:
        return f"{num_bytes // _GIBIBYTE_BYTES}Gi"
    return f"{num_bytes} bytes"


def _maximum_sut_limit(
    experiment: dict[str, Any],
    resource: str,
) -> float | int:
    """Return the largest SUT limit declared for one resource."""
    resources = experiment.get("resources") or {}
    declared = resources.get(resource, {})
    cells = declared if isinstance(declared, list) else [declared]
    parser = (
        spec.parse_cpu_quantity
        if resource == "cpu"
        else spec.parse_memory_quantity
    )
    limits = [
        parser(cell["limit"])
        for cell in cells
        if isinstance(cell, dict) and cell.get("limit") is not None
    ]
    if not limits:
        return 0
    return max(limits)


def _check_placement_free_capacity(
    environment: dict[str, Any],
    experiment: dict[str, Any],
) -> dict[str, str] | None:
    """Refuse a node pin when the environment records no free capacity for it.

    A descriptor collected without permission to list Pods cluster-wide leaves
    every node's ``free`` empty, and the remaining figures describe how large a
    machine is rather than how much of it another tenant has already taken.
    Pinning against those figures passes validation and then waits for a Pod
    that the scheduler will never place, so a pin is only accepted where the
    free capacity behind it is actually known.

    :param environment: Loaded ``environment.yml``.
    :param experiment: Loaded experiment specification.
    :return: An environment-stage error, or ``None`` when no pin lacks data.
    :rtype: dict[str, str] | None
    """
    placement = experiment.get("placement") or {}
    pinned = {
        component: node for component, node in placement.items()
        if isinstance(node, str) and node
    }
    if not pinned:
        return None

    nodes = {node["name"]: node for node in environment.get("nodes", [])}
    blind = sorted(
        f"placement.{component}='{node}'" for component, node in pinned.items()
        # An absent node is the shared environment validator's error to report.
        if node in nodes and not (nodes[node].get("free") or {})
    )
    if not blind:
        return None
    return _error("pin_without_free_capacity",
        f"{', '.join(blind)} pins work to a named node, but environment.yml "
        "records no free capacity for it, only its total size. Whether the "
        "node has room right now is therefore unknown, and a pin that does "
        "not fit waits forever instead of failing. Remove the pin and let the "
        "scheduler place the work, or supply an environment descriptor whose "
        "nodes carry free capacity",
        ENVIRONMENT_STAGE,
    )


def _check_component_placement(
    catalog: dict[str, Any],
    environment: dict[str, Any],
    experiment: dict[str, Any],
) -> dict[str, str] | None:
    """Check peak co-located SUT and benchmarker limits against pinned nodes.

    Kubernetes schedules Pods from their requests, but that alone permits a
    node whose declared limits add up beyond its allocatable capacity. This
    agent-only preflight check deliberately uses limits so a valid design has a
    safe peak envelope rather than merely being schedulable.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param environment: Loaded ``environment.yml``.
    :param experiment: Loaded experiment specification.
    :return: An environment-stage error, or ``None`` when pinned components fit.
    :rtype: dict[str, str] | None
    """
    workload = experiment.get("workload") or {}
    components = (
        catalog.get("workloads", {})
        .get(workload.get("name"), {})
        .get("component_resources", {})
    )
    benchmarker = (
        components.get("benchmarker")
        if isinstance(components, dict)
        else None
    )
    if not isinstance(benchmarker, dict):
        return None

    placement = experiment.get("placement") or {}
    benchmarker_node = placement.get("benchmarking")
    if benchmarker_node is None:
        # Without pinning, Kubernetes may distribute these Pods across nodes;
        # summing them against one arbitrary node would reject legal designs.
        return None

    nodes = {node["name"]: node for node in environment.get("nodes", [])}
    node = nodes.get(benchmarker_node)
    if node is None:
        # The shared environment validator reports absent placement nodes.
        return None

    per_pod = benchmarker.get("per_pod_limit") or {}
    replicas = benchmarker.get("replicas") or {}
    try:
        per_stream = int(replicas["per_concurrent_stream"])
        per_pod_cpu = spec.parse_cpu_quantity(per_pod["cpu"])
        per_pod_memory = spec.parse_memory_quantity(per_pod["memory"])
        if per_stream < 1:
            raise ValueError("per_concurrent_stream must be at least 1")
    except (KeyError, spec.SpecError, TypeError, ValueError) as error:
        return _error("invalid_component_resources",
            "workloads."
            f"{workload.get('name')}.component_resources.benchmarker is "
            f"invalid: {error}"
        )
    peak_clients = max(workload.get("rounds") or _DEFAULT_ROUNDS)
    benchmarker_pods = per_stream * peak_clients
    requirements: dict[str, float | int] = {
        "cpu": per_pod_cpu * benchmarker_pods,
        "memory": per_pod_memory * benchmarker_pods,
    }
    descriptions = f"{benchmarker_pods} benchmarker pod(s) (round {peak_clients})"
    if placement.get("sut") == benchmarker_node:
        requirements["cpu"] += float(_maximum_sut_limit(experiment, "cpu"))
        requirements["memory"] += int(_maximum_sut_limit(experiment, "memory"))
        descriptions = f"one active SUT pod and {descriptions}"

    allocatable = node.get("allocatable") or {}
    for resource, parser, formatter in (
        ("cpu", spec.parse_cpu_quantity, _format_cpu),
        ("memory", spec.parse_memory_quantity, _format_memory),
    ):
        available = allocatable.get(resource)
        if available is None:
            continue
        available_parsed = parser(available)
        required = requirements[resource]
        if required > available_parsed:
            return _error("pins_exceed_node",
                f"placement pins {descriptions} to node '{benchmarker_node}'; "
                f"their declared peak {resource} limits require "
                f"{formatter(required)}, exceeding allocatable "
                f"{formatter(available_parsed)}. Lower workload.rounds or use "
                "a separate/larger benchmarking node",
                ENVIRONMENT_STAGE,
            )
    return None


def _design_warnings(
    experiment: dict[str, Any], catalog: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Name design risks that leave a specification valid.

    :param experiment: A loaded experiment.yml.
    :type experiment: dict[str, Any]
    :param catalog: Loaded ``contract_catalog.yml``; the warnings that read
        knob metadata are skipped without it.
    :type catalog: dict[str, Any] | None
    :return: Warnings in the shape of errors; empty when none apply.
    :rtype: list[dict[str, str]]
    """
    warnings = _storage_placement_warnings(experiment)
    if isinstance(catalog, dict):
        warnings += _resource_scaling_warnings(catalog, experiment)
        warnings += _memory_budget_warnings(catalog, experiment)
    workload = experiment.get("workload")
    if not isinstance(workload, dict) or workload.get("name") != _SPLIT_WORK_WORKLOAD:
        return warnings
    return warnings + _split_work_warnings(experiment, workload)


def _storage_placement_warnings(experiment: dict[str, Any]) -> list[dict[str, str]]:
    """Warn when a storage comparison leaves the SUT node to the scheduler.

    Network storage does not depend on the node, but an ephemeral cell uses the
    scheduled node's own disk, and CPU and memory bandwidth differ by node too,
    so unpinned cells may differ by node as well as by backend.
    """
    if "storage_class" not in (experiment.get("discriminates") or []):
        return []
    placement = experiment.get("placement")
    if isinstance(placement, dict) and placement.get("sut"):
        return []
    return [{
        "stage": METHODOLOGY_STAGE, "kind": "storage_placement",
        "message": (
            "storage_class is declared as a factor, but placement.sut is unset, "
            "so the configurations may run on different nodes and differ in more "
            "than their storage backend. Pin the SUT to one node. This is a "
            "warning; the specification remains valid."
        ),
    }]


def _bounding_knobs(
    catalog: dict[str, Any], system_spec: dict[str, Any], resource: str,
) -> tuple[list[str], list[str]]:
    """Describe how one system sets the knobs that bound ``resource``.

    A knob bounds a resource when its catalog entry says ``bounds: <resource>``
    (``catalog_concepts.knob_bounds``). Its value comes, in order of
    precedence, from the system's ``override:``, the profile's ``derive:`` or
    ``knobs:``, or the shipped template's default.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param system_spec: One entry of the specification's ``systems:``.
    :param resource: ``cpu`` or ``memory``.
    :return: The knobs whose value follows the resource's limit, and a
        description of every other bounding knob's value and its source.
    :rtype: tuple[list[str], list[str]]
    :raises spec.SpecError: When the system or its profile does not exist.
    """
    limit_input = _BOUND_LIMIT_INPUTS[resource]
    definition = spec.resolve_system_definition(catalog, system_spec["name"])
    profile_name = system_spec.get("profile")
    profile = spec.resolve_profile(catalog, system_spec["name"], profile_name) if profile_name else {}
    override = system_spec.get("override") or {}
    following, others = [], []
    for knob, meta in (definition.get("knobs") or {}).items():
        if not isinstance(meta, dict) or meta.get("bounds") != resource:
            continue
        derived = (profile.get("derive") or {}).get(knob)
        if knob in override:
            others.append(f"{knob} {override[knob]} (override)")
        elif derived is not None and re.search(rf"\b{limit_input}\b", str(derived)):
            following.append(knob)
        elif derived is not None:
            others.append(f"{knob} = {derived} (derive)")
        elif knob in (profile.get("knobs") or {}):
            others.append(f"{knob} {profile['knobs'][knob]} (profile)")
        else:
            others.append(f"{knob} {meta.get('default', 'unset')} (template default)")
    return following, others


def _resource_scaling_warnings(
    catalog: dict[str, Any], experiment: dict[str, Any],
) -> list[dict[str, str]]:
    """Warn when a varied resource reaches the knobs of some systems only.

    Comparable tuning effort (handbook M2.4) covers how each system's settings
    respond to a resource that is a factor: a knob that follows the resource's
    limit in one system while the corresponding knobs of another stay fixed
    gives the added resource to one side's settings only, so the measured
    effect of that resource includes the difference in tuning.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param experiment: A loaded experiment.yml.
    :return: One warning per varied resource the systems treat differently.
    :rtype: list[dict[str, str]]
    """
    systems = [entry for entry in experiment.get("systems") or []
               if isinstance(entry, dict) and entry.get("name")]
    if len(systems) < 2:
        return []
    configurations = resolved_configurations(experiment)
    warnings = []
    for resource, limit_input in _BOUND_LIMIT_INPUTS.items():
        levels = list(dict.fromkeys(_cell_label(cell.get(resource)) for cell in configurations))
        if len(levels) < 2:
            continue
        try:
            treatments = [_bounding_knobs(catalog, entry, resource) for entry in systems]
        except (spec.SpecError, KeyError, TypeError):
            return warnings
        # all, some or none of a system's bounding knobs follow the limit
        if len({(bool(following), bool(others)) for following, others in treatments}) < 2:
            continue
        described = []
        for entry, (following, others) in zip(systems, treatments):
            verb = "follows" if len(following) == 1 else "follow"
            parts = [f"{', '.join(following)} {verb} {limit_input}"] if following else []
            parts += [", ".join(others)] if others else []
            described.append(f"{entry['name']}: {'; '.join(parts) or 'no bounding knobs'}")
        warnings.append({
            "stage": METHODOLOGY_STAGE, "kind": "resource_scaling_parity",
            "message": (
                f"{resource} varies across configurations ({', '.join(levels)}), but the "
                f"knobs that bound {resource} do not follow its limit alike in every system. "
                f"{'. '.join(described)}. The added {resource} reaches the systems' settings "
                "unequally, so a measured effect of it includes this difference "
                "in tuning (handbook M2.4). An override: is one value for every level and "
                "cannot follow the limit; use a profile whose derive: lets the bounding "
                "knobs of every system follow it, or state the difference as part of what "
                "is compared. This is a warning; the specification remains valid."
            ),
        })
    return warnings


def _budget_value(node: ast.AST, names: dict[str, float]) -> float:
    """Evaluate one node of a whitelisted ``memory_budget`` formula.

    A dotted knob name such as ``duckdb.max_memory`` parses as an attribute
    access and is looked up whole.

    :param node: AST node of the formula.
    :param names: Values of the knobs and terms in scope.
    :return: The node's value.
    :rtype: float
    :raises ValueError: On a construct outside the whitelist or an unknown name.
    """
    if isinstance(node, ast.BinOp) and type(node.op) in _BUDGET_BINARY_OPS:
        return _BUDGET_BINARY_OPS[type(node.op)](
            _budget_value(node.left, names), _budget_value(node.right, names))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_budget_value(node.operand, names)
    if (isinstance(node, ast.Constant) and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)):
        return node.value
    if isinstance(node, (ast.Name, ast.Attribute)):
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if isinstance(node, ast.Name):
            name = ".".join([node.id, *reversed(parts)])
            if name not in names:
                raise ValueError(f"no value for '{name}'")
            return names[name]
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _BUDGET_FUNCTIONS and node.args and not node.keywords):
        return _BUDGET_FUNCTIONS[node.func.id](*(_budget_value(arg, names) for arg in node.args))
    raise ValueError(f"unsupported construct {ast.dump(node)}")


def _evaluate_budget(formula: str, names: dict[str, float]) -> float:
    """Evaluate a ``memory_budget`` formula over knob and term values."""
    try:
        tree = ast.parse(formula, mode="eval")
    except SyntaxError as error:
        raise ValueError(f"unparsable formula {formula!r}") from error
    return _budget_value(tree.body, names)


def knob_number(value: Any, knob_type: str | None, memory_units: list[str]) -> float | None:
    """Turn a knob value into a number: bytes for a memory knob, else the value.

    :return: The number, or ``None`` when the value is not numeric.
    :raises ValueError: When a memory value has no unit to convert it by.
    """
    if isinstance(value, bool):
        return None
    if knob_type != "memory":
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    text = str(value).strip()
    for unit in sorted(memory_units, key=len, reverse=True):
        number = text[: -len(unit)]
        if text.endswith(unit) and unit in _SYSTEM_MEMORY_UNITS and number.isdigit():
            return float(number) * _SYSTEM_MEMORY_UNITS[unit]
    if text.isdigit():
        raise ValueError(f"memory value {value!r} has no unit")
    try:
        return float(spec.parse_memory_quantity(text))
    except spec.SpecError as error:
        raise ValueError(str(error)) from error


def _memory_budgets(
    catalog: dict[str, Any], experiment: dict[str, Any],
) -> list[dict[str, Any]]:
    """Evaluate every system's catalog ``memory_budget`` in every configuration.

    The formula sees the knob values each configuration resolves to -- profile,
    ``derive:`` and ``override:`` applied, every other knob at its catalog
    default -- plus ``S``, the largest ``workload.rounds`` entry, and ``H``,
    the workload's ``resource_profile.plan_memory_nodes``. ``terms:`` are
    evaluated first, in order, and may be used by later terms and the formula.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param experiment: A loaded experiment.yml.
    :return: One entry per system and configuration, ``{"label", "worst_case",
        "limit", "reason"}``; ``worst_case`` is ``None`` with a ``reason`` when
        the budget cannot be evaluated. Empty when no system has a budget or the
        specification does not resolve.
    :rtype: list[dict[str, Any]]
    """
    workload = experiment.get("workload") or {}
    rounds = [entry for entry in workload.get("rounds") or _DEFAULT_ROUNDS
              if isinstance(entry, int) and not isinstance(entry, bool)]
    profile = (catalog.get("workloads", {}).get(workload.get("name")) or {}).get("resource_profile") or {}
    plan_nodes = profile.get("plan_memory_nodes")
    try:
        cells = spec_argv.resolve_resource_cells(catalog, experiment)
        configurations = resolved_configurations(experiment)
    except (spec.SpecError, KeyError, TypeError, ValueError, IndexError):
        return []
    budgets = []
    for position, (system_spec, resolved, _) in enumerate(cells):
        definition = spec.resolve_system_definition(catalog, system_spec["name"])
        budget = definition.get("memory_budget") or {}
        configuration = configurations[position % len(configurations)]
        entry = {
            "label": f"{system_spec['name']} {_describe_configuration(configuration)}",
            "worst_case": None, "limit": None, "reason": None,
        }
        try:
            entry["limit"] = spec.parse_memory_quantity((configuration.get("memory") or {}).get("limit"))
        except (spec.SpecError, TypeError):
            entry["limit"] = None
        if not budget.get("worst_case"):
            entry["reason"] = "the catalog gives this system no memory_budget.worst_case"
        elif not rounds or plan_nodes is None:
            entry["reason"] = "the workload has no resource_profile.plan_memory_nodes"
        else:
            try:
                names = {"S": float(max(rounds)), "H": float(plan_nodes)}
                units = definition.get("memory_units") or []
                for knob, meta in (definition.get("knobs") or {}).items():
                    meta = meta if isinstance(meta, dict) else {}
                    value = resolved.knobs[knob].value if knob in resolved.knobs else meta.get("default")
                    if (number := knob_number(value, meta.get("type"), units)) is not None:
                        names[knob] = number
                for term, formula in (budget.get("terms") or {}).items():
                    names[term] = _evaluate_budget(str(formula), names)
                entry["worst_case"] = _evaluate_budget(str(budget["worst_case"]), names)
            except (ValueError, ZeroDivisionError) as error:
                entry["reason"] = f"memory_budget could not be evaluated: {error}"
        budgets.append(entry)
    if all(entry["reason"] == "the catalog gives this system no memory_budget.worst_case"
           for entry in budgets):
        return []
    return budgets


def _describe_budget(entry: dict[str, Any]) -> str:
    """Render one evaluated budget as ``label: 100 GiB of 64 GiB``."""
    if entry["worst_case"] is None:
        return f"{entry['label']}: not estimated ({entry['reason']})"
    text = f"{entry['label']}: {round(entry['worst_case'] / _GIBIBYTE_BYTES, 1):g} GiB"
    if entry["limit"]:
        text += f" of {round(entry['limit'] / _GIBIBYTE_BYTES, 1):g} GiB"
    return text


def _memory_budget_warnings(
    catalog: dict[str, Any], experiment: dict[str, Any],
) -> list[dict[str, str]]:
    """Warn when a system's worst-case memory exceeds its configuration's limit.

    Every system's figure is listed, not only the one above the limit, so a
    remedy is weighed against all of them: re-tuning one system to fit is
    tuning effort (handbook M2.4).

    :param catalog: Loaded ``contract_catalog.yml``.
    :param experiment: A loaded experiment.yml.
    :return: One warning, or none when every estimate fits.
    :rtype: list[dict[str, str]]
    """
    budgets = _memory_budgets(catalog, experiment)
    if not any(entry["worst_case"] is not None and entry["limit"]
               and entry["worst_case"] > entry["limit"] for entry in budgets):
        return []
    return [{
        "stage": METHODOLOGY_STAGE, "kind": "memory_budget",
        "message": (
            "the catalog's worst-case memory estimate exceeds the memory limit, "
            "and a peak above the limit OOMKills the SUT. "
            f"{'; '.join(_describe_budget(entry) for entry in budgets)}. The "
            "estimate is an upper bound, not a prediction: every sort or hash "
            "node of every connection and worker at its cap at once. Lower the "
            "largest round or the memory knobs, or raise the limit. Re-tuning one "
            "system to fit is tuning effort (handbook M2.4): change only the "
            "setting at fault and state it. This is a warning; the specification "
            "remains valid."
        ),
    }]


def _split_work_warnings(
    experiment: dict[str, Any], workload: dict[str, Any],
) -> list[dict[str, str]]:
    """Warn when a split-work round may end with pods finishing at different times."""
    params = workload.get("params")
    if isinstance(params, dict) and params.get("max_execution_time"):
        return []
    benchmarking = experiment.get("benchmarking")
    pods = (benchmarking.get("pods", _DEFAULT_BENCHMARKING_PODS)
            if isinstance(benchmarking, dict) else _DEFAULT_BENCHMARKING_PODS)
    rounds = [
        entry for entry in workload.get("rounds") or _DEFAULT_ROUNDS
        if isinstance(entry, int) and not isinstance(entry, bool)
    ]
    if not isinstance(pods, int) or not rounds or pods * max(rounds) <= 1:
        return []
    return [{
        "stage": METHODOLOGY_STAGE, "kind": "split_work",
        "message": (
            f"a round reaches {pods * max(rounds)} benchmarker pods and "
            "workload.params.max_execution_time is unset, so each pod receives a "
            "finite share of the operations and may finish at a different time. "
            "Summed pod rates may therefore misrepresent whole-round throughput, "
            "and the interpretation withholds throughput claims where pod "
            "durations differ materially. "
            "For sustained-throughput measurements, use max_execution_time with "
            "enough operations (operations_scale) to keep every pod active. This "
            "is a warning; the specification remains valid."
        ),
    }]


def _knob_source(knob: str, profile: dict[str, Any], override: dict[str, Any],
                 meta: dict[str, Any]) -> str:
    """Name where a system's value of ``knob`` comes from.

    In order of precedence: the system's ``override:``, the profile's
    ``derive:`` (with its formula) or ``knobs:``, else the catalog's
    ``default:``, else the shipped template's own value.
    """
    derived = (profile.get("derive") or {}).get(knob)
    if knob in override:
        return "override"
    if derived is not None:
        return f"derive: {derived}"
    if knob in (profile.get("knobs") or {}):
        return "profile"
    return "default" if "default" in meta else "template"


def _setting_text(value: Any) -> str:
    """Render a knob value as the YAML a specification would write it in."""
    return str(value).lower() if isinstance(value, bool) else str(value)


def _effective_settings(
    catalog: dict[str, Any], system_spec: dict[str, Any], cells: list[Any],
) -> dict[str, tuple[tuple[str, ...], str]]:
    """Every settable knob of one system: its value per configuration, described.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param system_spec: One entry of the specification's ``systems:``.
    :param cells: The system's resolved configurations, in order.
    :return: ``{knob: (values per configuration, "value (source)")}``; a knob
        marked ``fixed:`` is not a setting and is left out.
    :rtype: dict[str, tuple[tuple[str, ...], str]]
    """
    definition = spec.resolve_system_definition(catalog, system_spec["name"])
    profile_name = system_spec.get("profile")
    profile = spec.resolve_profile(catalog, system_spec["name"], profile_name) if profile_name else {}
    override = system_spec.get("override") or {}
    settings = {}
    for knob, meta in (definition.get("knobs") or {}).items():
        meta = meta if isinstance(meta, dict) else {}
        if meta.get("fixed"):
            continue
        values = tuple(
            _setting_text(resolved.knobs[knob].value if knob in resolved.knobs
                          else meta.get("default", "template value"))
            for resolved in cells)
        shown = " / ".join(values) if len(set(values)) > 1 else values[0]
        settings[knob] = (values, f"{shown} ({_knob_source(knob, profile, override, meta)})")
    return settings


def tuning_differences(catalog: dict[str, Any], experiment: dict[str, Any]) -> list[dict[str, str]]:
    """List the settings whose effective value differs between the compared systems.

    The disclosure half of comparable tuning effort (handbook M2.4): one row
    per knob that has a different value in some system, or that only some
    systems have, with each value's source -- ``override``, ``derive: <formula>``,
    ``profile``, ``default`` (the catalog's) or ``template`` (the shipped
    template's own value). A resource sweep shows one value per configuration,
    in order, separated by ``/``.

    :param catalog: Loaded ``contract_catalog.yml``.
    :param experiment: A loaded experiment.yml.
    :return: ``{"setting": knob, <system>: text, ...}`` rows; ``"—"`` marks a
        system without that knob. Empty when fewer than two systems are compared.
    :rtype: list[dict[str, str]]
    :raises spec.SpecError: When a system or its profile does not resolve.
    """
    systems = [entry for entry in experiment.get("systems") or []
               if isinstance(entry, dict) and entry.get("name")]
    if len(systems) < 2:
        return []
    names = [entry["name"] for entry in systems]
    labels = [name if names.count(name) == 1 else f"{name} #{names[:index + 1].count(name)}"
              for index, name in enumerate(names)]
    cells = spec_argv.resolve_resource_cells(catalog, experiment)
    settings = [
        _effective_settings(catalog, entry, [resolved for owner, resolved, _ in cells if owner is entry])
        for entry in systems
    ]
    knobs = list(dict.fromkeys(knob for system in settings for knob in system))
    rows = []
    for knob in knobs:
        if len({system[knob][0] if knob in system else None for system in settings}) < 2:
            continue
        row = {"setting": knob}
        row.update({label: system[knob][1] if knob in system else "—"
                    for label, system in zip(labels, settings)})
        rows.append(row)
    return rows


def describe_tuning_differences(experiment_path: str, catalog_path: str) -> list[str] | None:
    """Render :func:`tuning_differences` of a stored specification as a Markdown table.

    :param experiment_path: Path to an experiment.yml.
    :param catalog_path: Path to the ``contract_catalog.yml`` it was validated against.
    :return: The table's lines, a sentence when no setting differs, or ``None``
        when the files are missing, fewer than two systems are compared, or the
        specification does not resolve.
    :rtype: list[str] | None
    """
    try:
        experiment = spec.load_experiment(experiment_path)
        catalog = spec.load_catalog(catalog_path)
        if len([entry for entry in experiment.get("systems") or []
                if isinstance(entry, dict) and entry.get("name")]) < 2:
            return None
        rows = tuning_differences(catalog, experiment)
    except (OSError, yaml.YAMLError, spec.SpecError, KeyError, TypeError, ValueError):
        return None
    if not rows:
        return ["No setting differs between the systems."]
    columns = list(rows[0])
    lines = ["| " + " | ".join(["Setting"] + columns[1:]) + " |",
             "|" + "---|" * len(columns)]
    for row in rows:
        cells = [f"`{row['setting']}`"] + [row[column].replace("|", "\\|") for column in columns[1:]]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def _verdict(
    errors: list[dict[str, str]],
    environment_checked: bool,
    experiment: dict[str, Any] | None = None,
    catalog: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble the verdict object the agent receives.

    :param errors: Problems found, empty when the specification is valid.
    :param environment_checked: Whether the cluster-fit checks actually ran.
    :param experiment: Loaded experiment.yml, or ``None`` when it did not parse.
    :return: The verdict.
    :rtype: dict[str, Any]
    """
    estimate = {
        "runs": count_runs(experiment) if isinstance(experiment, dict) else None,
        "duration_min": None,
        # What the resource lists resolve to, reported on every verdict. The two
        # lists pair by position rather than crossing, so an author who believes
        # otherwise has no other way to notice that the four configurations they
        # intended became two.
        "configurations": (
            [_describe_configuration(configuration)
             for configuration in resolved_configurations(experiment)]
            if isinstance(experiment, dict) else None
        ),
    }
    if isinstance(experiment, dict) and isinstance(catalog, dict):
        estimate.update(_timeout_budget(catalog, experiment))
        # Every system's figure, whether or not one exceeds its limit, so no
        # system is checked alone.
        if budgets := _memory_budgets(catalog, experiment):
            estimate["memory_worst_case"] = [_describe_budget(entry) for entry in budgets]
    verdict = {
        "valid": not errors,
        "errors": errors,
        # An unchecked environment means placement and resource ceilings were
        # never verified, so "valid" is weaker than it looks -- say so rather
        # than let the agent read it as a full pass.
        "environment_checked": environment_checked,
        "estimate": estimate,
    }
    if isinstance(experiment, dict) and isinstance(catalog, dict):
        # Disclosure of comparable tuning effort (handbook M2.4): what differs
        # between the systems compared, and where each value comes from.
        try:
            if len([entry for entry in experiment.get("systems") or []
                    if isinstance(entry, dict) and entry.get("name")]) > 1:
                verdict["tuning_differences"] = tuning_differences(catalog, experiment)
        except (spec.SpecError, KeyError, TypeError, ValueError):
            pass
    if warnings := (_design_warnings(experiment, catalog) if isinstance(experiment, dict) else []):
        verdict["warnings"] = warnings
    return verdict


def _check_storage_class(
    environment: dict[str, Any], experiment: dict[str, Any],
) -> dict[str, str] | None:
    """Name the usable storage classes when the spec asks for another.

    The cluster may list classes bexhoma cannot use, so only those
    ``environment.yml`` marks usable count (:func:`spec.usable_storage_classes`).
    Quoting them back saves the author guessing at a closed list.

    :param environment: The cluster descriptor.
    :param experiment: The specification being validated.
    :return: An error entry, or ``None`` when the requested class is usable.
    :rtype: dict[str, str] | None
    """
    try:
        cells = spec.storage_class_cells(experiment.get("resources") or {})
    except spec.SpecError:
        return None
    available = spec.usable_storage_classes(environment)
    unusable = [cell for cell in cells if cell is not None and cell not in available]
    if not unusable:
        return None
    requested = unusable[0]
    return {
        "stage": ENVIRONMENT_STAGE, "kind": "storage_class_unusable",
        "message": (
            f"resources.storage_class {requested!r} is not usable on this cluster; "
            f"usable: {', '.join(available) or 'none'}. Omit the field (or use a "
            "null entry) to take node-local storage instead, which every profile "
            "that lists null among its allowed classes permits."
        ),
    }


def _parse_error_message(error: OSError | yaml.YAMLError) -> str:
    """Describe an unreadable file, quoting the YAML line the parser stopped on.

    The parser names only a line and a column; a model handed that alone
    repaired a different line three times. A plain scalar that contains ``": "``
    is the usual cause, so that error also says how to write one.

    :param error: The error from loading the experiment or the catalog.
    :return: The message for the verdict.
    :rtype: str
    """
    message = str(error)
    mark = getattr(error, "problem_mark", None)
    if mark is None or not mark.name or not os.path.isfile(mark.name):
        return message
    try:
        with open(mark.name, encoding="utf-8") as source:
            lines = source.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return message
    if 0 <= mark.line < len(lines):
        message += f"\nthe line: {lines[mark.line]}"
    if getattr(error, "problem", None) == "mapping values are not allowed here":
        message += ("\nA value that contains ': ' must be quoted, for example "
                    "title: \"A vs B: what differs\".")
    return message


def _storage_requirement_hint(
    catalog: dict[str, Any], experiment: dict[str, Any], environment_path: str | None,
) -> str | None:
    """Say which of a profile's required storage classes this cluster offers.

    The catalog names classes generically, and a cluster need not have a class
    of that name: ``analytical-ssd`` allows ``ssd`` or node-local, and a cluster
    whose SSD class is called ``nvme`` offers only node-local. The refusal
    alone sent one model to ``ssd``, which the next check refused as unusable.

    :param catalog: The parsed catalog.
    :param experiment: The specification being validated.
    :param environment_path: Path to ``environment.yml``, if any.
    :return: One sentence per answer, naming the systems it holds for, or
        ``None`` without an environment or without such a profile.
    :rtype: str | None
    """
    if not environment_path or not os.path.isfile(environment_path):
        return None
    try:
        usable = spec.usable_storage_classes(spec.load_environment(environment_path))
    except (OSError, yaml.YAMLError, spec.SpecError):
        return None
    # Systems that get the same answer share one sentence.
    hints: dict[str, list[str]] = {}
    for entry in experiment.get("systems") or []:
        if not isinstance(entry, dict) or not entry.get("name") or not entry.get("profile"):
            continue
        try:
            definition = spec.resolve_system_definition(catalog, entry["name"])
            profile = spec._resolve_profile(catalog, definition, entry["profile"])
        except (spec.SpecError, KeyError, TypeError):
            continue
        required = (profile.get("requires") or {}).get("storage_class", ...)
        if required is ...:
            continue
        allowed = required if isinstance(required, list) else [required]
        named = [name for name in allowed if name is not None and name in usable]
        options = [f"storage_class: {name}" for name in named]
        if None in allowed:
            options.append("no resources.storage_class at all (node-local storage)")
        if options:
            answer = "can take only " + " or ".join(options) + "."
        else:
            answer = (f"cannot run: none of its storage classes is usable "
                      f"(usable: {', '.join(usable) or 'none'}); choose another profile.")
        hints.setdefault(f"profile '{entry['profile']}' {answer}", []).append(entry["name"])
    return " ".join(
        f"On this cluster, {', '.join(systems)} with {answer}" for answer, systems in hints.items()
    ) or None


def validate_spec(
    experiment_path: str,
    catalog_path: str,
    environment_path: str | None = None,
    cluster_config_path: str | None = None,
) -> dict[str, Any]:
    """Dry-run validate an experiment.yml and report the result as a verdict.

    :param experiment_path: Path to the experiment YAML file to check.
    :param catalog_path: Path to ``contract_catalog.yml``.
    :param environment_path: Path to ``environment.yml``; when ``None`` or
        missing, the placement and resource-ceiling checks are skipped and the
        verdict says so.
    :param cluster_config_path: Path to ``cluster.config``; when given and
        present, an ``environment.yml`` generated from other metric
        definitions is refused as stale.
    :return: ``{"valid", "errors", "environment_checked", "estimate"}``.
    :rtype: dict[str, Any]
    """
    try:
        experiment = spec.load_experiment(experiment_path)
        catalog = spec.load_catalog(catalog_path)
    except (OSError, yaml.YAMLError) as error:
        return _verdict([{"stage": PARSE_STAGE, "kind": "unreadable_input",
                          "message": _parse_error_message(error)}], False)

    # The shape walk indexes into the catalog's own structure, so a catalog that
    # has been restructured raises rather than returning a verdict. Report that
    # as a broken contract instead of letting it escape as a tool-call crash.
    try:
        shape_errors = _check_contract_shape(catalog, experiment)
    except (KeyError, TypeError) as error:
        return _verdict([{"stage": CATALOG_STAGE, "kind": "catalog_incomplete",
                          "message": f"the catalog is missing the structure validation needs: {error}"}],
                        False)
    if shape_errors:
        return _verdict(shape_errors, False)

    try:
        spec.build_argv(catalog, experiment)
    except (spec.SpecError, IndexError, KeyError, TypeError, ValueError) as error:
        message = str(error)
        if "requires storage_class" in message and (
                hint := _storage_requirement_hint(catalog, experiment, environment_path)):
            message += f". {hint}"
        return _verdict(
            [{"stage": CATALOG_STAGE, "kind": "catalog_rejected", "message": message}], False,
            experiment, catalog,
        )

    # Principles of the handbook that are decidable from the
    # specification alone; the rest is the agent's to apply. They are
    # independent of each other, so all of them are reported together rather
    # than one per attempt -- a design with three method defects would
    # otherwise cost three attempts to learn about them.
    methodology_errors = [
        error for error in (
            _check_falsifiable_claim(experiment),
            _check_fixed_envelope(experiment),
            _check_factor_attribution(experiment),
            _check_fresh_storage(experiment),
            _check_repetitions(catalog, experiment),
        ) if error is not None
    ]
    if methodology_errors:
        return _verdict(methodology_errors, False, experiment, catalog)

    if not environment_path or not os.path.isfile(environment_path):
        return _verdict([], False, experiment, catalog)

    try:
        environment = spec.load_environment(environment_path)
    except (OSError, yaml.YAMLError) as error:
        return _verdict(
            [{"stage": PARSE_STAGE, "kind": "unreadable_input", "message": str(error)}], False,
            experiment, catalog,
        )

    # Storage class and pod placement fail independently of each other, so both
    # are reported together. The shared resolver is only asked once the storage
    # class is known to exist, because an unavailable class is the fault it
    # would report anyway, in less helpful words.
    environment_errors = []
    if cluster_config_path and os.path.isfile(cluster_config_path):
        try:
            spec.check_environment_current(environment, spec.load_cluster_config(cluster_config_path))
        except (OSError, SyntaxError, ValueError) as error:
            environment_errors.append({"stage": PARSE_STAGE, "kind": "cluster_config_unreadable",
                                       "message": f"cluster.config: {error}"})
        except spec.SpecError as error:
            environment_errors.append({"stage": ENVIRONMENT_STAGE, "kind": "environment_stale",
                                       "message": str(error)})
    if storage_error := _check_storage_class(environment, experiment):
        environment_errors.append(storage_error)
    else:
        try:
            spec.validate_environment(environment, experiment)
        except spec.SpecError as error:
            environment_errors.append(
                {"stage": ENVIRONMENT_STAGE, "kind": "environment_rejected", "message": str(error)})
    # Disabled: environment.yml currently never records a node's free
    # capacity, so this would refuse every pin.
    #if blind_pin_error := _check_placement_free_capacity(environment, experiment):
    #    environment_errors.append(blind_pin_error)
    if component_error := _check_component_placement(catalog, environment, experiment):
        environment_errors.append(component_error)

    return _verdict(environment_errors, True, experiment, catalog)
