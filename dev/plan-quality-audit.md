# Plan: recurring software quality audit

Status: first audit 2026-11-29 on `dev` at `76e71bf5`. Q1 was #1003, closed 2026-12-04; Q2 was #1014 and #959
(`work_benchmark_list()`), both closed 2026-12-03, leftovers #1046 and #1047; Q3 is #1015 (closed 2026-12-04, rest in #1052); Q6 is #960; Q4 is #1167, Q5 is #1168 and #1170. Second audit 2026-12-29: issues #1159-#1170, see its section below section 2. Order of work for Q1-Q3
in section 3 (planned 2026-11-30). Steps 1-13 merged (2026-12-02); cluster runs done (2026-12-04); step 14 open (#1052);
follow-ups in section 3. The summary is not part of step 14: it is #1041.

Purpose: every few months, audit design, readability, robustness and visibility of deviations in
`bexhoma/`, compare with the previous audit (section 4), and turn the findings into issues. Section 1 is
the prompt to use; each audit adds a dated section below it.

## 1. Prompt for the next audit

The prompt that started the first audit was:

> audit the quality of the software bexhoma. it is an automation software. the source code is modular,
> so there is a generic basis and extensions for systems and workloads. use quality metrics for software
> design and engineering. the code should be readable well and not overcomplicated. because its about
> automation, it should not fail easily and any deviation of the expected behaviour should be detected
> and become visible. do not change anything. just give a structured report, most important findings first.

What it left open, and what the first audit got wrong because of it: the tools for the metrics (the
`bexhoma` env has no radon/pylint/mypy, so numbers came from an ad-hoc script and can't be compared);
the scope (shell scripts, templates, DBMS-Benchmarker?); that earlier plans and issues should be read
first (the first report suggested adding ruff to CI and splitting `work_benchmark_list()`, both already
done or tracked: #931, #959); and the form of a finding.

Use this instead:

```text
Audit the software quality of bexhoma. Report only: do not change any file, do not start cluster runs.

Context: bexhoma automates benchmark experiments on Kubernetes. A generic core (bexhoma/clusters.py,
configurations/, experiments/, evaluators/, collectors/, scripts/) is extended per workload
(bexhoma/benchmarks/*) and per DBMS (cluster.config, k8s/, experiments/). Scope is bexhoma/; look at
the shell scripts in experiments/ and images/ only where the Python side relies on them. Ignore
TPCTC23/ and legacy configs.

First read dev/plan-quality-audit.md (previous audit, metrics, open findings), dev/plans.md, and the
open GitHub issues. Do not report again what an issue or plan already tracks; refer to it instead.

Assess:
1. Robustness of the control path. For every external call (kubectl, Kubernetes API, pod exec,
   Prometheus, Redis, shell): is a failure detected, retried within a bound, and passed on? Does every
   wait loop end without optional flags? Which failures are only printed, swallowed, or turned into a
   plausible value (0, "", {}, [])?
2. Visibility. Does every deviation from the planned run end as a failed or warning test in the
   summary, or a non-zero exit code, and not only as stdout text?
3. Design. Layering (core imports no extension, no DBMS or benchmark names in the core), class size
   and responsibilities, duplicated mechanisms, long parameter lists.
4. Readability. Complexity, function length, nesting, dead or commented-out code, consistent naming.
5. Tests. Run the unit tests and report the result; name risky paths that no test covers.

Metrics, each next to the value of the previous audit:
- ruff check bexhoma --isolated --select C901,PLR0912,PLR0913,PLR0915 --statistics --exit-zero
- the 10 functions with the highest C901 complexity (ruff --select C901 --config
  "lint.mccabe.max-complexity=25"), and the 3 largest classes by methods and lines
- counts of: except Exception / bare except, except bodies that only pass/continue, print() vs
  logger calls, shell=True, subprocess calls without check or timeout
- unit tests: passed / skipped / failed, duration

Output: a structured report, most important first. Each finding has file:line, a concrete failure
scenario (input or state -> wrong or missing result), a direction for a fix, and a mark: new /
unchanged / fixed since the last audit / tracked in #issue. End with strengths worth keeping and a
recommended order. Then propose the text of a new dated section for dev/plan-quality-audit.md, but
do not write it.
```

## 2. Audit 2026-11-29 (`76e71bf5`)

Scope: `bexhoma/` (95 files, 39,841 lines, 1,124 functions, 76 classes). Not looked at: shell scripts,
YAML templates, DBMS-Benchmarker.

### Metrics

| Metric | Value | Note |
|---|---|---|
| ruff `--isolated` C901 / PLR0912 / PLR0913 / PLR0915 | 71 / 51 / 46 / 43 (211) | baseline for the next audit |
| AST script: complexity mean / median | 6.0 / 3 | counts comprehensions too, so higher than ruff |
| AST script: functions with complexity > 10 / > 20 / > 50 | 144 / 42 / 8 | |
| Functions > 100 / > 200 lines | 41 / 14 | |
| Largest classes | `Kubernetes` 127 methods / 3,495 lines; `ExperimentBase` 124 / 4,291; `SutConfiguration` 70 / 1,639 | |
| `except Exception` or bare / only `pass` | 49 / 9 | `clusters.py` 11, `host.py` 11, `environment.py` 7 |
| `print()` / logger calls | 552 / 177 | `experiments/base.py` 172 prints |
| Core imports from `benchmarks.<name>` | 0 | enforced by tests |
| Unit tests | 1769 passed, 13 skipped, 13,039 subtests, 209 s | |

Highest complexity (AST script; complexity / lines / nesting):

| Function | Complexity | Lines | Nesting |
|---|---|---|---|
| `configurations/lifecycle.py` `start_sut` | 256 | 917 | 11 |
| `experiments/base.py` `work_benchmark_list` | 149 | 506 | 9 |
| `configurations/loading.py` `LoadingCoordinator.check` | 91 | 324 | 7 |
| `experiments/base.py` `prepare_testbed` | 87 | 322 | 4 |
| `scripts/experimentsmanager.py` `manage` | 86 | 372 | 16 |
| `benchmarks/hardware/cli.py` `main` | 56 | 297 | 14 |
| `configurations/metrics.py` `get_connection_config` | 56 | 266 | 7 |

### Findings and steps

| Step | Finding | Priority | State |
|---|---|---|---|
| Q1 | Control path: 1.1 loader label writes unchecked (`loading.py:132-152`, writes at 180/185/290/295), a rejected label hangs the `schema=True` wait; 1.2 `-lt`/`-et` default to no limit; 1.3 `kubectl()` returns `None` and `create -f`, cleanup `delete`s and `get_container_restart_counts()` (`{}` = "no restarts") don't check; 1.4 `HostProbe` returns `0`/`""`/`(0, 0)` on errors, mixed types, volume/disk/hugepages not covered by S9's `Host information complete`; 1.5 four shell paths with different error handling (`kubectl()`, `execute_command_in_pod()`, the two in `loading.py`, `AWS.eksctl()`) | critical | #1003 closed 2026-12-04: steps 1, 3, 4, 6 merged, docs runs (TPC-H, YCSB, others) rerun 2026-12-04 |
| Q2 | Complexity: `start_sut` (complexity 256, 917 lines), `work_benchmark_list` (149), `LoadingCoordinator.check` (91), `prepare_testbed` (87), `manage` (86, nesting 16), `hardware/cli.py main` (nesting 14). Splitting `work_benchmark_list()` is #959, the rest and a C901 gate are #1014 | high | #1014, #959 closed: gate and the six splits merged (steps 2, 5, 7-10); 10 smaller `# noqa: C901` left (#1047), legacy path (#1046) |
| Q3 | God classes `Kubernetes` (API, kubectl, Prometheus, Ceph, dashboard, AWS) and `ExperimentBase` (CLI, workflow, results, summary, upload); the composition used in `configurations/` is not applied to them. Data clumps: `load_data_asynch` 19 parameters, `run_pod` 17, `create_manifest_job` 16 | high | #1015 closed, rest in #1052 (section 3) |
| Q4 | Swallowed errors in the evaluator: `evaluators/base.py:310` (unreadable log = "no known errors"), `:730` (broken individual `.config` drops the connection), `:865-868` (double `except: pass` drops tenant loading durations). `print(e)` without context: `clusters.py:3130`, `experiments/base.py:3671`. `clusters.py:554` goes on after "Could not connect to Kubernetes". `connections.config` uploads (`experiments/base.py:3912, 3949, 3986`) only logged at debug level. Broad `except Exception` also hides own `KeyError`/`TypeError` | medium | #1167 |
| Q5 | Hygiene: about 68 commented-out code lines and `"""` blocks in `experiments/base.py` (around 3886-3920, one names an undefined `stderr`); 125 `getattr`/`hasattr` on attributes that always exist (e.g. `max_loading_minutes`); commands built by concatenation with `shell=True` and no `shlex.quote` (label values come from configuration); 552 prints vs. 177 logger calls | medium | #1168, #1170 |
| Q6 | Lint leftovers and type checks | low | #960 |

Strengths to keep: no core→extension imports and no DBMS names in Python, both enforced by tests;
tests aimed at silent failures (`test_silent_malfunctions`, `test_loading_failure`, `test_cluster_outage`,
`test_sut_restarts`, `test_expected_metrics`, ...); outage budget, kubectl timeouts and stderr kept apart
from stdout in `clusters.py`; atomic reservation of the experiment code; comments that say why; small
median function.

Corrections to the report as given in the chat: ruff already runs in CI (#931) and diff coverage is
blocking (#957); "add ruff" there means only adding the complexity rules (C901) as a gate for new code.

## Audit 2026-12-29 (`8ead24fa`)

Report: [quality-audit-2026-12-29.md](quality-audit-2026-12-29.md). Scope: bexhoma/ (129 files, 48,616 lines, 1,576 functions), plus shell
scripts, templates, images and CI by tools and samples. Metrics: section 3 of the report.

| Step | Finding | Priority | State |
|---|---|---|---|
| R1 | Loading times per tenant: mixed across configurations and repetitions (F1), time_load not comparable between tenancy types (F2, definition decided in #1160); recorded version (F15) | high | #1159, #1160, #1161 |
| R2 | Commands with a limit: kubectl timeout without effect on Windows, exec without timeout, token recursion, non-UTF-8 output (F3, F4, F9, F10) | high | #1162 |
| R3 | Unchecked results: worker scripts, loading labels, SUT Secrets, index upload with container tenancy (F5, F6, F12, F13) | high | #1163 |
| R4 | Waits without a limit: start of components, pod counter (F7, F11) | high | #1164 |
| R5 | Small fixes: 404 on delete, stop -c, exit code of a missing manifest, L1, L2 (F8, F14, F16) | medium | #1165, #1166 |
| R6 | Swallowed errors in the evaluator (F17, was Q4) | medium | #1167 |
| R7 | Undeclared packages, logging, type coverage, images (F18, M1-M8, was Q5) | low | #1168, #1169, #1170 |

For the next audit: use ruff for complexity, keep the counting script, state the audited commit, and run the
tests with matching package version and a working bash.

## 3. Plan for Q1-Q3 (2026-11-30)

One PR per step, each on its own branch from `dev`. Splits are refactorings only, no change of behaviour.

| # | Step | Issue | Note | State |
|---|---|---|---|---|
| 1 | Q1.1 + loader part of Q1.5: one checked kubectl function (timeout, exit code, stderr, outage budget) at module level, used by `Kubernetes.kubectl()` and both helpers in `loading.py`; a rejected label write is retried a bounded number of times, then the configuration's loading fails fatally | #1003 | removes the known endless wait; first | merged #1020 (with step 4) |
| 2 | Q2 gate and safety net: ruff `C901` with `max-complexity = 25`, existing offenders `# noqa: C901`; golden tests for the SUT manifest of `start_sut` (`test_dbms_snapshots.py` stops before `process()`); table-driven test for `LoadingCoordinator.check` | #1014 | | merged #1019 |
| 3 | Q1.2: idle check during loading instead of a no-progress watchdog; loader pods and SUT both below a small CPU share for N minutes abort the load ("loading idle", failed test); without monitoring the summary says the check could not run; `-lt`/`-et` stay optional, default no limit | #1003 | decided 2026-11-30, see below; before #959 | merged #1021 (`-lit`, default 15 minutes) |
| 4 | Q1.3 + `eksctl()`: `kubectl_result()` with `ok/stdout/stderr`, `kubectl()` a thin wrapper; `create -f`, cleanup `delete`s (`NotFound` = success, else `_record_runtime_failure`), `get_container_restart_counts()` (`None` = unknown), `clusters.py:3409/3459` | #1003 | `eksctl()` unit-tested only | merged #1020 |
| 5 | Split `start_sut`: closures to methods, pre-loop helpers, dispatch by `kind` (`_patch_pvc`, `_patch_statefulset`, `_patch_job`, `_patch_service`, `_patch_deployment`), StatefulSet/Deployment split by concern | #1014 | cluster runs afterwards | merged #1026; the new golden cases found two bugs, #1027, fixed in #1028 |
| 6 | Q1.4: `HostProbe` returns `None` on a failed probe, one type per method; `Host information complete` covers volume, disk, hugepages; list the consumers that compute with these values first | #1003 | | merged #1022 |
| 7 | Split `LoadingCoordinator.check` | #1014 | after step 1 (same file) | merged #1023 |
| 8 | Split `prepare_testbed` | #1014 | | merged #1024 |
| 9 | Split `work_benchmark_list()` | #959 | after step 3 (watchdog in the main loop) | merged #1025, without the removal of the legacy path (#1046) |
| 10 | Split `experimentsmanager.manage`, `hardware/cli.py main`; optionally `metrics.get_connection_config` | #1014 | CLI smoke test | merged #1029; `get_connection_config` not done (#1047) |
| 11 | Q3: experiment state out of `Kubernetes` (`set_code`, `set_queryfile`, `set_workload`, ... duplicate `ExperimentBase`'s setters; benchmark packages call `cluster.set_experiments_configfolder`) | #1015 | independent, may come earlier | merged #1033 |
| 12 | Q3: frozen `LoadTask` for `load_data_asynch` (19 parameters), `JobSpec` shared by `run_pod` and `create_manifest_job` | #1015 | `LoadTask` after step 1 | merged #1034 |
| 13 | Q3: `Kubernetes` by composition (`api`, `exec`, `jobs`, `components`, `queue`, `archive`); no delegates, all callers in the repository switch (v0.x, breaking change named in the release notes); a test keeps methods off `Kubernetes`; one PR per component | #1015 | after step 4; cluster runs afterwards | merged: `archive` #1035, `queue` #1036, `jobs` #1037, `components` #1038, `exec` #1039, `api` #1040; `Kubernetes` keeps the connection, the writes and `get_nodes()` |
| 14 | Q3: `ExperimentBase` by composition (`ResultStore`, main-loop handlers of #959); setters and the hooks overridden by benchmarks (`show_summary`, `prepare_testbed`, `evaluate_results`, `add_configuration`, `add_benchmark`) stay. The summary stays where it is: #1041 restructures it (build, test, clean, export), so it is not moved twice | #1052 (from #1015) | after steps 8 and 9; cluster runs afterwards | done on branch `quality-audit-1052-1057-1058-1059`: `experiment.results` (`ResultStore`, `experiments/results.py`) and `experiment.main_loop` (`MainLoop` with `LoopPass` and the loop's limits, `experiments/main_loop.py`); `ExperimentBase` 105 methods / 2,908 lines (dev: 172 / 4,419), `MainLoop` 53 / 1,350, `ResultStore` 18 / 305; goldens unchanged except one call name; guard `tests/test_experiment_components.py`; cluster runs TPC-H and YCSB with `-m -rp -ne 1,2` passed (2026-12-07) |

Safety nets added for the splits (golden masters, regenerated with `BEXHOMA_UPDATE_SNAPSHOTS=1`):
`tests/test_loading_check_golden.py` (step 7), `tests/test_dbms_snapshots.py` with the `experiment`
section and the `testbed-*` and `hw-*` variants (steps 8, 10), `tests/test_main_loop_golden.py` (step 9,
a simulated cluster), `tests/test_sut_manifest_golden.py` with `tests/snapshots/sut_start/` (steps 2, 5),
`tests/test_experimentsmanager_golden.py` (step 10), `tests/test_job_manifest_golden.py` (step 12),
`tests/test_cluster_<component>_golden.py` for `archive`, `queue`, `jobs`, `components`, `exec` and `api`
(step 13; the snapshots of the other goldens changed only by the component prefix of the call names). Step 14: `tests/test_experiment_components.py`, `tests/test_result_store.py`. ruff `--isolated` C901 on `dev` after step 9: 61
(audit: 71).

Follow-ups, not steps of this plan yet:
- Cluster runs for steps 5-13 and #1027: TPC-H, YCSB, a tenancy run, `-nc 2` on `-rst nvme`, and a
  distributed DBMS on the default storage class; for step 13 also `-m` (dashboard, monitoring) and `-rp`.
  Before the next patch release; only after the maintainer agrees.
- `cluster.api.get_pvc(pvc=...)` drops the name filter when it retries after an API error (recorded in
  `tests/test_cluster_api_golden.py`); a fix of its own.
- Remove the legacy `benchmark_list` path (#1046, part 2 of #959): done on branch
  `quality-followups-1046-1047-1050`. The monitoring waits follow the rounds of `experiment_dict`:
  before loading and before every round, no longer after the last round before the SUT stops (golden
  scenarios `monitoring-lost-*`). Open: cluster run TPC-H and YCSB with `-m`.
- Functions above the gate (#1047): split on the same branch, each with a golden master first
  (`test_loading_scripts_golden.py`, `test_end_benchmarking_golden.py`, monitoring and connection
  cases in `test_job_manifest_golden.py`): `create_manifest_job`, `run_pod`, `benchbase/cli.py main`,
  `build_tpch_argv`, `_run_loading_scripts`, `start_monitoring`, `get_connection_config`,
  `end_benchmarking`, `agent/harness/agent.py main`. Left: `show_summary_header` (goes with #1041, E1).
- `bexperiments status -v` prints the lines per configuration in the order of a `set`, which differs
  between processes (the table itself is sorted).

No class renames in Q3 (`Kubernetes`, `AWS`, `ExperimentBase` keep their names).

Why not a no-progress watchdog (Q1.2): during loading, labels and pod states change only at phase
boundaries. At TPC-H SF 1000 a single step (COPY or index of `lineitem`) runs for hours without a change,
so the threshold would have to exceed the longest step, which makes it a late wall-clock limit. Pods that
cannot be scheduled (`LOADING_UNSCHEDULABLE_TIMEOUT_MINUTES`) and image pull errors are already caught,
and lost labels are fixed by step 1. What remains is a loader or DBMS that runs but does nothing
(deadlock, hung connection, lock wait), and only activity tells that apart from a long, healthy COPY.
Decision: such a load is aborted, not only warned about, because a deadlock does not resolve itself.

Verification: unit tests with a stubbed cluster for every changed failure path; cluster runs
(`test-docs-*`: TPC-H, YCSB; after step 5 also a tenancy run and `-nc 2`) after steps 1+4 and after
step 5, and after steps 13 and 14, each only after the maintainer agrees.
