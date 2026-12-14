"""
Extract Geo Times per experiment, system and experiment_run from bexhoma
result folders.

Every sub-folder of the result root whose name is an experiment code and that
contains a ``connections.config`` is read. Geo Times are computed by bexhoma's
own ``DbmsBenchmarkerEvaluator`` (geo-mean over queries of the median run time
per pod, then geo-mean over the parallel pods of a phase), so the values match
the "Per Phase" table in ``report/benchmarking.md``.

Configuration per run (cores and number of parallel benchmarker pods) is taken
from ``connections.config``:

- ``cores``         = ``hostsystem['limits_cpu']`` of the SUT (CPU limit)
- ``parallel_pods`` = ``parameter['parallelism']`` of the benchmarker job

Usage::

    python extract_geo_times.py [RESULT_ROOT] [--per-pod | --min-max | --by-system | --by-system-runs] [--csv OUT.csv]
"""
import argparse
import ast
import os
import sys

import pandas as pd

from bexhoma.benchmarks.dbmsbenchmarker.evaluator import DbmsBenchmarkerEvaluator

DEFAULT_ROOT = r"D:\data\agent\paper"

# Bexhoma code -> (row, model) of the agent run that produced the experiment.
EXPERIMENT_LABELS = {
    "1790767660": ("G1", "Muse-Glimmer-30B"),
    "1790960058": ("G2", "Muse-Glimmer-30B"),
    "1790969699": ("G3", "Muse-Glimmer-30B"),
    "1790803848": ("O1", "Ornith-1.5-35B-A3B"),
    "1790833933": ("O2", "Ornith-1.5-35B-A3B"),
    "1790883783": ("O3", "Ornith-1.5-35B-A3B"),
    "1790919775": ("Qw1", "Qwen3.8-27B-FP8"),
    "1791105914": ("Qw2", "Qwen3.8-27B-FP8"),
    "1791130553": ("Qw3", "Qwen3.8-27B-FP8"),
}


def add_labels(df):
    """Insert ``row`` and ``model`` from :data:`EXPERIMENT_LABELS` after ``experiment``."""
    df = df.copy()
    codes = df["experiment"].astype(str)
    missing = sorted(set(codes) - set(EXPERIMENT_LABELS))
    if missing:
        print(f"warning: no row/model for experiment(s) {', '.join(missing)}", file=sys.stderr)
    pos = df.columns.get_loc("experiment") + 1
    df.insert(pos, "model", codes.map(lambda c: EXPERIMENT_LABELS.get(c, ("", ""))[1]))
    df.insert(pos, "row", codes.map(lambda c: EXPERIMENT_LABELS.get(c, ("", ""))[0]))
    return df


def _to_number(value):
    """Return ``value`` as int (or float) if possible, else unchanged."""
    try:
        f = float(value)
        return int(f) if f.is_integer() else f
    except (TypeError, ValueError):
        return value


def read_run_configuration(path_experiment):
    """
    Return one row per phase (configuration, experiment_run, client) with
    system, cores and number of parallel pods, read from connections.config.
    """
    with open(os.path.join(path_experiment, "connections.config"), encoding="utf-8") as f:
        connections = ast.literal_eval(f.read())
    rows = {}
    for c in connections:
        p = c["parameter"]
        h = c.get("hostsystem", {})
        key = (c["configuration"], int(p["numExperiment"]), int(p["client"]))
        row = {
            "configuration": key[0],
            "experiment_run": key[1],
            "client": key[2],
            "system": c.get("docker", ""),
            "cores": _to_number(h.get("limits_cpu", h.get("requests_cpu"))),
            "parallel_pods": int(p.get("parallelism", 1)),
        }
        if key in rows and rows[key] != row:
            raise ValueError(f"{path_experiment}: inconsistent settings for {key}: {rows[key]} vs {row}")
        rows[key] = row
    return pd.DataFrame(rows.values())


GROUP_KEYS = ["experiment", "system", "configuration", "experiment_run", "client", "cores", "parallel_pods"]


def extract_experiment(path_root, code, per_pod=False, min_max=False):
    """
    Return the Geo Times DataFrame of one experiment folder.

    With ``min_max`` (per-phase output only), adds the minimum and maximum
    Geo Times over the parallel pods of each run as ``Geo Times min [s]`` and
    ``Geo Times max [s]``.
    """
    evaluator = DbmsBenchmarkerEvaluator(code=code, path=path_root)
    df_pods = evaluator.get_df_benchmarking()
    if df_pods.empty:
        raise RuntimeError(f"{code}: no benchmarking results found")
    if min_max and not per_pod:
        df = extract_experiment_from_pods(df_pods, path_root, code, per_pod=False, evaluator=evaluator)
        df_p = extract_experiment_from_pods(df_pods, path_root, code, per_pod=True, evaluator=evaluator)
        df_mm = (df_p.groupby(GROUP_KEYS)["Geo Times [s]"].agg(["min", "max"])
                 .rename(columns={"min": "Geo Times min [s]", "max": "Geo Times max [s]"}).reset_index())
        df = df.merge(df_mm, on=GROUP_KEYS, how="left", validate="one_to_one")
        pos = df.columns.get_loc("Geo Times [s]")
        cols = list(df.columns)
        for c in ["Geo Times max [s]", "Geo Times min [s]"]:
            cols.remove(c)
            cols.insert(pos + 1, c)
        return df[cols]
    return extract_experiment_from_pods(df_pods, path_root, code, per_pod=per_pod, evaluator=evaluator)


def extract_experiment_from_pods(df_pods, path_root, code, per_pod, evaluator):
    """Build the per-phase or per-pod DataFrame from the evaluator's per-pod rows."""
    if per_pod:
        df = df_pods.copy()
    else:
        df = evaluator.benchmarking_aggregate_by_parallel_pods(
            evaluator.benchmarking_set_datatypes(df_pods.copy()), columns=["phase"])
    df = df.reset_index(drop=True)
    df["experiment_run"] = df["experiment_run"].astype(int)
    df["client"] = df["client"].astype(int)
    if "configuration" not in df.columns or df["configuration"].isna().any():
        df["configuration"] = df["phase"].map(df_pods.drop_duplicates("phase").set_index("phase")["configuration"])
    df_config = read_run_configuration(os.path.join(path_root, code))
    df = df.merge(df_config, on=["configuration", "experiment_run", "client"], how="left", validate="many_to_one")
    df.insert(0, "experiment", code)
    columns = ["experiment", "system", "configuration", "experiment_run", "client", "cores",
               "parallel_pods", "pod_count", "SF", "num_of_queries", "time [s]", "Geo Times [s]",
               "Power@Size [~Q/h]", "Throughput@Size"]
    if per_pod:
        columns.insert(columns.index("pod_count"), "connection")
    return df[[c for c in columns if c in df.columns]]


def extract_all(path_root=DEFAULT_ROOT, per_pod=False, min_max=False):
    """Return the Geo Times DataFrame of all experiment folders below ``path_root``."""
    codes = sorted(
        d for d in os.listdir(path_root)
        if d.isdigit() and os.path.isfile(os.path.join(path_root, d, "connections.config"))
    )
    frames = [extract_experiment(path_root, code, per_pod=per_pod, min_max=min_max) for code in codes]
    df = pd.concat(frames, ignore_index=True)
    sort_keys = ["experiment", "system", "configuration", "experiment_run", "client"]
    if per_pod:
        sort_keys.append("connection")
    return df.sort_values(sort_keys, kind="mergesort").reset_index(drop=True)


SPEEDUP_NUMERATOR = "PostgreSQL"
SPEEDUP_DENOMINATOR = "PgDuckDB"


def pivot_by_system(df, numerator=SPEEDUP_NUMERATOR, denominator=SPEEDUP_DENOMINATOR, by_value=True):
    """
    Put the systems side by side, with the repetitions sorted by value.

    Takes the per-run output of :func:`extract_all` and returns one row per
    experiment, configuration, client, cores and parallel_pods.
    ``configuration`` is the configuration's number without the system name
    (``PgDuckDB-2`` -> ``2``), so the systems that ran with the same settings
    share a row. For every system the Geo Times of the repetitions
    (experiment_run 1..n) are sorted ascending and reported as the smallest
    value, the middle value (median) and the largest value.

    With ``by_value=False`` the Geo Times are not sorted, but given per
    repetition in run order: ``<system> Geo Times run <n> [s]``.

    Then one column per repetition, ``speedup run <n>``: Geo Times of
    ``numerator`` divided by Geo Times of ``denominator`` in experiment_run n.

    Finally the arithmetic mean of the Geo Times over the repetitions per
    system and the speedup of these means.
    """
    df = df.copy()
    df["configuration"] = df["configuration"].str.rsplit("-", n=1).str[-1].map(_to_number)
    keys = ["experiment", "configuration", "client", "cores", "parallel_pods"]
    runs = df.groupby(keys + ["system"])["experiment_run"].agg(["count", "nunique"])
    if (runs["count"] != runs["nunique"]).any():
        raise ValueError("more than one row per system, settings and experiment_run")
    if runs["count"].nunique() != 1:
        raise ValueError(f"unequal number of repetitions:\n{runs[runs['count'] != runs['count'].max()]}")
    systems = sorted(df["system"].unique())
    df_runs = df.pivot(index=keys + ["experiment_run"], columns="system", values="Geo Times [s]")
    if by_value:
        df_stats = (df.groupby(keys + ["system"])["Geo Times [s]"]
                    .agg(**{"min [s]": "min", "median [s]": "median", "max [s]": "max"}))
        df_wide = df_stats.unstack("system")
        measures = ["min [s]", "median [s]", "max [s]"]
    else:
        df_wide = df_runs.unstack("experiment_run").swaplevel(axis=1)
        measures = sorted(df["experiment_run"].unique())
        df_wide.columns = df_wide.columns.set_levels(
            [f"run {r} [s]" for r in df_wide.columns.levels[0]], level=0)
        measures = [f"run {r} [s]" for r in measures]
    df_wide = df_wide[[(m, s) for s in systems for m in measures]]
    df_wide.columns = [f"{s} Geo Times {m}" for m, s in df_wide.columns]
    df_speedup = (df_runs[numerator] / df_runs[denominator]).unstack("experiment_run")
    df_speedup.columns = [f"speedup run {r} ({numerator}/{denominator})" for r in df_speedup.columns]
    df_wide = df_wide.join(df_speedup, how="left")
    df_mean = df_runs.groupby(level=keys).mean()
    for s in systems:
        df_wide[f"{s} Geo Times mean [s]"] = df_mean[s]
    df_wide[f"speedup of means ({numerator}/{denominator})"] = df_mean[numerator] / df_mean[denominator]
    if df_wide.isna().any().any():
        raise ValueError("a system or a repetition is missing for some settings")
    return df_wide.sort_index().reset_index()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", default=DEFAULT_ROOT, help="folder containing the experiment folders")
    parser.add_argument("--per-pod", action="store_true", help="one row per benchmarker pod instead of per phase")
    parser.add_argument("--min-max", action="store_true",
                        help="add min and max Geo Times over the parallel pods of each run")
    parser.add_argument("--by-system", action="store_true",
                        help="one row per experiment/configuration/client/cores/pods; per system the "
                             "smallest, middle and largest Geo Times of the repetitions")
    parser.add_argument("--by-system-runs", action="store_true",
                        help="like --by-system, but the Geo Times per system in run order "
                             "(run 1, run 2, run 3) instead of sorted by value")
    parser.add_argument("--csv", help="also write the DataFrame to this CSV file")
    args = parser.parse_args()
    modes = [m for m in ("min_max", "by_system", "by_system_runs") if getattr(args, m)]
    if modes and args.per_pod:
        parser.error("--min-max, --by-system and --by-system-runs apply to the per-run output, not --per-pod")
    if len(modes) > 1:
        parser.error("--min-max, --by-system and --by-system-runs cannot be combined")
    df = extract_all(args.root, per_pod=args.per_pod, min_max=args.min_max)
    if args.by_system or args.by_system_runs:
        df = pivot_by_system(df, by_value=args.by_system)
    df = add_labels(df)
    rounded = [c for c in df.columns if "Geo Times" in c or "speedup" in c]
    df[rounded] = df[rounded].round(2)
    with pd.option_context("display.max_rows", None, "display.width", 250, "display.max_columns", None):
        print(df.to_string(index=False))
    if args.csv:
        df.to_csv(args.csv, index=False, sep=";", decimal=",")
        print(f"\nwritten to {args.csv}", file=sys.stderr)


if __name__ == "__main__":
    main()
