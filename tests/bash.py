"""
The bash the tests run scripts with.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import shutil
import subprocess

__all__ = ['BASH']


def _working_bash() -> str | None:
    """A bash that runs, or None.

    On Windows the one on the PATH may be the launcher of WSL without a distribution, which fails.
    """
    for path in (shutil.which('bash'), r'C:\Program Files\SmartGit\git\bin\bash.exe',
                 r'C:\Program Files\Git\bin\bash.exe'):
        if not path:
            continue
        try:
            if subprocess.run([path, '-c', 'true'], capture_output=True, timeout=30).returncode == 0:
                return path
        except (OSError, subprocess.TimeoutExpired):
            continue
    return None


#: Path of a working bash; None: skip the test.
BASH = _working_bash()
