"""
Read files that hold one Python literal, such as ``connections.config`` of a result folder.

The evaluators and collectors read the same ``connections.config`` once per metric,
phase and connection; parsing it is most of their time on a large result. The parsed
value is kept per file, keyed by modification time and size, so a file written again
is parsed again. Every caller gets its own deep copy and may change it.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import ast
import copy
import os
from collections import OrderedDict
from typing import Any

__all__ = ["read_literal_file", "clear_cache"]

#: Files kept parsed; a collector over many experiments reads one per code.
CACHE_SIZE = 64

_cache: "OrderedDict[str, tuple[tuple[int, int], Any]]" = OrderedDict()


def read_literal_file(path: str | os.PathLike) -> Any:
    """The Python literal in ``path``, parsed with :func:`ast.literal_eval`.

    :param path: The file.
    :return: A deep copy of the parsed value.
    :raises OSError: When the file cannot be read.
    :raises SyntaxError: When it holds no Python literal.
    :raises ValueError: When it holds no Python literal.
    """
    key = os.path.abspath(path)
    stat = os.stat(key)
    stamp = (stat.st_mtime_ns, stat.st_size)
    cached = _cache.get(key)
    if cached is not None and cached[0] == stamp:
        _cache.move_to_end(key)
        return copy.deepcopy(cached[1])
    with open(key, 'r', encoding='utf-8') as file:
        value = ast.literal_eval(file.read())
    _cache[key] = (stamp, value)
    _cache.move_to_end(key)
    while len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return copy.deepcopy(value)


def clear_cache() -> None:
    """Forget every parsed file."""
    _cache.clear()
