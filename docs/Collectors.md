# Concept: Collectors

<img src="https://raw.githubusercontent.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/master/docs/workflow-sketch-simple.png"/>

## Overview

The `collectors` module aggregates results from one or more bexhoma experiments into a single, analysis-ready view.
Each collector wraps a benchmark-specific **evaluator** — the lower-level class that parses raw log files and result folders for a single experiment code.

```
BenchbaseCollector(path, codes)        ← collector: spans N experiments
    └── get_evaluator(code)              ← evaluator: single experiment
            └── log parsing, DataFrames
```

Supported benchmark types:

| Collector class | Benchmark tool | Evaluator class |
|---|---|---|
| `BenchbaseCollector` (`bexhoma.benchmarks.benchbase`) | Benchbase | `BenchbaseEvaluator` |
| `HammerdbCollector` (`bexhoma.benchmarks.hammerdb`) | HammerDB TPC-C | `HammerdbEvaluator` |
| `YcsbCollector` (`bexhoma.benchmarks.ycsb`) | YCSB | `YcsbEvaluator` |
| `HardwareCollector` (`bexhoma.benchmarks.hardware`) | fio, sysbench, sockperf, netperf, elbencho (S3) | `HardwareEvaluator` |
| `DbmsBenchmarkerCollector` (`bexhoma.benchmarks.dbmsbenchmarker`) | DBMSBenchmarker | `DbmsBenchmarkerEvaluator` |
| `collectors.MixedCollector` | Multiple tools in one experiment | per-tool evaluator, selected automatically |

---

## Concepts

### Naming

The following terms identify the components of a bexhoma experiment result.
Within a single experiment these identifiers carry no code prefix; the code prefix
is added only in **collectors**, where results from multiple experiments are merged.

| Term | Description | Example |
|---|---|---|
| **configuration** | Name of the SUT instance | `PostgreSQL-1` (first PostgreSQL instance) |
| **experiment_run** | Repeat counter for the whole experiment | `2` (second run) |
| **client** | 1-based index of the benchmark phase within a run | `3` (third phase) |
| **phase** | Benchmark phase identifier: `<configuration>-<experiment_run>-<client>` | `PostgreSQL-1-2-3` |
| **benchmark_run** | 1-based index of a parallel benchmark job within a phase | `4` (fourth job) |
| **job** | Benchmark job identifier: `<phase>-<benchmark_run>` | `PostgreSQL-1-2-3-4` |
| **pod** | 1-based index of a driver pod within a job | `5` (fifth pod) |
| **connection** | Driver-pod identifier: `<job>-<pod>` | `PostgreSQL-1-2-3-4-5` |

In collectors, all job and connection identifiers are prefixed with the experiment code:

| Collector-context identifier | Pattern | Example |
|---|---|---|
| code-prefixed phase | `<code>-<phase>` | `1775855486-PostgreSQL-1-2-3` |
| code-prefixed job | `<code>-<job>` | `1775855486-PostgreSQL-1-2-3-4` |
| code-prefixed connection | `<code>-<connection>` | `1775855486-PostgreSQL-1-2-3-4-5` |

Most experiments run a single benchmark job per phase (`benchmark_run = 1`), in which
case the job identifier `PostgreSQL-1-2-3-1` is the only job for phase `PostgreSQL-1-2-3`.

### Aggregation

Parallel pods within a job are aggregated into one row per job. Metric type determines the aggregation function:

| Metric type | Aggregation |
|---|---|
| `counter` | `max − min` (delta over interval) |
| `ratio` | `max` |
| others | `mean` |

Multi-tenancy adds a further dimension: a single service provider may map to several configurations (container instances). Dedicated `_multitenant` methods aggregate across tenants before returning results.

---

## Quick Reference

### Configuration & Metadata

| Method | Returns | Index |
|---|---|---|
| `get_connections()` | Connection metadata for all experiments | connection name |
| `get_phase_factors()` | One row per phase with the setup that differs between phases | code-prefixed phase |
| `get_metrics_metadata()` | Hardware metric definitions (title, type, active) | metric key |
| `get_monitored_components(code)` | Components monitored in the workload config | component key |
| `get_workload(code)` | Raw workload properties dict | — |
| `get_evaluator(code)` | Benchmark-specific evaluator for one experiment | — |

### Monitoring — Aggregated

| Method | Returns | Index |
|---|---|---|
| `get_monitoring_aggregated_per_phase(component)` | One scalar per metric per phase (all jobs merged) | phase name |
| `get_monitoring_aggregated_per_job(component)` | One scalar per metric per job (jobs kept separate) | job name |
| `get_monitoring_aggregated_per_phase_multitenant(component)` | Per-job aggregation, additionally grouped across tenants | `code_run_client_typetenant_numtenant` |

`component` is one of `known_components()`: `loading`, `benchmarking`, `loader`,
`benchmarker`, plus what an experiment adds in the `monitoring_components` of its
`queries.config` (e.g. `datagenerator`). An unknown component raises a `ValueError`
that lists the known ones. This applies to the
time-series methods below as well.

### Monitoring — Time Series

| Method | Format | Index |
|---|---|---|
| `get_monitoring_timeseries_single(code, metric, component)` | Wide — columns are pod instances | timestamp |
| `get_monitoring_timeseries_per_phase(code, metric, component)` | Wide transposed — rows are pod instances | pod/instance |
| `get_monitoring_timeseries_all(metric, component)` | Long — all codes stacked | enumerated |
| `get_monitoring_timeseries_all_multitenant(metric, component)` | Long — all codes, tenant-annotated | enumerated |

### Performance — Benchmarking

| Method | Returns | Index |
|---|---|---|
| `get_performance_per_connection()` | Unaggregated per-pod results, all codes | connection name |
| `get_performance_aggregated_per_phase()` | Aggregated per phase (all jobs in a phase merged) | phase name |
| `get_performance_aggregated_per_job()` | Aggregated per job (jobs in a phase kept separate) | job name |
| `get_performance_aggregated_per_phase_multitenant()` | Per-job aggregation with tenant metadata columns | job name |

### Performance — Loading

| Method | Returns | Index |
|---|---|---|
| `get_loading_per_pod()` | Per-pod loading metrics, all codes | connection name |
| `get_loading_per_connection()` | Per-connection loading metrics, all codes | connection name |
| `get_loading_per_run()` | Loading metrics aggregated per experiment run | connection name |
| `get_loading_per_run_multitenant()` | Loading metrics per run with tenant metadata | connection name |

### Utility

| Method | Description |
|---|---|
| `add_metadata(df)` | Joins connection metadata onto any monitoring DataFrame |
| `collectors.get_non_constant(df)` | Drops constant columns — highlights parameters that vary |
| `collectors.get_phase_factors(df)` | One row per phase of `get_connections()` with the setup that differs between phases |

---

## Class `CollectorBase`

### Constructor

```python
from bexhoma.benchmarks.benchbase import BenchbaseCollector
collect = BenchbaseCollector(path, codes)
```

* `path` — filesystem path containing the experiment result directories.
* `codes` — list of experiment codes to aggregate, e.g. `["1776751747", "1776754749"]`.

The constructor reads `connections.config` from the first code to build the metrics metadata table.

An optional `benchmark_run` parameter (default `0`) filters all result methods to a single benchmark session; `0` includes all sessions.

For experiments that ran multiple benchmark tools in sequence, use `collectors.MixedCollector` instead — see the [dedicated section](#collectorsmixedcollector) below.

### Configuration & Metadata

**`get_connections()`**  
Returns a DataFrame of connection metadata for all experiments.  
Columns include: `phase` (code-prefixed phase identifier: `<code>-<configuration>-<experiment_run>-<client>`), `job` (code-prefixed job identifier: `<code>-<configuration>-<experiment_run>-<client>-<benchmark_run>`), `code`, `connection`, `configuration`, `experiment_run`, `benchmark_run`, `client`, `type_tenants`, `num_tenants`, `vol_tenants`.

**`get_metrics_metadata()`**  
Returns a DataFrame listing all hardware metrics defined in the experiment, with columns `title`, `active`, `type`, `metric`.

**`get_monitored_components(code='')`**  
Returns a DataFrame of monitored component roles (e.g. `loading`, `benchmarking`, `database`) with a `description` column.

**`get_evaluator(code='')`**  
Returns the benchmark-specific evaluator for the given experiment code. Used internally but also useful for ad-hoc access to single-experiment data.

---

### Monitoring — Aggregated

**`get_monitoring_aggregated_per_job(component='benchmarking')`**  
Returns one row per benchmark job across all codes. Each metric column is reduced to a scalar over the job's time series using the metric-type rule (counter → max − min, ratio → max, other → mean). Metric titles and the set of active metrics come from the first code's `connections.config`. Index is the code-prefixed job identifier.

**`get_monitoring_aggregated_per_phase(component='benchmarking')`**  
Returns one row per phase across all codes. Calls `get_monitoring_aggregated_per_job()` and further reduces by grouping on `(code, configuration, experiment_run, client)`, collapsing all parallel jobs within a phase. Aggregation rules: ratio → max, counter → max, other → mean. Every monitoring query covers all pods of the job's configuration, so the parallel jobs of a phase (e.g. schema- or database-per-tenant tenants on one SUT) report copies of one measurement over concurrent windows; summing would count the same pods once per job. Index is the code-prefixed phase identifier.

**`get_monitoring_aggregated_per_phase_multitenant(component='benchmarking')`**  
Extends `get_monitoring_aggregated_per_job()` by grouping across tenants, in two steps. Within one configuration (schema- or database-per-tenant: all tenants' jobs share one SUT) the rows are copies of one measurement: ratio and counter → `max`, other → `mean`. Across configurations (container-per-tenant: one SUT per tenant) the values belong to different SUTs: ratio → `max`, other → `sum` — except the node-level counter `io_wait_total` (*Node I/O Wait CPU Time*), which stays `max` because several SUTs can share a node. Index is the underscore-joined group key.

---

### Monitoring — Time Series

**`get_monitoring_timeseries_single(code, metric, component='benchmarking')`**  
Returns a wide-format DataFrame for one metric in one experiment. Rows are timestamps; columns are monitored pod instances.

**`get_monitoring_timeseries_per_phase(code, metric, component='benchmarking')`**  
Same data as above, transposed: rows are pod instances, columns are timestamps.

**`get_monitoring_timeseries_all(metric, component='benchmarking')`**  
Collects long-format time-series across all codes. Columns include `timestamp`, `value`, `code`, `phase`, `experiment_run`, `client`, `type_tenants`, `num_tenants`, `vol_tenants`, `metric`, `component`. Values are summed across parallel pods.

**`get_monitoring_timeseries_all_multitenant(metric, component='benchmarking')`**  
Like `get_monitoring_timeseries_all` but annotates each row with tenant metadata from the workload config. For non-container tenancy the `tenant` column is set to `"0"`.

---

### Performance — Benchmarking

**`get_performance_per_connection()`**  
Unaggregated per-pod results concatenated across all codes. Job, connection, and configuration columns are prefixed with the experiment code.

**`get_performance_aggregated_per_job()`**  
Aggregates parallel pods within each job, then concatenates all codes. Groups by the job identifier (`configuration-experiment_run-client-benchmark_run`), producing one row per benchmark job. Index is the code-prefixed job identifier.

**`get_performance_aggregated_per_phase()`**  
Aggregates parallel pods and all parallel jobs within each phase, then concatenates all codes. Groups by the phase identifier (`configuration-experiment_run-client`), collapsing all `benchmark_run` values. Index is the code-prefixed phase identifier.

**`get_performance_aggregated_per_phase_multitenant()`**  
Per-job aggregation with tenant metadata. Adds `type_tenants`, `num_tenants`, and `vol_tenants` columns from the workload configuration. Groups by `(code, experiment_run, client, benchmark_run, type_tenants, num_tenants)`, producing one row per job within each tenant group.

---

### Performance — Loading

**`get_loading_per_pod()`**  
Raw loading metrics for each individual pod across all codes.

**`get_loading_per_connection()`**  
Loading metrics aggregated at connection level across all codes.

**`get_loading_per_run()`**  
Loading metrics further aggregated per experiment run (one row per `code-configuration-experiment_run`).

**`get_loading_per_run_multitenant()`**  
Same as above but fetches the multi-tenant variant from the evaluator: one row per tenant, with tenant metadata columns.

`time_load` is the sum of `time_preload`, `time_generate`, `time_ingest` and `time_postload` in all of these tables, without waiting for pods; see [Evaluators](Evaluators.md#get_connections_of_experiment).

---

### Utility

**`add_metadata(df)`**  
Enriches a DataFrame with connection metadata by attempting four join strategies in order:

1. **Index × `job` column** — when `df`'s index intersects `df_connections['job']`. Used for per-job monitoring DataFrames (from `get_monitoring_aggregated_per_job()`) whose index is the code-prefixed job identifier. Each job has a distinct identifier, so parallel benchmark jobs are correctly distinguished.
2. **Shared index** — when `df`'s index intersects `df_connections`'s index.
3. **`phase` column join** — when both DataFrames have a `phase` column. Used for merged performance + monitoring DataFrames where results are already aggregated to phase granularity.
4. **Multi-tenant key join** on `(code, experiment_run, client, type_tenants, num_tenants)` — used after `get_monitoring_aggregated_per_phase_multitenant()` has already aggregated away the `benchmark_run` dimension via its groupby, so omitting `benchmark_run` from the key is intentional.
5. **Loading key join** on `(code, configuration, experiment_run)`.

**`collectors.get_non_constant(df)`**  
Standalone function. Drops all columns whose values are identical across every row — useful after `get_connections()` to surface the parameters that actually vary across experiment runs.

**`collectors.get_phase_factors(df)`** / **`get_phase_factors()`**  
One row per phase with the setup that differs between phases: CPU and memory (`host_requests_*`, `host_limits_*`), the number of benchmarker pods (`pods`), DBMS arguments (`arg_*`), DDL parameters given by `-xddl` (`ddl_*`), where the queries read their data from (`data_source`), SUT, loading and benchmarking parameters. It considers only setup columns, never measurements (`time_*`, `benchmark_*`) or per-pod identifiers, and treats `None`, NaN and empty strings as not set. A column with more than one value within a phase is left out, and so are generated names that contain the experiment code and tenant parameters of an experiment without tenants. The same table opens `benchmarking.md` in the report as Phase Factors.

---

## Benchmark-Specific Subclasses

Each subclass extends `base` by providing the correct evaluator. Most data retrieval is inherited; subclasses add benchmark-specific parsing.

### `BenchbaseCollector`

For [Benchbase](https://github.com/cmu-db/benchbase) experiments.

Evaluator provides access to throughput and latency time-series parsed directly from Benchbase log files:

```python
evaluate = collect.get_evaluator(code)
evaluate.get_benchmark_logs_timeseries_df_aggregated(metric, configuration, client, experiment_run)
evaluate.get_benchmark_logs_timeseries_df_single(metric, configuration, client, experiment_run)
```

`metric` is typically `"throughput"` or `"latency"`.

The collector adds two time-series methods that span all experiment codes:

**`get_benchmark_timeseries_per_phase(metric='throughput')`**  
Wide-format DataFrame: index is second, each column represents one benchmark job identified by `(code, configuration, experiment_run, client, benchmark_run)`, labelled `{code}-{configuration}-{experiment_run}-{client}-{benchmark_run}`. Jobs with different time ranges produce NaN for missing seconds.

**`get_benchmark_timeseries_all(metric='throughput')`**  
Long-format DataFrame with columns `second`, `code`, `configuration`, `experiment_run`, `client`, `benchmark_run`, `metric`, `value`, plus connection metadata columns (e.g. `type_tenants`, `num_tenants`, `vol_tenants`). One row per second per job.

### `HammerdbCollector`

For [HammerDB](https://hammerdb.com/) TPC-C experiments.

Evaluator parses TPM (Transactions Per Minute) and NOPM (New Orders Per Minute) from HammerDB log output.

It also provides the time series of HammerDB's transaction counter, which logs the database's `tpm` every 10 seconds (rampup included).
The counter measures the whole database, not one pod, and it reports no NOPM:

```python
evaluate = collect.get_evaluator(code)
evaluate.get_benchmark_logs_timeseries_df_aggregated(metric, configuration, client, experiment_run)
evaluate.get_benchmark_logs_timeseries_df_single(metric, configuration, client, experiment_run)
```

`metric` is `"tpm"`. Parallel pods are averaged, as for NOPM and TPM.

**`get_benchmark_timeseries_per_phase(metric='tpm')`** and **`get_benchmark_timeseries_all(metric='tpm')`**  
Same layout as for `BenchbaseCollector`; the index is seconds since the pod's first counter value.

### `YcsbCollector`

For [YCSB](https://github.com/brianfrankcooper/YCSB) experiments.

Loading and benchmarking are both instrumented. The evaluator additionally exposes:

```python
evaluate = collect.get_evaluator(code)

# Loading — summary
evaluate.get_loading_per_connection()
evaluate.get_loading_per_pod()

# Benchmarking — time series (per configuration, client, experiment_run)
evaluate.get_benchmark_logs_timeseries_df_aggregated(metric, configuration, client, experiment_run)
evaluate.get_benchmark_logs_timeseries_df_single(metric, configuration, client, experiment_run)

# Loading — time series (per configuration, experiment_run; no client dimension)
evaluate.get_loading_logs_timeseries_df_aggregated(metric, configuration, experiment_run)
evaluate.get_loading_logs_timeseries_df_single(metric, configuration, experiment_run)
```

`metric` defaults to `"current_ops_per_sec"` for all time-series methods. Both loading variants reuse the same log parser as the benchmarking variants; the only difference is that the pod list is drawn from `get_df_loading()` instead of `get_df_benchmarking()`, and there is no `client` filter.

The collector adds four time-series methods that span all experiment codes:

**`get_benchmark_timeseries_per_phase(metric='current_ops_per_sec')`**  
Wide-format DataFrame: index is second, each column represents one benchmark job identified by `(code, configuration, experiment_run, client, benchmark_run)`, labelled `{code}-{configuration}-{experiment_run}-{client}-{benchmark_run}`.

**`get_benchmark_timeseries_all(metric='current_ops_per_sec')`**  
Long-format DataFrame with columns `second`, `code`, `configuration`, `experiment_run`, `client`, `benchmark_run`, `metric`, `value`, plus connection metadata columns. One row per second per job.

**`get_loading_timeseries_per_phase(metric='current_ops_per_sec')`**  
Wide-format DataFrame for the loading phase: index is second, each column represents one `(code, configuration, experiment_run)` loading job, labelled `{code}-{configuration}-{experiment_run}`. No `client` dimension.

**`get_loading_timeseries_all(metric='current_ops_per_sec')`**  
Long-format DataFrame for the loading phase with columns `second`, `code`, `configuration`, `experiment_run`, `metric`, `value`, plus connection metadata columns (excluding `client`). One row per second per loading job.

### `DbmsBenchmarkerCollector`

For [DBMSBenchmarker](https://github.com/Beuth-Erdelt/DBMS-Benchmarker) experiments. Adds query-level analytics:

**`get_query_latencies(query_titles=False)`**  
Per-query latency statistics (aggregated with geometric mean across parallel pods) for all codes.

**`get_total_errors(query_titles=False)`**  
Per-query failed-execution counts for all codes.

**`get_total_warnings(query_titles=False)`**  
Per-query result-mismatch counts for all codes.

Pass `query_titles=True` to replace the numeric query index with the human-readable title from the query configuration.

### `collectors.MixedCollector`

For experiments that ran **more than one benchmark tool** in a single experiment (e.g. Benchbase followed by YCSB, or two different tools in the same client round).

#### How it works

Before an experiment's benchmarking phase starts (and again after it finishes), `store_workflow_results()` writes a `benchmark_sequence` key into `queries.config`:

```python
# Example queries.config entry
'benchmark_sequence': [
    {'index': 1, 'type': 'benchbase'},
    {'index': 2, 'type': 'ycsb'},
]
```

`collectors.MixedCollector` reads this key and dispatches to the correct typed sub-collector for each benchmark-run index, so each tool's log files are parsed by the right evaluator.

The constraint is that all configurations in an experiment must share the same benchmark sequence (which is enforced by the experiment framework — every configuration receives a deep copy of the same `experiment_dict_template`).

#### Constructor

```python
collect = collectors.MixedCollector(path, codes)
```

Same signature as the typed collectors. Reads `benchmark_sequence` from `queries.config` of the first code.

#### Methods

**`get_typed_collector(benchmark_run: int)`**  
Returns a fully functional typed sub-collector (e.g. `BenchbaseCollector`) scoped to the given benchmark-run index. All standard methods (`get_performance_aggregated_per_phase`, `get_monitoring_aggregated_per_phase`, etc.) are available on the returned object.

**`get_performance_per_benchmark()`**  
Calls `get_performance_aggregated_per_phase()` on each typed sub-collector and returns a dict keyed by benchmark type name:

```python
results = collect.get_performance_per_benchmark()
# {'benchbase': df_benchbase, 'ycsb': df_ycsb}
```

When two entries share the same tool type (parallel runs of the same tool), their DataFrames are concatenated under the shared key, with `benchmark_run` as a distinguishing column.

#### Supported type names

| `type` in `benchmark_sequence` | Mapped collector |
|---|---|
| `'benchbase'` | `BenchbaseCollector` |
| `'ycsb'` | `YcsbCollector` |
| `'hammerdb'` | `HammerdbCollector` |
| `'hardware'` | `HardwareCollector` |
| `'dbmsbenchmarker'` / `'tpch'` / `'tpcds'` / `'ssb'` | `DbmsBenchmarkerCollector` |

The mapping is not a table in the code: each benchmark declares its types and its
collector in its `DESCRIPTOR`, and `MixedCollector` asks the benchmark registry.

---

## Minimal Example

```python
from bexhoma import collectors
from bexhoma.benchmarks.benchbase import BenchbaseCollector

path  = "/results"
codes = ["1776751747", "1776754749"]

collect = BenchbaseCollector(path, codes)

# What varied across these two experiments?
df_conn = collect.get_connections()
collectors.get_non_constant(df_conn)

# The same per phase: one row per phase, only the setup that differs
collect.get_phase_factors()

# Benchmarking throughput, one row per job (benchmark_run kept separate)
collect.get_performance_aggregated_per_job()

# Benchmarking throughput, one row per phase (all benchmark_runs merged)
collect.get_performance_aggregated_per_phase()

# Hardware monitoring summary, one row per job
collect.get_monitoring_aggregated_per_job("benchmarking")

# Hardware monitoring summary, one row per phase
collect.get_monitoring_aggregated_per_phase("benchmarking")

# CPU time-series across all codes (long format)
collect.get_monitoring_timeseries_all(metric="total_cpu_memory")

# Enrich a custom DataFrame with experiment metadata
df = collect.get_monitoring_aggregated_per_phase("benchmarking")
collect.add_metadata(df)
```

---

## Example Runs

The runs of [Example: Testing Collectors](Example-Collectors.md) (Benchbase, TPC-H, YCSB and HammerDB on PostgreSQL, single tenant and multi-tenant) are the experiments these collectors evaluate.
The page shows the summary of each run.
The notebooks `notebooks/Collector-*.ipynb`, one per collector, evaluate these runs; their result folders are in `tests/validations/`, one zip per code.
The dashboard image ships the same notebooks (`bexhoma dashboard`, `bexhoma jupyter`).

---

## References

[1] [Benchmarking Multi-Tenant Architectures in PostgreSQL](https://doi.org/10.48786/edbt.2026.46)  
Erdelt, P.K., and Rabl T. (2026). In: *Proceedings 29th International Conference on Extending Database Technology, EDBT 2026*. OpenProceedings.org.
