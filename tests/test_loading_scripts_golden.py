"""
Golden master of ``_run_loading_scripts()`` in ``bexhoma/configurations/loading.py``.

Safety net for splitting the function below the complexity gate (#1047): for
a table of cases (SQL and shell scripts, other files, several databases,
failing scripts, tenants, a given-up load), the function runs against stubs
of kubectl. What it does must stay the same: the commands it runs in the SUT
pod, the labels it writes and reads, the log files it writes and the
warnings it logs. Each case is compared with
``tests/snapshots/loading_scripts/<case>.txt``.

A deliberate change is accepted by regenerating the snapshots::

    BEXHOMA_UPDATE_SNAPSHOTS=1 python -m pytest tests/test_loading_scripts_golden.py

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import logging
import os
import tempfile
import unittest
from datetime import datetime
from unittest import mock

from bexhoma.configurations import loading

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snapshots', 'loading_scripts')
UPDATE = os.environ.get('BEXHOMA_UPDATE_SNAPSHOTS') == '1'

#: Start of the simulated clock (Unix seconds).
T0 = 1796000000

#: name -> (LoadTask fields, failing script names, pod labels read by later tenants, stop after n checks)
CASES = {
    'sql-and-shell': (dict(scripts=('initschema-tpch.sql', 'initdata-tpch.sh', 'README.md')), (), [], None),
    'two-databases': (dict(scripts=('initschema-tpch.sql',), databases=('db1', 'db2')), (), [], None),
    'failing-scripts': (dict(scripts=('initschema-tpch.sql', 'initdata-tpch.sh', 'initindexes-tpch.sql')),
                        ('initdata-tpch.sh', 'initindexes-tpch.sql'), [], None),
    'no-scripts-index-phase': (dict(scripts=(), script_type='index', time_offset=151, time_start_int=T0 - 200),
                               (), [], None),
    'with-volume': (dict(scripts=('initschema-tpch.sql',), volume='bexhoma-storage-pg'), (), [], None),
    'first-tenant': (dict(scripts=('initschema-tpch.sql',), num_tenants=3, id_tenant=0), (),
                     [{'num_tenants_ready': '0', 'time_loading_start': str(T0), 'loading_phase_start': str(T0)}],
                     None),
    'middle-tenant-waits': (dict(scripts=('initschema-tpch.sql',), num_tenants=3, id_tenant=1), (),
                            [{'num_tenants_ready': '0', 'time_loading_start': str(T0 - 9)},
                             {'num_tenants_ready': '1', 'time_loading_start': str(T0 - 9),
                              'loading_phase_start': str(T0 - 5)}],
                            None),
    'last-tenant': (dict(scripts=('initschema-tpch.sql',), num_tenants=3, id_tenant=2), (),
                    [{'num_tenants_ready': '2', 'time_loading_start': str(T0 - 9), 'loading_phase_start': str(T0 - 5)}],
                    None),
    'given-up-before-scripts': (dict(scripts=('initschema-tpch.sql', 'initdata-tpch.sh')), (), [], 0),
    'given-up-while-waiting': (dict(scripts=('initschema-tpch.sql',), num_tenants=2, id_tenant=1), (),
                               [{'num_tenants_ready': '0'}], 1),
}


class _Stop:
    """A stop event that is set after a number of checks."""

    def __init__(self, after: int) -> None:
        self.after = after

    def is_set(self) -> bool:
        if self.after <= 0:
            return True
        self.after -= 1
        return False


def run_case(name: str) -> str:
    """Run one case and return its record."""
    fields, failing, labels_read, stop_after = CASES[name]
    fields = {'databases': ('tpch',), **fields}
    record: list = []
    clock = iter(range(T0, T0 + 1000, 7))
    timer = iter(range(0, 10000, 3))
    reads = list(labels_read)

    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.fromtimestamp(next(clock)).replace(microsecond=1)

    def popen(command, **_):
        script = next((s for s in fields.get('scripts', ()) if s in command), '')
        record.append(f"exec: {command}")
        proc = mock.Mock()
        ok = script not in failing
        stdout = f"out of {script}\n" + (loading_marker('ok') if ok else loading_marker('failed'))
        stderr = '' if ok else f"ERROR in {script}\n"
        proc.communicate.return_value = (stdout.encode(), stderr.encode())
        proc.returncode = 0 if ok else 1
        return proc

    def write_labels(kind, target, labels, context):
        record.append(f"label {kind} {target}: {sorted(labels.items())}")

    def read_labels(pod, context):
        labels = reads.pop(0) if reads else {}
        record.append(f"read labels {pod}: {sorted(labels.items())}")
        return labels

    class Handler(logging.Handler):
        def emit(self, entry):
            if entry.levelno >= logging.INFO:
                record.append(f"log {entry.levelname}: {entry.getMessage()}")

    logger = logging.getLogger('load_data_asynch')
    handler = Handler()
    logger.addHandler(handler)
    level = logger.level
    logger.setLevel(logging.INFO)
    try:
        with tempfile.TemporaryDirectory() as folder:
            task = loading.LoadTask(
                app='bexhoma', configuration='PostgreSQL-1', pod_sut='sut-pod', scriptfolder='/tmp/scripts/',
                load_command='psql -d {database} -f {scriptname} -h {service_name}.{namespace}',
                path=folder, volume=fields.pop('volume', ''), context='ctx', service_name='svc',
                namespace='ns', **fields)
            stop = None if stop_after is None else _Stop(stop_after)
            with mock.patch.object(loading.subprocess, 'Popen', side_effect=popen), \
                    mock.patch.object(loading, 'datetime', FakeDatetime), \
                    mock.patch.object(loading, 'default_timer', lambda: next(timer)), \
                    mock.patch.object(loading, 'write_loading_labels', write_labels), \
                    mock.patch.object(loading, 'read_pod_labels', read_labels), \
                    mock.patch.object(loading.time, 'sleep', lambda s: record.append(f"sleep {s}")):
                loading._run_loading_scripts(task, stop=stop)
            for filename in sorted(os.listdir(folder)):
                with open(os.path.join(folder, filename), encoding='utf-8') as file:
                    record.append(f"--- file {filename}")
                    record.append(file.read())
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
    return '\n'.join(record) + '\n'


def loading_marker(outcome: str) -> str:
    """The end marker a wrapped script prints (see :func:`bexhoma.cluster.process.wrap_script`)."""
    from bexhoma.cluster.process import SCRIPT_END_MARKER
    return f"{SCRIPT_END_MARKER}{outcome}\n"


class LoadingScriptsGoldenTest(unittest.TestCase):
    """What ``_run_loading_scripts()`` does stays the same."""

    def test_cases(self) -> None:
        for name in CASES:
            with self.subTest(case=name):
                record = run_case(name)
                path = os.path.join(SNAPSHOT_DIR, f"{name}.txt")
                if UPDATE:
                    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
                    with open(path, 'w', newline='\n', encoding='utf-8') as file:
                        file.write(record)
                    continue
                self.assertTrue(os.path.isfile(path), f'no snapshot {path}; create it with BEXHOMA_UPDATE_SNAPSHOTS=1')
                with open(path, encoding='utf-8') as file:
                    self.assertEqual(record, file.read())


if __name__ == '__main__':
    unittest.main()
