"""
Tests that the loaders look for the raw data where the generator puts it (#1206).

When the raw data was not stored (``STORE_RAW_DATA=0``), ten loaders looked in another
folder than the generator had used, found no files, loaded nothing and ended with exit
code 0. The part of each script that decides about the folder is run here in bash, below
a temporary folder, for one and for several pods.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import concurrent.futures
import glob
import os
import re
import shutil
import subprocess
import tempfile
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_IMAGES = os.path.join(_REPO, 'images')
_FILES = {'tpch': 'lineitem.tbl', 'tpcds': 'store_sales.dat', 'ssb': 'lineorder.tbl'}
# the full path: Windows looks into System32 (the WSL launcher) before PATH
_BASH = shutil.which('bash')


def _cases(benchmark: str) -> list:
    """(STORE_RAW_DATA, number of pods, child, variant of the SSB schema) of all cases."""
    variants = ('normal', 'flat') if benchmark == 'ssb' else ('normal',)
    return [(store, pods, child, variant)
            for store in (0, 1) for pods, child in ((1, 1), (3, 2)) for variant in variants]

def _bash_works() -> bool:
    if not _BASH:
        return False
    try:
        return subprocess.run([_BASH, '-c', 'true'], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _read(path: str) -> str:
    with open(path, encoding='utf-8') as file:
        return file.read()


def _loaders(benchmark: str) -> list:
    """The loaders that read files; Trino generates the data itself."""
    return sorted(path for path in glob.glob(os.path.join(_IMAGES, benchmark, 'loader_*', 'loader.sh'))
                  if os.path.basename(os.path.dirname(path)) != 'loader_trino')


def _section(script: str, end: str) -> str:
    """The script from the choice of the folder up to and including ``end``, below ``$ROOT``."""
    start = re.search(r'^if test \$STORE_RAW_DATA -gt 0$', script, re.MULTILINE).start()
    part = script[start:script.index(end, start) + len(end)]
    return re.sub(r'(?<![\w$])/(bexhoma-data|tmp)/', r'$ROOT/\1/', part)


def _run(cases: list, section: str, prepare: str = '') -> list:
    """Run the section for each case in a subshell of one bash; returns (exit code, output) per case."""
    with tempfile.TemporaryDirectory() as root:
        lines = ['ROOT="$PWD"', 'SF=1']
        for number, (store, pods, child, variant) in enumerate(cases):
            lines += [f'mkdir -p case{number}', '(', f'ROOT="$ROOT/case{number}"', 'cd "$ROOT"',
                      f'STORE_RAW_DATA={store}', f'BEXHOMA_NUM_PODS={pods}', f'BEXHOMA_CHILD={child}',
                      f'SSB_SCHEMA_VARIANT={variant}', prepare, section, 'echo "reached the end"',
                      ') 2>&1', 'echo "exit code:$?"', 'echo "=== next case"']
        with open(os.path.join(root, 'run.sh'), 'w', encoding='utf-8', newline='\n') as file:
            file.write('\n'.join(lines) + '\n')
        result = subprocess.run([_BASH, 'run.sh'], cwd=root, capture_output=True, text=True, timeout=120)
    outputs = result.stdout.split('=== next case\n')[:-1]
    return [(int(re.search(r'exit code:(\d+)', output).group(1)), output) for output in outputs]


def _folder(output: str) -> str:
    """The folder the script printed, without the temporary folder and a trailing slash."""
    printed = re.search(r'^destination_raw:(.*)$', output, re.MULTILINE).group(1)
    return re.sub(r'^.*/case\d+/', '/', printed).rstrip('/')


class LoaderRawDataTest(unittest.TestCase):

    def test_all_loaders_are_found(self) -> None:
        self.assertEqual({benchmark: len(_loaders(benchmark)) for benchmark in _FILES},
                         {'tpch': 10, 'tpcds': 8, 'ssb': 7})

    def test_check_comes_before_waiting_and_loading(self) -> None:
        for benchmark in _FILES:
            for path in _loaders(benchmark):
                with self.subTest(loader=os.path.relpath(path, _IMAGES)):
                    script = _read(path)
                    check = script.index('FATAL: no files to load')
                    self.assertLess(check, script.index('bexhoma_wait_for_pods "bexhoma-loader-podcount'))
                    self.assertLess(check, re.search(r'^\s*for i in \*', script, re.MULTILINE).start())

    @unittest.skipUnless(_bash_works(), 'no working bash (not installed, or a WSL launcher without a distribution)')
    def test_loader_uses_the_folder_of_the_generator(self) -> None:
        # the scripts run side by side: starting processes in bash is slow on Windows
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            runs = []
            for benchmark, name in _FILES.items():
                cases = _cases(benchmark)
                generator = _section(_read(os.path.join(_IMAGES, benchmark, 'generator', 'generator.sh')),
                                     'echo "destination_raw:$destination_raw"\n')
                expected = pool.submit(_run, cases, generator)
                # the generator chooses the folder and writes a file, then the loader has to find it
                prepare = generator + f'mkdir -p "$destination_raw"; : > "$destination_raw/{name}"; destination_raw=\n'
                for path in _loaders(benchmark):
                    section = _section(_read(path), 'FATAL: no files to load in $destination_raw"\n    exit 1\nfi\n')
                    runs.append((os.path.relpath(path, _IMAGES), cases, expected,
                                 pool.submit(_run, cases, section), pool.submit(_run, cases, section, prepare)))
            for loader, cases, expected, missing, generated in runs:
                self.assertEqual(len(expected.result()), len(cases))
                with self.subTest(loader=loader, files='missing'):
                    self.assertEqual(len(missing.result()), len(cases))
                    for case, (code, output), (_, printed) in zip(cases, missing.result(), expected.result()):
                        self.assertEqual(_folder(output), _folder(printed), case)
                        self.assertEqual(code, 1, (case, output))
                        self.assertIn('FATAL: no files to load', output)
                        self.assertNotIn('reached the end', output)
                with self.subTest(loader=loader, files='generated'):
                    self.assertEqual(len(generated.result()), len(cases))
                    for case, (code, output) in zip(cases, generated.result()):
                        self.assertEqual(code, 0, (case, output))
                        self.assertIn('reached the end', output)

if __name__ == '__main__':
    unittest.main()
