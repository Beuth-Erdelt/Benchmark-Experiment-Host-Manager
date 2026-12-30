#!/usr/bin/env python3
"""
Run the docs examples that still need a (new) result, several at a time.

The commands are not repeated here: they are read from scripts/test-docs-*.sh, by the name
of their log, with two changes: -ms counts the DBMS of the whole cluster, so parallel runs would
wait for each other. It becomes -mse 1, one DBMS at a time per run. And -ks no is added where it
is missing, so no DBMS stays behind.

Runs that would use the same volume or bucket never overlap, and run in the order of RUNS.

A run whose log shows the current version and passed all tests is skipped, so the script can
be started again after an interruption.

Run from the repo root, in the conda environment of bexhoma:
    python scripts/run-missing-docs.py --list             # show the runs and what would be done
    python scripts/run-missing-docs.py                    # run all, up to 4 at a time
    python scripts/run-missing-docs.py --only trino       # only logs with this text in the name
    python scripts/run-missing-docs.py --parallel 2 --skip benchbase

Afterwards: clean the logs (clean_logs --force of scripts/testfunctions.sh) and put the
summaries into the docs (scripts/replace-docs.py).

Author: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'

#: script -> logs, in the order in which runs with the same volume have to run
RUNS = {
    # rerun: -sf 1 is 1,000,000 rows now. Needs Benchbase images built after that change.
    'test-docs-benchbase-others.sh': tuple(f'docs_benchbase_postgresql_ycsb_{w}' for w in 'cabdef'),
    'test-docs-trino.sh': (
        'docs_tpch_trino', 'docs_tpch_trino_monitoring', 'docs_tpch_trino_storage', 'docs_tpch_trino_cache',
        'docs_tpch_trino_ddl', 'docs_tpch_trino_refresh', 'docs_tpcds_trino', 'docs_tpch_trino_cluster',
        'docs_tpcds_trino_cluster'),
    'test-docs-starrocks.sh': (
        'docs_tpch_starrocks_s3', 'docs_tpch_starrocks_s3_nocache', 'docs_ssb_starrocks_s3',
        'docs_clickbench_starrocks_s3', 'docs_tpch_starrocksclusters3', 'docs_tpch_starrocksclusters3_nw2',
        'docs_tpch_starrocksclusters3_nocache', 'docs_ssb_starrocksclusters3',
        'docs_clickbench_starrocksclusters3'),
    'test-docs-clickhouse.sh': (
        'docs_tpch_clickhouse_s3', 'docs_tpch_clickhouse_s3_nocache', 'docs_ssb_clickhouse_s3',
        'docs_clickbench_clickhouse_s3'),
    # rerun: up to fio 3.37 randrw with fsync also synced after reads
    'test-docs-hardware.sh': ('docs_hardware_fio_oltp_wal_contention_proxy',),
}
#: run -> run whose data it uses: skipped if that one fails
NEEDS = {'docs_tpch_starrocksclusters3_nw2': 'docs_tpch_starrocksclusters3'}

STATUS_FAILED = ('failed', 'skipped')
#: seconds between two looks at the processes
POLL_SECONDS = 1


@dataclass
class Run:
    log: str
    args: list[str]
    resources: frozenset[str]
    status: str = 'waiting'
    process: subprocess.Popen | None = None
    started: float = 0.


def read_variables(text: str) -> dict[str, str]:
    """The defaults of scripts/testfunctions.sh; variables of the environment win."""
    values = dict(re.findall(r'^((?:BEXHOMA_[A-Z0-9_]+|LOG_DIR))="?([^"\n]*?)"?$', text, re.M))
    return {name: os.environ.get(name, value) for name, value in values.items()}


def read_commands(text: str, variables: dict[str, str]) -> dict[str, list[str]]:
    """Log name -> arguments of every bexhoma call of a test script."""
    commands = {}
    for call, log in re.findall(r'^bexhoma ((?:[^\n]*\\\n)*[^\n]*?)\s*&>\$LOG_DIR/([\w.-]+)\.log', text, re.M):
        call = re.sub(r'\$(\w+)', lambda match: variables[match.group(1)], call.replace('\\\n', ' '))
        commands[log] = shlex.split(call)
    return commands


def fit_for_parallel(args: list[str]) -> list[str]:
    """The limit for the whole cluster (-ms) becomes one for the run (-mse 1); no DBMS is left behind (-ks no)."""
    args = list(args)
    if '-ms' in args:
        at = args.index('-ms')
        del args[at:at + 2]
    keep = [] if '-ks' in args else ['-ks', 'no']
    return args[:1] + ['-mse', '1'] + keep + args[1:]


def values_of(args: list[str], flag: str) -> list[str]:
    """The values after a flag, empty if the flag is missing."""
    if flag not in args:
        return []
    values = []
    for value in args[args.index(flag) + 1:]:
        if value.startswith('-') or value in ('run', 'load', 'start'):
            break
        values.append(value)
    return values


def resources_of(args: list[str]) -> frozenset[str]:
    """The volumes of a run, which it must not share with another one at the same time."""
    if not values_of(args, '-rst'):
        return frozenset()
    # the name of a volume has DBMS, benchmark and size, not the number of workers
    size = (values_of(args, '-sf') or ['1'])[0]
    return frozenset(f'volume {dbms} {args[0]} {size}' for dbms in values_of(args, '-dbms'))


def collect_runs() -> list[Run]:
    variables = read_variables((SCRIPTS / 'testfunctions.sh').read_text(encoding='utf-8'))
    runs = []
    for script, logs in RUNS.items():
        commands = read_commands((SCRIPTS / script).read_text(encoding='utf-8'), variables)
        for log in logs:
            if log not in commands:
                raise SystemExit(f'ERROR: no command for {log} in scripts/{script}')
            args = fit_for_parallel(commands[log])
            runs.append(Run(log, args, resources_of(args)))
    return runs


def has_passed(path: Path, version: str) -> bool:
    """Whether the log is a complete run with this version, all tests passed."""
    if not path.is_file():
        return False
    text = path.read_text(encoding='utf-8', errors='replace')
    return (f'Experiment uses bexhoma version {version}.' in text and 'TEST passed' in text
            and 'TEST failed' not in text and 'Traceback (most recent call last)' not in text)


def experiment_code(path: Path) -> str:
    match = re.search(r'has code (\d+)', path.read_text(encoding='utf-8', errors='replace')) if path.is_file() else None
    return match.group(1) if match else '?'


def next_run(runs: list[Run]) -> Run | None:
    """The first waiting run that may start. A waiting run keeps its volumes reserved for later ones."""
    status = {run.log: run.status for run in runs}
    busy = set().union(*(run.resources for run in runs if run.status == 'running'))
    for run in runs:
        if run.status != 'waiting':
            continue
        if not run.resources & busy and status.get(NEEDS.get(run.log), 'passed') in ('passed', 'done'):
            return run
        busy |= run.resources
    return None


def skip_dependent(runs: list[Run]) -> None:
    status = {run.log: run.status for run in runs}
    for run in runs:
        if run.status == 'waiting' and status.get(NEEDS.get(run.log)) in STATUS_FAILED:
            run.status = 'skipped'
            say(f'[SKIP] {run.log}: needs the data of {NEEDS[run.log]}, which failed')


def say(message: str) -> None:
    print(f'{datetime.now():%Y-%m-%d %H:%M:%S} {message}', flush=True)


def repo_version() -> str:
    return re.search(r'"(.+?)"', (ROOT / 'bexhoma' / '__version__.py').read_text(encoding='utf-8')).group(1)


def check_setup(runs: list[Run]) -> str:
    """Path of the bexhoma command. Stops if it is not the code of this repo or a DBMS is not configured."""
    bexhoma = shutil.which('bexhoma', path=os.pathsep.join(
        [str(Path(sys.executable).parent / 'Scripts'), str(Path(sys.executable).parent)])) or shutil.which('bexhoma')
    if not bexhoma:
        raise SystemExit('ERROR: bexhoma not found, activate its conda environment')
    # from another folder, otherwise the package in the repo is found instead of the installed one
    installed = subprocess.run([sys.executable, '-c', 'import bexhoma; print(bexhoma.__file__)'],
                               cwd=Path(sys.executable).parent, capture_output=True, text=True)
    if installed.returncode:
        raise SystemExit(f'ERROR: bexhoma is not installed for {sys.executable}')
    package = Path(installed.stdout.strip()).parent
    different = [path.name for path in (ROOT / 'bexhoma').rglob('*.py')
                 if not (other := package / path.relative_to(ROOT / 'bexhoma')).is_file()
                 or other.read_text(encoding='utf-8') != path.read_text(encoding='utf-8')]
    if different:
        raise SystemExit(f'ERROR: the installed bexhoma differs from this repo in {len(different)} files '
                         f'({", ".join(sorted(different)[:5])}): install it again (pip install .)')
    config = ROOT / 'cluster.config'
    if not config.is_file():
        raise SystemExit('ERROR: cluster.config not found')
    text = config.read_text(encoding='utf-8')
    missing = {dbms for run in runs for dbms in values_of(run.args, '-dbms')
               if not re.search(rf'''['"]{dbms}['"]\s*:''', text)}
    if missing:
        raise SystemExit(f'ERROR: not in cluster.config: {", ".join(sorted(missing))}')
    return bexhoma


def execute(runs: list[Run], parallel: int, stagger: int, log_dir: Path, bexhoma: str) -> None:
    """Runs everything that waits, at most ``parallel`` at a time."""
    environment = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONUNBUFFERED': '1'}
    last_start = float('-inf')
    try:
        while any(run.status in ('waiting', 'running') for run in runs):
            for run in runs:
                if run.status == 'running' and run.process.poll() is not None:
                    run.status = 'failed' if run.process.returncode else 'passed'
                    minutes = (time.monotonic() - run.started) / 60
                    label = '[DONE]' if run.status == 'passed' else '[FAIL]'
                    say(f'{label} {run.log}  ({minutes:.0f} min, exit {run.process.returncode}, '
                        f'code {experiment_code(log_dir / (run.log + ".log"))})')
            skip_dependent(runs)
            # the code of an experiment is its start in seconds: two starts must not be close together
            if (sum(run.status == 'running' for run in runs) < parallel
                    and time.monotonic() - last_start >= stagger and (run := next_run(runs))):
                with open(log_dir / f'{run.log}.log', 'wb') as log:
                    run.process = subprocess.Popen([bexhoma, *run.args], cwd=ROOT, env=environment,
                                                   stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
                run.status, run.started = 'running', time.monotonic()
                last_start = run.started
                say(f'[START] {run.log}')
            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        say('Interrupted. What is still in the cluster can be removed with:')
        for run in runs:
            if run.status == 'running':
                run.process.terminate()
                run.status = 'failed'
                say(f'  bexhoma stop -e {experiment_code(log_dir / (run.log + ".log"))}   # {run.log}')
        for run in runs:
            if run.status == 'waiting':
                run.status = 'skipped'


def main() -> int:
    parser = argparse.ArgumentParser(description='Run the docs examples that still need a result, several at a time.')
    parser.add_argument('--parallel', type=int, default=4, help='runs at the same time (default: 4)')
    parser.add_argument('--stagger', type=int, default=60, help='seconds between two starts (default: 60)')
    parser.add_argument('--only', nargs='+', default=[''], help='only logs with one of these texts in the name')
    parser.add_argument('--skip', nargs='+', default=[], help='no logs with one of these texts in the name')
    parser.add_argument('--again', action='store_true', help='also runs that already passed with this version')
    parser.add_argument('--list', action='store_true', help='only show the commands')
    args = parser.parse_args()
    if args.parallel < 1:
        parser.error('--parallel must be at least 1')

    version = repo_version()
    log_dir = ROOT / os.environ.get('LOG_DIR', 'logs_tests')
    runs = [run for run in collect_runs()
            if any(text in run.log for text in args.only) and not any(text in run.log for text in args.skip)]
    for run in runs:
        if not args.again and has_passed(log_dir / f'{run.log}.log', version):
            run.status = 'done'
    if args.list:
        for run in runs:
            print(f'{run.status:8} {run.log}\n         bexhoma {shlex.join(run.args)}\n'
                  f'         alone with: {", ".join(sorted(run.resources)) or "-"}')
        print(f'{sum(run.status == "waiting" for run in runs)} of {len(runs)} runs to do with version {version}')
        return 0

    bexhoma = check_setup(runs)
    log_dir.mkdir(parents=True, exist_ok=True)
    say(f'{sum(run.status == "waiting" for run in runs)} of {len(runs)} runs to do, '
        f'up to {args.parallel} at a time, version {version}')
    execute(runs, args.parallel, args.stagger, log_dir, bexhoma)
    failed = [run.log for run in runs if run.status in STATUS_FAILED]
    say(f'[SUMMARY] {len(failed)} of {len(runs)} runs failed or skipped' + ''.join(f'\n  {log}' for log in failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
