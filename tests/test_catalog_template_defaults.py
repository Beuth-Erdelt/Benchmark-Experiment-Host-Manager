"""
The catalog's knob defaults are what the shipped k8s templates set.

A knob of ``systems.<name>.knobs`` in a catalog contract describes the SUT the
agent will get when it changes nothing (``catalog_concepts.knob_status``):

* a knob with a ``default:`` and no ``status:`` is set to that value by
  ``k8s/deploymenttemplate-<name>.yml``;
* a knob without ``default:`` and without ``status:`` is set by the template,
  to a value the catalog does not repeat;
* a ``status: reference-only`` knob is not set by the template.

The check does not parse templates itself. It writes each default the way an
experiment.yml override would, through :func:`bexhoma.spec.resolve_system`,
:func:`bexhoma.spec_argv.knob_set_arg`, :func:`bexhoma.experiments.base.parse_set_arg`
and the manifest patcher bexhoma applies to the template. A default the
template already has changes nothing; a knob the template lacks is appended.
So every arg style (``-c key=value``, ``--key=value``, container ``env``), every
system and every catalog file is covered by the same code that runs on the
cluster, and a new system needs no change here.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

import yaml

from bexhoma import spec
from bexhoma.configurations.manifest import find_workloads, patch_container
from bexhoma.experiments.base import parse_set_arg
from bexhoma.spec_argv import knob_set_arg

_ROOT = Path(__file__).resolve().parent.parent
#: Every catalog contract, the draft included.
_CATALOGS = sorted((_ROOT / "contracts").glob("contract_catalog*.yml"))
_REFERENCE_ONLY = "reference-only"
#: A value no template sets, to find out whether a knob is present at all.
_PROBE = "bexhoma-probe-value"
#: The probe of a numeric knob, which only takes a number.
_NUMERIC_PROBE = 987654321


def _probe(meta: dict) -> object:
    """Return a probe value the knob's catalog type accepts."""
    return _NUMERIC_PROBE if meta.get("type") in ("int", "float") else _PROBE


def _template(system: str) -> list:
    """Parse the shipped template of a system the way bexhoma loads it."""
    with open(_ROOT / "k8s" / f"deploymenttemplate-{system}.yml", encoding="utf-8") as file:
        return [doc for doc in yaml.safe_load_all(file) if isinstance(doc, dict)]


def _settings_count(doc: dict, container: str) -> int:
    """Number of args and env entries of one container: grows iff a patch appended."""
    for item in doc["spec"]["template"]["spec"]["containers"]:
        if item.get("name") == container:
            return len(item.get("args") or []) + len(item.get("env") or [])
    return 0


def _apply(docs: list, set_arg: str) -> tuple[bool, bool, bool]:
    """Apply one ``--set`` value to a copy of the template.

    :return: (workload found, something changed, a setting was appended)
    """
    selector, value = parse_set_arg(set_arg)
    docs = copy.deepcopy(docs)
    found = changed = appended = False
    for doc in docs:
        if not find_workloads(doc, selector["kind"], selector["workload"]):
            continue
        found = True
        before = _settings_count(doc, selector["container"])
        changed |= patch_container(doc, selector["container"], selector["param"], value)
        appended |= _settings_count(doc, selector["container"]) > before
    return found, changed, appended


class CatalogTemplateDefaultsTest(unittest.TestCase):
    """Every knob of every system agrees with the system's shipped template."""

    def test_catalogs_found(self) -> None:
        self.assertTrue(_CATALOGS)

    def _systems(self):
        """Yield (catalog file, catalog, system name, resolved definition)."""
        for path in _CATALOGS:
            catalog = spec.load_catalog(str(path))
            for name in catalog.get("systems") or {}:
                yield path.name, catalog, name, spec.resolve_system_definition(catalog, name)

    def _resolve(self, catalog: dict, name: str, values: dict) -> spec.ResolvedSystem:
        """Resolve values as an experiment.yml ``override:`` of system ``name``."""
        return spec.resolve_system(catalog, {"name": name, "override": values}, {})

    def test_template_has_the_deployment(self) -> None:
        for file, _catalog, name, definition in self._systems():
            with self.subTest(catalog=file, system=name):
                docs = _template(name)
                self.assertTrue(
                    any(find_workloads(doc, kind, definition["deployment"])
                        for doc in docs for kind in ("deployment", "statefulset")),
                    f"no Deployment/StatefulSet {definition['deployment']} in the template")

    def test_defaults_are_the_template_values(self) -> None:
        for file, catalog, name, definition in self._systems():
            docs = _template(name)
            active = {knob: meta["default"] for knob, meta in definition.get("knobs", {}).items()
                      if meta.get("status") != _REFERENCE_ONLY and "default" in meta}
            resolved = self._resolve(catalog, name, active)
            for knob in resolved.knobs.values():
                with self.subTest(catalog=file, system=name, knob=knob.name):
                    set_arg = knob_set_arg(resolved, "", knob)
                    self.assertIsNotNone(set_arg, f"arg style {knob.arg_style} has no --set form")
                    found, changed, appended = _apply(docs, set_arg)
                    self.assertTrue(found, set_arg)
                    self.assertFalse(appended, f"the template does not set it: {set_arg}")
                    self.assertFalse(changed, f"the template sets another value than {set_arg}")

    def test_knobs_without_default_are_in_the_template(self) -> None:
        for file, catalog, name, definition in self._systems():
            docs = _template(name)
            present = {knob: _probe(meta) for knob, meta in definition.get("knobs", {}).items()
                       if meta.get("status") != _REFERENCE_ONLY and "default" not in meta}
            resolved = self._resolve(catalog, name, present)
            for knob in resolved.knobs.values():
                with self.subTest(catalog=file, system=name, knob=knob.name):
                    _found, _changed, appended = _apply(docs, knob_set_arg(resolved, "", knob))
                    self.assertFalse(appended, "no default: and no status:, but not in the template")

    def test_reference_only_knobs_are_not_in_the_template(self) -> None:
        for file, catalog, name, definition in self._systems():
            docs = _template(name)
            reference = {knob: _probe(meta) for knob, meta in definition.get("knobs", {}).items()
                         if meta.get("status") == _REFERENCE_ONLY}
            resolved = self._resolve(catalog, name, reference)
            for knob in resolved.knobs.values():
                with self.subTest(catalog=file, system=name, knob=knob.name):
                    _found, _changed, appended = _apply(docs, knob_set_arg(resolved, "", knob))
                    self.assertTrue(appended, "status: reference-only, but active in the template")


class RenderKnobValueTest(unittest.TestCase):
    """YAML booleans are written back in the spelling the SUT expects."""

    def _render(self, value, knob_type=None) -> str:
        return spec.render_knob_value(spec.ResolvedKnob("k", value, spec.DEFAULT_ARG_STYLE, type=knob_type))

    def test_enum_boolean_is_on_off(self) -> None:
        self.assertEqual(self._render(False, "enum"), "off")
        self.assertEqual(self._render(True, "enum"), "on")

    def test_bool_is_lowercase(self) -> None:
        # a template's shell test [ "$X" = "true" ] does not match "True"
        self.assertEqual(self._render(True, "bool"), "true")
        self.assertEqual(self._render(False, "bool"), "false")

    def test_other_values_unchanged(self) -> None:
        self.assertEqual(self._render("16GB", "memory"), "16GB")
        self.assertEqual(self._render(-1, "int"), "-1")
        self.assertEqual(self._render(1.0, "float"), "1.0")


if __name__ == "__main__":
    unittest.main()
