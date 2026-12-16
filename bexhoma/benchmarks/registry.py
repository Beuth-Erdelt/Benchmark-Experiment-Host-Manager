"""
Registry of the benchmarks bexhoma knows.

Generic code never names a benchmark. Where it has to pick something that
belongs to one (the experiment class that ``bexhoma summary`` rebuilds, the
collector of a benchmark run, the argument builder of a catalog workload, the
entry script), it asks this registry, and each benchmark answers with its
:class:`BenchmarkDescriptor`.

Lookups:

* :func:`descriptor_of` by the benchmark's canonical name,
* :func:`descriptor_for_type` by a name a result folder uses for it,
* :func:`descriptors` for all of them.

A benchmark is a folder ``bexhoma/benchmarks/<name>/`` whose ``__init__`` defines
``DESCRIPTOR``. The folders are found and imported on the first lookup, not on
import, so this module can be imported from anywhere in the package without an
import cycle. Adding a benchmark therefore needs no change outside its folder.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import importlib
import os
import pkgutil
import threading
from dataclasses import dataclass
from typing import Any, Callable, Optional

__all__ = ["BenchmarkDescriptor", "register", "descriptors", "descriptor_of", "descriptor_for_type"]



@dataclass(frozen=True)
class BenchmarkDescriptor:
    """
    What generic code needs to know about one benchmark.

    :param name: Canonical name. It is the name of the benchmark's asset folder
        ``experiments/<name>/`` and of a workload in the catalog.
    :param types: Names a result folder uses for the benchmark: the workload
        ``type`` in ``queries.config`` and the ``type`` of its entries in
        ``benchmark_sequence``. Unique across all benchmarks.
    :param experiment: Experiment class that ``bexhoma summary`` rebuilds for a
        result folder of one of ``types``. ``None``: the generic base class.
    :param collector: Collector class for a benchmark run of one of ``types``.
        ``None``: the benchmark has no collector.
    :param entry_script: File name of the entry script in the repository root.
    :param argv_builder: ``(catalog, experiment) -> argv`` for a catalog workload
        of this ``name``. ``None``: the benchmark cannot be run from the catalog.
    :param thread_splits: The thread totals the benchmark splits evenly over its
        pods, checked before a run (:func:`~bexhoma.experiments.system_builder.argument_error`):
        ``'loading'`` (``-nlt`` over ``-nlp``), ``'benchmarking'`` (``-nbt`` over
        ``-nbp``). A benchmark with rules of its own (e.g. a thread count of 0)
        checks those in its entry script.
    """
    name: str
    types: tuple = ()
    experiment: Optional[type] = None
    collector: Optional[type] = None
    entry_script: str = ''
    argv_builder: Optional[Callable[[dict, dict], list]] = None
    thread_splits: tuple = ()


_BY_NAME: dict[str, BenchmarkDescriptor] = {}
_BY_TYPE: dict[str, BenchmarkDescriptor] = {}
_state = {'loaded': False, 'loading': False}
#: Reentrant, so a lookup made while the folders are imported (the import cycle
#: the lazy load exists for) returns at once in the loading thread, while
#: lookups from other threads wait until every benchmark is registered.
_LOAD_LOCK = threading.RLock()


def register(descriptor: BenchmarkDescriptor) -> BenchmarkDescriptor:
    """
    Add a benchmark's descriptor.

    :param descriptor: The descriptor.
    :return: The descriptor, so a module can keep it as its ``DESCRIPTOR``.
    :raises ValueError: When the name or one of the types is already taken.
    """
    if descriptor.name in _BY_NAME:
        raise ValueError(f"benchmark {descriptor.name!r} is registered twice")
    for type_name in descriptor.types:
        if type_name in _BY_TYPE:
            raise ValueError(f"type {type_name!r} of benchmark {descriptor.name!r} "
                             f"already belongs to {_BY_TYPE[type_name].name!r}")
    _BY_NAME[descriptor.name] = descriptor
    for type_name in descriptor.types:
        _BY_TYPE[type_name] = descriptor
    return descriptor


def _load() -> None:
    """
    Import every benchmark folder and register its ``DESCRIPTOR``, once.

    A folder that fails to import, or defines no ``DESCRIPTOR``, raises: a
    benchmark must not vanish silently. Safe to call from several threads.
    """
    if _state['loaded']:
        return
    with _LOAD_LOCK:
        if _state['loaded'] or _state['loading']:
            return
        _state['loading'] = True
        try:
            folder = os.path.dirname(os.path.abspath(__file__))
            for module_info in sorted(pkgutil.iter_modules([folder]), key=lambda info: info.name):
                if not module_info.ispkg:
                    continue
                module = importlib.import_module(f"{__package__}.{module_info.name}")
                descriptor = getattr(module, 'DESCRIPTOR', None)
                if not isinstance(descriptor, BenchmarkDescriptor):
                    raise ImportError(f"{module.__name__} defines no DESCRIPTOR (a BenchmarkDescriptor)")
                register(descriptor)
            _state['loaded'] = True
        finally:
            _state['loading'] = False


def descriptors() -> tuple:
    """
    All registered descriptors, in registration order.

    :rtype: tuple[BenchmarkDescriptor, ...]
    """
    _load()
    return tuple(_BY_NAME.values())


def descriptor_of(name: Any) -> Optional[BenchmarkDescriptor]:
    """
    The descriptor of the benchmark with this canonical name.

    :param name: Canonical name, e.g. the ``workload.name`` of an experiment spec.
    :return: The descriptor, or ``None`` when no such benchmark is registered.
    """
    _load()
    return _BY_NAME.get(name) if isinstance(name, str) else None


def descriptor_for_type(type_name: Any) -> Optional[BenchmarkDescriptor]:
    """
    The descriptor of the benchmark a result folder refers to by this name.

    :param type_name: Workload ``type`` of ``queries.config`` or ``type`` of a
        ``benchmark_sequence`` entry.
    :return: The descriptor, or ``None`` when no benchmark uses that name.
    """
    _load()
    return _BY_TYPE.get(type_name) if isinstance(type_name, str) else None
