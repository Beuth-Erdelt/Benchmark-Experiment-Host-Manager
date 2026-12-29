# Quality audit 2026-12-29

Audited: `feature/pgduckdb-parquet-s3` at `8ead24fa` (version 0.14.4). `dev` had 20 commits
that this branch lacks, so Doris (#1154) and other recent merges are not covered. Previous audit: 2026-11-29 at `76e71bf5`
([plan-quality-audit.md](plan-quality-audit.md), section 2). Report only: no code was changed and nothing ran on the cluster.

## 1. Summary

The structure is much better than a month ago. `Kubernetes` is split up (127 methods to 23), the most complex function went from
256 to 26, and most failures of a run now end as a failed test. What is left is concentrated in four places:

1. **Loading times per tenant are wrong or not comparable**, and nothing in the summary shows it (F1, F2).
2. **Limits that do not limit**: kubectl timeouts have no effect on Windows, the most used exec call has no timeout, and
   several start waits never end (F3, F4, F7).
3. **Results of calls that nobody checks**: worker scripts, labels, Secrets, counters (F5, F6, F12, F13).
4. **Error paths that make things worse**: a 404 on delete, a rejected token or non-UTF-8 output ends the run (F8-F10).

A search of all 671 issues found none for F1-F18. Q4 and Q5 of the previous audit had no issue either.

The findings are now tracked as issues:

| Findings | Issue |
|---|---|
| F1 | #1159 |
| F2 | #1160 |
| F15 | #1161 |
| F3, F4, F9, F10 | #1162 |
| F5, F6, F12, F13 | #1163 |
| F7, F11 | #1164 |
| F14 | #1165 |
| F8, F16, L1, L2 | #1166 |
| F17 | #1167 |
| F18 | #1168 |
| L3-L16 | #1169 |
| M1-M8 | #1170 |

How each finding was checked is stated with it: *reproduced* (run against the real code with a faked cluster),
*measured* (tool output or stored logs) or *read* (from the code only).

## 2. Findings

### High

**F1. Loading times per tenant are mixed across configurations and repetitions** (new, reproduced)
`bexhoma/evaluators/base.py:850-885`, used at `:907-924`

- `_get_tenant_loading_from_logs()` reads every `bexhoma-loading*.sensor.log` of the folder and keeps the maximum per
  tenant number. Configuration and repetition in the file name are ignored.
- The table is then grouped without the configuration (`:924`), so the rows of several configurations are merged into one.
- Scenario: schema or database tenancy, two configurations with two repetitions. PostgreSQL loaded in 100/101 s and
  110/111 s, MySQL in 500-521 s. The table shows 520/521 s for both PostgreSQL repetitions, and
  MySQL is missing: 4 rows instead of 8.
- Affects `time_ingest`, `time_load` and `Throughput [SF/h]` in the summary and in the collectors. No test covers this
  function and no summary test notices the error.
- Fix: select the logs by configuration, code and repetition, as `extract_job_timing()` does by job name, and add
  `configuration` to the grouping. Add a test with two
  configurations and two repetitions. Re-evaluate published multi-tenant results.

**F2. `time_load` means something else for container tenancy than for schema and database tenancy** (new, measured)
`bexhoma/evaluators/base.py:916-919`

- For schema and database tenancy, `time_load` is overwritten with the ingest time of the pod. For container tenancy it
  is the whole load. The three tenancy types are compared by this column and by the throughput derived from it.
- Stored example logs in `logs_tests/` (`docs_benchbase_postgresql_collector_tenants_*.log`):

| Tenancy | preload | ingest | postload | `time_load` shown |
|---|---|---|---|---|
| container, tenant 0 | 7 | 27 | 8 | 42 (sum) |
| database | 13 | 28 | 13 | 28 (ingest only) |
| schema | 16 | 29 | 14 | 29 (ingest only) |

- The docstring describes the behaviour, so it may be intended. It still makes container tenancy look slower than it is.
- Fix: decide on one meaning. Either add the shared preload and postload to each tenant, or leave `time_load` empty and
  derive the throughput from `time_ingest` for all three types.

**F3. Timeouts of kubectl do not end kubectl on Windows** (new, reproduced)
`bexhoma/cluster/process.py:344-355`, `bexhoma/cluster/exec.py:142-153`, `bexhoma/clusters.py:683`

- With `shell=True` only the shell is killed. `communicate()` then waits for kubectl itself. A call with a timeout of
  2 s returned after 15.8 s, when the fake kubectl ended on its own. A kubectl that hangs blocks the run forever.
- The documented retry after a hang cannot happen on any platform: the default timeout is 600 s, the outage budget 300 s.
- Fix: pass an argument list without a shell, or kill the process tree. Start a new budget after a timeout.

**F4. `execute_command_in_pod()` has no timeout** (new, read)
`bexhoma/cluster/exec.py:252-259`

- It is used for nearly everything in pods, including short commands (`mkdir`, `test`, `redis-cli`, `du`), and is the
  fallback of the API path, which does have a timeout.
- Scenario: a node disappears during an exec. The main loop is blocked, so `-et`, `-lt` and `-lit` are not checked either.
- Fix: a `timeout` parameter with a short default; long scripts and metric fetches pass their own.

**F5. Scripts on worker pods can fail without a trace** (new, reproduced)
`bexhoma/configurations/loading.py:1462-1491`, `:1564-1571`, `:1669`

- An exception in a `run_in_pod` thread, e.g. a failed upload, only ends the thread. The output is still
  "ran on 2 worker pods", `workers_failed` stays empty and the reset is labelled as successful.
- Scenario: Dragonfly or Redis cluster with `-ar`; the upload of the reset script fails on one worker. The round runs on
  a state that was not reset, and all tests pass.
- During loading, a script that ran and failed is caught (`Init scripts without errors`). A script that never ran on
  *some* workers is not: one log from any worker is enough for `init_scripts_not_run()`.
- "No worker pods found" also returns 0 and counts as success for a reset.
- Fix: catch the exception in the thread and add `<script> (<pod>)` to `workers_failed`; treat missing worker pods as a
  failure; let `load_data()` add `workers_failed` to `loading_failed`; expect one log per worker.

**F6. A lost label leaves loading unfinished** (new, read; same kind as #1003, which covered only the loader threads)
`bexhoma/configurations/loading.py:1098`, `:1209`

- The SUT pod's labels are the state of the loading phase. The result of `label_pod()` is ignored for `data=True` and for
  `num_data_jobs_ready`, after the finished job was already deleted. Nothing sets the label again.
- Scenario: the write is rejected once. The configuration stays "loading" until `-lt`, or until `-lit` reports it as idle,
  which is the wrong reason. Without either, it never ends.
- Fix: check the result, retry, then use `fail_loading_fatally()`. Delete the job only after the label is written.

**F7. Waits at the start never end** (new, read)
`bexhoma/cluster/components.py:105, 181, 221, 240, 260` (also `:307, :327`), `bexhoma/clusters.py:806` (AWS)

- The result of `create_object_from_file()` is ignored. The loop then waits silently until the pod runs.
- Scenario: the dashboard image cannot be pulled, the quota is used up, or the volume claim is rejected. The program
  prints "is starting..." and stays there. `--experiment-timeout` is not active yet at this point.
- Fix: one helper with a limit that prints the waiting reason of the pod. `get_pod_waiting_reasons()` and
  `get_pod_unschedulable()` already exist.

### Medium

**F8. A 404 on deleting a StatefulSet or Service ends the run** (new, reproduced)
`bexhoma/clusters.py:482-494`, `:579-592`

- `delete_pod()` treats "already gone" as success; these two do not. Result: 152 calls, about 5 minutes of retries, then an
  `ApiException` that ends the experiment.
- Scenario: the answer to the first delete is lost, or someone else removed the object. The clean-up of a Garage whose
  Service was never created (`cluster/garage.py:166-170`) also runs into this and hides the original error.
- Fix: 404 counts as success, as in `delete_secret()`.

**F9. A permanently rejected token causes endless recursion** (new, reproduced)
`bexhoma/cluster/exec.py:157-162`

- The docstring says "retried once". With a constant `Unauthorized` there were 994 attempts, more than 30 minutes of
  waiting, then `RecursionError`. `execute_command_in_pod()` does the opposite: no new token at all.
- Fix: one loop with a fixed number of token renewals, shared by both.

**F10. Output that is not UTF-8 breaks loading** (new, reproduced for the helper, read for the thread)
`bexhoma/cluster/exec.py:261-267`, `bexhoma/configurations/loading.py:249-254`

- The helper returns bytes, and `script_failed()` then raises `TypeError`. In the loader thread, a `UnicodeDecodeError`
  marks the load as failed, possibly after hours. One Latin-1 character in a DBMS message is enough.
- Fix: decode with `errors='replace'` everywhere; `decode_output()` exists.

**F11. A round can wait forever for its pods** (new, read)
`bexhoma/cluster/queue.py:101, 146`, `bexhoma/experiments/main_loop.py:336-340`

- `set_pod_counter()` does not check for `OK`. If the counter cannot be read (`None`: key missing, Redis restarted), the
  15-minute rule never applies. That is deliberate for a single failed read, but it also holds if every read fails. The pod scripts wait on Redis without a limit and do not repeat a failed `decr`.
- Fix: verify the write, treat a counter that stays unreadable as "not started", limit the wait in the scripts.

**F12. Container tenancy: benchmark on a database without indexes** (new, read)
`bexhoma/experiments/main_loop.py:1181-1184`

- If the upload of the index scripts fails, the error is printed and loading is set to finished. The normal path
  (`loading.py:1231-1237`) records a fatal failure for the same error.
- Fix: use the same handling in both places.

**F13. The Secret of a SUT is created without checking** (new, read)
`bexhoma/configurations/lifecycle.py:1122, 1146`, `bexhoma/clusters.py:532-558`

- `apply_secret()` renews the token after an error, does not send the request again and returns `False`. Both callers
  ignore that. The pods then wait for a Secret that never comes. The object storage code works around it with its own
  three attempts (`cluster/object_storage.py:208-218`).
- Fix: move the retry into `apply_secret()` and raise if it fails.

**F14. `bexhoma stop -c <DBMS>` stops the loading of all experiments** (new, reproduced)
`bexhoma/scripts/experimentsmanager.py:193`

- SUT, monitoring and benchmarker are stopped for the given connection; `stop_loading()` is called without it. All loading
  jobs in the namespace are deleted, including those of colleagues. A snapshot test
  (`tests/snapshots/experimentsmanager/stop-connection.txt:6`) records this as expected.
- Fix: pass `configuration=connection`. Consider a confirmation for `bexhoma stop` without any filter.

**F15. The result folder can name the wrong bexhoma version** (new, reproduced)
`bexhoma/experiments/base.py:661`

- The workload text uses `version('bexhoma')`, the *installed* package. Images, reports and the recorded call use
  `bexhoma.__version__`. When run from a checkout with an older installation, they differ: here 0.14.3 was recorded for 0.14.4.
- It also makes 9 tests in `tests/test_job_manifest_golden.py` fail on such a machine.
- Fix: use `bexhoma.__version__` everywhere.

**F16. A missing manifest ends the program with exit code 0** (new, reproduced)
`bexhoma/clusters.py:612-613`

- `exit()` without a code reports success to scripts and to `bexhoma run`. Fix: raise `FileNotFoundError`.

**F17. Swallowed errors in the evaluator** (unchanged, Q4 of the previous audit, no issue)
`bexhoma/evaluators/base.py:304-313, 739-747, 872-884`, `bexhoma/clusters.py:214-215`

- An unreadable log counts as "no known errors", a broken `.config` drops the connection, and unreadable sensor logs drop
  tenant times. "Could not connect" gives no reason, and the program continues with clients that are `None`.
- Fix: catch specific exceptions and record a warning or failed test.

**F18. Packages used but not declared** (new, measured)
`requirements.txt`

- `yaml`, `pandas`, `tabulate` and `matplotlib` are imported by `bexhoma/` but only installed because other packages need
  them. `boto3` is used only in the dashboard pod, which is worth a comment.
- Fix: declare the four. A small test can compare imports with the requirements.

### Low

| # | Place | Finding |
|---|---|---|
| L1 | `configurations/metrics.py:437-440` | Unknown type of application metrics: the message itself raises `KeyError: 'metrics'` instead of being printed (reproduced) |
| L2 | `cluster/api.py:443` | `get_pvc()` loses the `pvc=` filter on a retry. Known follow-up in the plan, no issue |
| L3 | `cluster/api.py:748-749` | `get_pvc_status()` returns `spec` instead of `status` when no name is given (documented, but a trap) |
| L4 | `configurations/loading.py:1687-1689` | Template without `loadData`: loading counts as started, but no label ever comes |
| L5 | `loading.py:879, 1568, 1576, 1674`, `benchmarking.py:159`, `metrics.py:224` | `pods[0]` raises `IndexError` if the SUT pod is gone; an error in one configuration ends all of them |
| L6 | `cluster/components.py:428, 478` | Port forwards listen on `0.0.0.0`, so a DBMS with a default password is reachable from the network. Default to `127.0.0.1` |
| L7 | `scripts/experimentsmanager.py:393` | Jupyter is started on `0.0.0.0` with `allow_origin *` |
| L8 | `cluster/jobs.py` | `delete_job_pods()` with no match sends `DELETE .../pods/`, the whole collection. No caller reaches this today; refuse empty names |
| L9 | `configurations/lifecycle.py:1347` | The check for init containers reads the wrong list (the comment says so); fails with more init containers than containers |
| L10 | `cluster/queue.py:53` | Hard-coded name of an old message queue pod as fallback |
| L11 | `cluster/components.py:129-135` | Prometheus check: UTC time without a zone is converted as local time, so the window is off by the UTC offset. Harmless today, as only the HTTP status is read |
| L12 | `configurations/host.py:381-395` | `get_time_diff()` has no caller and calls `date` in a way that does not work on Windows. Remove |
| L13 | `images/*/benchmarker.sh` | All five end with `exit 0` whatever the tool returned. The summary tests catch missing results, but Kubernetes never repeats the pod. In BenchBase, "Unknown benchmark" also exits 0 (`:227`) |
| L14 | `images/tpch_refresh/loader_clickhouse`, `loader_starrocks` | No `BEXHOMA_INGEST` lines, unlike the other seven refresh loaders |
| L15 | `configurations/lifecycle.py:504-512, 905-930` | YAML errors are printed, then the code goes on without the parsed manifest and fails with an unrelated error |
| L16 | `benchmarks/dbmsbenchmarker/collector.py:22` | The exported `map_index_to_queryname()` always raises `NameError`: nothing in this module sets `query_properties` (reproduced). It has no caller; remove it |

### Maintainability

- **M1. Print instead of logging** (Q5, improved): 453 prints, 254 logger calls, of which 244 are `debug`. Warnings and
  errors cannot be filtered or collected.
- **M2. Type checks cover 16 of 129 files.** They pass there. The whole package gives 355 errors in 54 files. A few are worth
  a look (`failure_timeline.py:154-177` compares with `None`); 13 come from the global `query_properties` in
  `dbmsbenchmarker/evaluator.py` and `collector.py`. That global is set by several methods and read by a function, so
  titles depend on call order. Pass it as a parameter.
- **M3. Start-up code is repeated**: 11 scripts in `images/` carry the same code for queue, barrier and pod configuration.
  They are consistent today. A shared file or a test that compares the blocks would keep them so.
- **M4. The entry functions are now the longest ones**: `ycsb/cli.py run` 222 lines, `tpch/cli.py run` 216.
- **M5. Tests depend on the machine**: 34 tests fail if `bash` on `PATH` is the Windows WSL stub without a distribution.
  Skip them if `bash -c true` fails.
- **M6. Images**: 21 Dockerfiles still use `alpine:3.15`, which no longer gets security fixes, next to 3.20 and 3.22. The message queue
  uses `redis` without a version (`deploymenttemplate-bexhoma-messagequeue.yml:28`), so two runs may use different ones.
  8 of 152 Dockerfiles set a `USER`.
- **M7. Workflows**: `draft-pdf.yml` uses an action from `@master` and `checkout@v2`. Pin both.
- **M8. Repository size**: notebooks with stored output in `dev/`, `TPCTC23/` and `notebooks/` take up to 12 MB each.

## 3. Metrics

| Metric | 2026-11-29 | 2026-12-29 |
|---|---|---|
| Lines / functions in `bexhoma/` | 39,841 / 1,124 | 48,616 / 1,576 |
| ruff C901 / PLR0912 / PLR0913 / PLR0915 | 71 / 51 / 46 / 43 (211) | 78 / 51 / 53 / 36 (218) |
| Highest complexity (tools differ, see below) | 256 `start_sut` | 26 `build_summary_header` |
| Functions > 100 / > 200 lines | 41 / 14 | 32 / 2 |
| Largest classes (methods / lines) | `Kubernetes` 127 / 3,495; `ExperimentBase` 124 / 4,291; `SutConfiguration` 70 / 1,639 | `ExperimentBase` 113 / 2,982; `SutConfiguration` 75 / 1,717; `MainLoop` 53 / 1,371 |
| `Kubernetes` methods | 127 | 23 |
| Broad `except` / of these only `pass` or `continue` | 49 / 9 | 65 / 5 |
| `print()` / logger calls | 552 / 177 | 453 / 254 |
| `shell=True` / `subprocess.run` without timeout | not recorded | 6 / 3 (the 3 start child programs of the CLI) |
| Core imports from `benchmarks.<name>` | 0 | 0 |
| ruff with the project rules | not recorded | no findings |
| mypy, 16 listed files / whole package | not recorded | 0 / 355 errors |
| shellcheck, 225 scripts | not recorded | 1 error (in `dev/`), about 155 warnings, mostly unused variables and unchecked `cd` |
| Unit tests | 1,769 passed, 13 skipped | 2,783 passed, 25 skipped, 43 failed on this machine, all explained below |

- ruff measured the new complexity values, an ad-hoc script the old ones, which counted slightly higher. The size of the
  drop does not depend on that. Relative to the code size, all four ruff counts went down.
- The number of broad `except` went up by 16, but fewer of them do nothing (5 instead of 9).

**Tests.** All 171 test modules ran in fresh clones on Windows (Python 3.14.2), in five parallel parts. 43 tests failed, for two reasons:

- 34 tests found the Windows WSL stub as `bash` (M5).
- 9 snapshot tests found an installed bexhoma 0.14.3 next to the code of 0.14.4 (F15).

The six affected test modules pass completely with a working bash and matching package metadata (148 passed). The slowest part is
`test_collector_validations.py` with 14 of the 18 minutes on the busy machine; its nine cases are independent and could
run in parallel. Tests that need Docker (Garage, Parquet in S3) are skipped locally and run only in CI. No CI result was
looked up for exactly this commit; recent runs on `dev` were green.

## 4. Compared with the previous audit

| Step | State |
|---|---|
| Q1 control path (#1003) | Fixed as planned. F3-F7 are the same kind of problem in places that were not covered |
| Q2 complexity (#1014, #959, #1047) | Fixed. One function above the limit is left (`build_summary_header`) |
| Q3 god classes (#1015, #1052) | Fixed for `Kubernetes`. `ExperimentBase` is smaller but still the largest class |
| Q4 swallowed errors | Open, no issue (F17) |
| Q5 hygiene | Partly better (prints, long functions), no issue (M1) |
| Q6 lint and types (#960) | Lint is clean; types cover 16 files (M2) |

## 5. Strengths to keep

- Loaders compare row counts, report each file and fail the pod (#848). An empty queue stops a pod instead of
  silently loading a part twice.
- The summary checks each run from several sides: missing or duplicate pods, runs that ended early, missing metrics, SUT
  restarts, replaced pods, reused volumes. This is why several findings above are only medium.
- Fail-fast stores the evidence before it removes anything.
- Object storage is a good model for the rest: every wait has a limit, a failed read is never taken as "does not
  exist", keys are kept out of logs and files.
- Snapshot tests of manifests and of the main loop made the large refactoring possible.
- CI has a complexity limit, required coverage of changed lines, type checks and Python 3.10 to 3.14.

## 6. Recommended order

1. **Correct numbers:** F1, F2, F15. Small changes. Check published multi-tenant results afterwards.
2. **Small fixes, one pull request:** F8, F12, F13, F14, F16, L1, L2.
3. **Worker scripts and labels:** F5, F6. They need tests with a failing cluster call.
4. **One way to run commands with a limit:** F3, F4, F9, F10 together, as they touch the same two files.
5. **Waits with a limit:** F7, F11.
6. **Evaluator errors:** F17, then F18 and the rest as time permits.

## 7. What was not checked

- No cluster run. Findings marked *read* were not seen in a real run.
- Read completely: the cluster layer, loading, benchmarking and status, main loop, fail-fast, metric fetching and
  the experiments manager. Read in parts: `experiments/base.py`, `lifecycle.py`, `configurations/base.py`, the evaluators, `publish.py`.
- Only covered by tools and searches: `environment.py`, `spec.py`, `export/`, the collectors, `agent/`, most
  loader and generator scripts, the DBMS scripts in `experiments/`, and the text of the documentation.
- DBMS-Benchmarker is a separate project and was not audited.

## 8. Proposed section for plan-quality-audit.md

Not written to the plan. If you agree, insert this after section 2:

```text
## Audit 2026-12-29 (`8ead24fa`)

Report: dev/quality-audit-2026-12-29.md. Scope: bexhoma/ (129 files, 48,616 lines, 1,576 functions), plus shell
scripts, templates, images and CI by tools and samples. Metrics: section 3 of the report.

| Step | Finding | Priority | State |
|---|---|---|---|
| R1 | Loading times per tenant: mixed across configurations and repetitions (F1), time_load not comparable between tenancy types (F2); recorded version (F15) | high | #1159, #1160, #1161 |
| R2 | Commands with a limit: kubectl timeout without effect on Windows, exec without timeout, token recursion, non-UTF-8 output (F3, F4, F9, F10) | high | #1162 |
| R3 | Unchecked results: worker scripts, loading labels, SUT Secrets, index upload with container tenancy (F5, F6, F12, F13) | high | #1163 |
| R4 | Waits without a limit: start of components, pod counter (F7, F11) | high | #1164 |
| R5 | Small fixes: 404 on delete, stop -c, exit code of a missing manifest, L1, L2 (F8, F14, F16) | medium | #1165, #1166 |
| R6 | Swallowed errors in the evaluator (F17, was Q4) | medium | #1167 |
| R7 | Undeclared packages, logging, type coverage, images (F18, M1-M8, was Q5) | low | #1168, #1169, #1170 |

For the next audit: use ruff for complexity, keep the counting script, state the audited commit, and run the
tests with matching package version and a working bash.
```
