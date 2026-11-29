# Plan: recurring software quality audit

Status: first audit 2026-11-29 on `dev` at `76e71bf5`. Q1 is issue #1003; Q2 and Q6 are #959 and #960;
Q3-Q5 are not tracked yet.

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
| Q1 | Control path: 1.1 loader label writes unchecked (`loading.py:132-152`, writes at 180/185/290/295), a rejected label hangs the `schema=True` wait; 1.2 `-lt`/`-et` default to no limit; 1.3 `kubectl()` returns `None` and `create -f`, cleanup `delete`s and `get_container_restart_counts()` (`{}` = "no restarts") don't check; 1.4 `HostProbe` returns `0`/`""`/`(0, 0)` on errors, mixed types, volume/disk/hugepages not covered by S9's `Host information complete`; 1.5 four shell paths with different error handling (`kubectl()`, `execute_command_in_pod()`, the two in `loading.py`, `AWS.eksctl()`) | critical | #1003 |
| Q2 | Complexity: `start_sut` (complexity 256, 917 lines), `work_benchmark_list` (149), `LoadingCoordinator.check` (91), `prepare_testbed` (87), `manage` (86, nesting 16), `hardware/cli.py main` (nesting 14). Splitting `work_benchmark_list()` is #959; the rest is not tracked | high | #959 in part |
| Q3 | God classes `Kubernetes` (API, kubectl, Prometheus, Ceph, dashboard, AWS) and `ExperimentBase` (CLI, workflow, results, summary, upload); the composition used in `configurations/` is not applied to them. Data clumps: `load_data_asynch` 19 parameters, `run_pod` 17, `create_manifest_job` 16 | high | open |
| Q4 | Swallowed errors in the evaluator: `evaluators/base.py:310` (unreadable log = "no known errors"), `:730` (broken individual `.config` drops the connection), `:865-868` (double `except: pass` drops tenant loading durations). `print(e)` without context: `clusters.py:3130`, `experiments/base.py:3671`. `clusters.py:554` goes on after "Could not connect to Kubernetes". `connections.config` uploads (`experiments/base.py:3912, 3949, 3986`) only logged at debug level. Broad `except Exception` also hides own `KeyError`/`TypeError` | medium | open |
| Q5 | Hygiene: about 68 commented-out code lines and `"""` blocks in `experiments/base.py` (around 3886-3920, one names an undefined `stderr`); 125 `getattr`/`hasattr` on attributes that always exist (e.g. `max_loading_minutes`); commands built by concatenation with `shell=True` and no `shlex.quote` (label values come from configuration); 552 prints vs. 177 logger calls | medium | open |
| Q6 | Lint leftovers and type checks | low | #960 |

Strengths to keep: no core→extension imports and no DBMS names in Python, both enforced by tests;
tests aimed at silent failures (`test_silent_malfunctions`, `test_loading_failure`, `test_cluster_outage`,
`test_sut_restarts`, `test_expected_metrics`, ...); outage budget, kubectl timeouts and stderr kept apart
from stdout in `clusters.py`; atomic reservation of the experiment code; comments that say why; small
median function.

Corrections to the report as given in the chat: ruff already runs in CI (#931) and diff coverage is
blocking (#957); "add ruff" there means only adding the complexity rules (C901) as a gate for new code.
