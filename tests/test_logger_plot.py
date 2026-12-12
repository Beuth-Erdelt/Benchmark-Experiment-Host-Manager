"""
LogEvaluator.plot() imports matplotlib only when it is called: matplotlib is not a
dependency of bexhoma (DBMS-Benchmarker#333), so the module must import without it.
"""
import os
import subprocess
import sys

import pandas as pd
import pytest

from bexhoma.evaluators import logger


def _evaluator():
    # plot() uses no attributes of the instance, so no result folder is needed
    return object.__new__(logger.LogEvaluator)


def _df():
    return pd.DataFrame({
        'client': [1, 1, 2, 2, 1, 1, 2, 2],
        'pod': [1, 1, 1, 1, 2, 2, 2, 2],
        'second': [0, 1, 0, 1, 0, 1, 0, 1],
        'throughput': [10.0, 12.0, 9.0, 11.0, 8.0, 7.0, 6.0, 5.0],
    })


def test_module_imports_without_matplotlib():
    # a fresh interpreter, in which every import of matplotlib raises ImportError
    code = ("import sys; sys.modules['matplotlib'] = None; "
            "import bexhoma.evaluators.logger; print('ok')")
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True,
                            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().endswith('ok')


def test_plot_needs_matplotlib(monkeypatch):
    # None in sys.modules makes the import inside plot() raise ImportError
    monkeypatch.setitem(sys.modules, 'matplotlib', None)
    monkeypatch.setitem(sys.modules, 'matplotlib.pyplot', None)
    with pytest.raises(ImportError):
        _evaluator().plot(_df(), 'client', 'second', 'throughput')


# the grid (plot_by) shows the figure and returns None; colours are keyed by line label
@pytest.mark.filterwarnings('ignore:FigureCanvasAgg is non-interactive')
@pytest.mark.parametrize('plot_by,dict_colors', [
    (None, None),
    ('pod', None),
    ('pod', {f'{p} pod, {c} client': 'red' if c == 1 else 'blue' for p in (1, 2) for c in (1, 2)}),
])
def test_plot_with_matplotlib(plot_by, dict_colors):
    matplotlib = pytest.importorskip('matplotlib')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    try:
        ax = _evaluator().plot(_df(), 'client', 'second', 'throughput',
                               plot_by=plot_by, dict_colors=dict_colors, figsize=(4, 3))
        if plot_by is None:
            assert ax.get_title() == 'throughput'
            assert len(ax.get_lines()) == 2
        else:
            assert ax is None
            axes = plt.gcf().get_axes()
            assert len(axes) == 2
            assert all(len(a.get_lines()) == 2 for a in axes)
    finally:
        plt.close('all')
