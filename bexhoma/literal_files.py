"""
Read and write the config files of a result folder, such as ``connections.config``.

``connections.config``, ``queries.config`` and the ``<job>.config`` of every benchmarker
job are written as JSON (:func:`write_config_file`), as DBMS-Benchmarker writes them.
Result folders of older versions hold a Python literal instead; :func:`parse_config`
reads both, so do :func:`read_literal_file` and :func:`read_config_file`.

The evaluators and collectors read the same ``connections.config`` once per metric,
phase and connection; parsing it is most of their time on a large result. The parsed
value is kept per file, keyed by modification time and size, so a file written again
is parsed again. Every caller gets its own deep copy and may change it.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import copy
import os
from collections import OrderedDict
from typing import Any

from dbmsbenchmarker.tools import config_to_text, parse_config

__all__ = ["read_literal_file", "read_config_file", "write_config_file", "parse_config", "clear_cache"]

#: Files kept parsed; a collector over many experiments reads one per code.
CACHE_SIZE = 64

_cache: "OrderedDict[str, tuple[tuple[int, int], Any]]" = OrderedDict()


def read_literal_file(path: str | os.PathLike) -> Any:
    """The config in ``path``, JSON or a Python literal, parsed with :func:`parse_config`; cached.

    :param path: The file.
    :return: A deep copy of the parsed value.
    :raises OSError: When the file cannot be read.
    :raises SyntaxError: When it holds neither JSON nor a Python literal.
    :raises ValueError: When it holds neither JSON nor a Python literal.
    """
    key = os.path.abspath(path)
    stat = os.stat(key)
    stamp = (stat.st_mtime_ns, stat.st_size)
    cached = _cache.get(key)
    if cached is not None and cached[0] == stamp:
        _cache.move_to_end(key)
        return copy.deepcopy(cached[1])
    with open(key, 'r', encoding='utf-8') as file:
        value = parse_config(file.read())
    _cache[key] = (stamp, value)
    _cache.move_to_end(key)
    while len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return copy.deepcopy(value)


def read_config_file(path: str | os.PathLike) -> Any:
    """The config in ``path``, JSON or a Python literal; not cached.

    :param path: The file.
    :return: The parsed value.
    :raises OSError: When the file cannot be read.
    :raises SyntaxError: When it holds neither JSON nor a Python literal.
    :raises ValueError: When it holds neither JSON nor a Python literal.
    """
    with open(path, 'r', encoding='utf-8') as file:
        return parse_config(file.read())


def write_config_file(path: str | os.PathLike, value: Any) -> None:
    """Write a config as JSON; a concurrent reader sees the old or the new file, never a truncated one.

    Benchmarker pods copy ``queries.config`` while the host may rewrite it, so the
    file is written to ``<path>.tmp`` and moved into place with :func:`os.replace`.

    :param path: The file.
    :param value: The config (a dict or list); tuples become lists.
    """
    path = os.fspath(path)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as file:
        file.write(config_to_text(value))
    os.replace(tmp, path)


def clear_cache() -> None:
    """Forget every parsed file."""
    _cache.clear()
