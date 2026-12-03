# bexhoma/

---

## clusters.py

### Overview

`clusters.py` is the Kubernetes cluster-management layer for Bexhoma.
It provides two public classes:

| Class | Role |
|---|---|
| `Kubernetes` | K8s cluster manager: API wrappers, component lifecycle, kubectl and pod exec |
| `AWS` | Extends `Kubernetes` with EKS nodegroup scaling via `eksctl` |

Parts of the cluster object are components of their own (package `cluster/`),
reached as attributes of the `Kubernetes` object. Callers use the component
directly; `Kubernetes` has no delegates for them.

| Attribute | Class | Role |
|---|---|---|
| `cluster.components` | `cluster.components.ClusterComponents` | Dashboard, message queue (its deployment), cluster-wide monitoring (`monitor_cluster_exists`), data and result directories: find, start, stop; stopping the SUT, monitoring, loading and benchmarking of an experiment; port forwards to the dashboard and the SUT |
| `cluster.api` | `cluster.api.ClusterApi` | Reads through the Kubernetes API, kubectl as fallback: names, labels and full objects (`list_*_full()`) of pods, deployments, StatefulSets, services, PVCs and jobs; pod phase, readiness, restart counts, containers, waiting reasons, scheduling; pod logs; storage classes, Ceph RBD images and Ceph metrics (cached per run); service endpoints; one request with the kubectl fallback (`_call_api()`, `API_NOT_CALLED`). `Kubernetes` keeps the connection, the writes and `get_nodes()` (overridden by `AWS`) |
| `cluster.exec` | `cluster.exec.ClusterExec` | kubectl in the context of the cluster (`kubectl()`, `kubectl_result()`, `kubectl_checked()`), commands in pods (`execute_command_in_pod()`, `execute_command_in_pod_api()` with its exec clients), uploads and downloads of files and folders, `kubectl describe` of pods and jobs, port forwards. The process helpers (`start_process()`, `run_kubectl()`, timeouts, outage handling) are module functions in `cluster/process.py` |
| `cluster.jobs` | `cluster.jobs.ClusterJobs` | Jobs of the experiments: list them and their labels and pods, read their status and terminal failure, delete them and their pods |
| `cluster.queue` | `cluster.queue.ClusterQueue` | Chunk queues, per-pod configurations and pod counters in the Redis of the cluster; the deployment of the message queue itself is `cluster.components.start_messagequeue()` |
| `cluster.archive` | `cluster.archive.ClusterArchive` | Pod/job descriptions, pod logs and manifest copies in the result folder of the experiment; bound to the experiment's code by `set_code()` |

Module-level helper: `to_unc(path)` — converts Windows drive paths to UNC
administrative share paths for `kubectl cp` on Windows.

### Class hierarchy

```
Kubernetes
└── AWS
```

`AWS` adds `self.cluster = self.context` (used as the EKS cluster name for `eksctl`).

### Constructor attributes

All instance attributes are declared in `Kubernetes.__init__`.  Key groups:

| Group | Attributes |
|---|---|
| Kubernetes API clients | `v1core`, `v1apps`, `v1batches` (set by `cluster_access()`) |
| Context / network | `context`, `contextdata`, `host`, `port`, `namespace`, `appname` |
| Config | `config` (dict, loaded via `ast.literal_eval()` from the cluster config file) |
| Folder paths | `yamlfolder`, `experiments_configfolder`, `resultfolder` |
| Experiment selection | `change_instance`, `instance_key`, `volume_key`, `volume`, `docker_key`, `docker`, `script_key`, `initscript` |
| Experiment catalog | `instance`, `instances`, `volumes`, `dockers` (set by `set_experiments()`) |
| Workload params | `resources`, `ddl_parameters`, `connectionmanagement`, `querymanagement`, `workload` |
| Monitoring flags | `monitoring_active`, `monitor_app_active`, `monitor_cluster_active` (`monitor_cluster_exists` is on `cluster.components`) |
| Experiment bookkeeping | `code`, `experiments`, `benchmark`, `queryfile`, `timeLoading`, `max_sut` |

### Key design decisions

| Decision | Reason |
|---|---|
| `eval()` for cluster config | Config files are Python dicts, not YAML/JSON; this is a legacy format |
| Kubernetes API errors trigger `cluster_access()` retry | Short-lived kubeconfig tokens expire; auto-refresh avoids manual re-auth |
| `kubectl` subprocess fallback | Some operations (create from file, exec, cp) are simpler as CLI calls than raw API |
| Cluster outages are waited out for `CLUSTER_OUTAGE_BUDGET_SECONDS` (5 min) on every path to the cluster: the API clients get a urllib3 `Retry` (exponential backoff, idempotent methods only for read errors), and `kubectl()`, `execute_command_in_pod()` and `run_kubectl()` (used by `load_data_asynch()` for its labels) retry on `is_cluster_connection_error()` | The API server is only reachable over a VPN that drops for a minute or so, and a flaky VPN also makes it reject permitted requests as `Forbidden`; pods inside the cluster keep running meanwhile. Unguarded, an unreachable server raised a urllib3 error none of the `ApiException` handlers catch (crashing the experiment loop), and failed `kubectl` calls were swallowed (a job never created, a "phase done" label or pod counter never written). Errors meaning the command never ran (including `create -f` failing to download the OpenAPI schema for validation) are always retried; a connection broken mid-command only where the command is safe to repeat — reset scripts pass `retry_interrupted=False`. A retried `create` answered with `AlreadyExists` counts as success, since manifests use fixed names. Not covered: the init/index scripts `load_data_asynch()` runs over `kubectl exec`, whose session ending is taken as the script finishing |
| `to_unc()` for Windows paths | `kubectl cp` on Windows requires UNC paths when the source is a drive-lettered path |
| `upload_file()`/`download_file()` pass `--retries {KUBECTL_CP_INTERNAL_RETRIES}` to `kubectl cp` itself, on top of their own outer cold-retry loop | kubectl's exec-based tar transport can truncate its own stdout stream mid-copy on larger payloads (`error: unexpected EOF` with kubectl's default of zero retries — see [kubectl#1425](https://github.com/kubernetes/kubectl/issues/1425)); kubectl's own `--retries` resumes the tar stream at the last byte offset instead of restarting the whole transfer, which the outer loop's fresh `kubectl cp` invocation does not do |
| `container = ''` override in `archive.store_pod_description` / `pod_description` | `kubectl describe pod` is not container-scoped; the parameter is kept for API symmetry |
| Double-retry pattern on `ApiException` | Reconnects token and retries once; no infinite loop risk because the retry passes the same explicit arguments |
| `archive._pod_label()` splices `number` (experiment_run) right after the experiment `code` in `store_pod_log()`/`store_pod_description()` filenames, not appended as a trailing suffix | Keeps the long-lived SUT pod's per-run log/describe captures on the same `<configuration>-<code>-<experiment_run>-...` positional convention job manifests and benchmarker/loader logs already use, instead of trailing the run number after Kubernetes' own pod-hash/random suffix — see `docs/AgentResultContract.md` |
| `archive.store_job_description()`/`job_description()` alongside `archive.store_pod_description()`/`pod_description()`; called from `LoadingCoordinator.check()` right before `jobs.delete_job()` | A Job's own `kubectl describe` Events list every Pod it ever spawned over its full lifetime (e.g. one that failed and was replaced under `backoffLimit`), which per-pod describes alone can miss if the failed Pod object is already garbage-collected by the time `check()` looks for it. `jobname` already encodes `experiment_run`/`data_job` via `generate_component_name()`, so unlike the pod-side methods no separate `number` splicing is needed |
| The API clients' token refresh hook is wrapped in `ThrottledTokenRefresh` (`cluster_calls.py`): it is passed on at most every 60 s, or when the token's JWT `exp` is less than 30 s away | The client treats a token as expired 5 minutes before its expiry, and the cluster's OIDC tokens live about 5 minutes, so the exec plugin (`kubectl oidc-login`) ran before every request: 0.55-0.8 s per request instead of 0.08 s (measured 2026-10-18). The client's hook registers itself again on each reload; the wrapper puts itself back in front. A token rejected anyway (401) is renewed by `cluster_access()` as before |
| Pod reads (`get_pod_status()`, `get_pod_containers()`, `get_pod_restart_counts()`, `get_pod_waiting_reasons()`) use one `read_namespaced_pod()` (`_read_pod()`) | Instead of listing every `app=bexhoma` pod of the namespace, or two kubectl jsonpath calls (1.6 s each). Same return values; without an API client, or when the API keeps failing (`POD_NOT_READ`), the old kubectl path runs |
| `execute_command_in_pod_api()`: exec through `kubernetes.stream` with its own client (`v1exec`) and a lock; only for commands safe to repeat (host probes, Redis `set`/`mset`/refill, `get`) | 0.26 s instead of 1.6 s per call, and no local shell: `$` reaches the pod as `$`. `stream()` swaps the client's request method while it runs, hence the separate client. Any failure (rejected handshake, broken connection, timeout) runs the command once more through `execute_command_in_pod()` with its outage handling; a 401 handshake renews the token and tries the API once more first |
| `upload_file()` creates a remote directory once per pod and container (again after a failed attempt) and runs `mv && test -s && echo UPLOAD_OK` as one exec; `upload_files()` uploads several files of one directory with one `kubectl cp` of a staging folder and one exec | 2 calls per file instead of 4, 2 for all of `run_pod()`'s files instead of 17. Readers still see the old or the new complete file (renames on the same file system); a failed rename is no longer mistaken for an upload when an older file is in place |
| `CALL_STATS` (`cluster_calls.py`) counts kubectl calls and API requests; `run_pod()`, `MetricFetchBatch.run()` and each pass of `work_benchmark_list()` print them | So the cost of a step is visible in the log, e.g. `submitted benchmarker job in 12.1s (3 kubectl calls 4.8s, 40 API requests 6.0s)` |
| Job describes are written as `{jobname}.describe.job.log`, not `{jobname}.describe.log` | Keeps them globbable apart from per-pod describes sharing the same jobname prefix; `report_writer.py`'s `files.md` lists pod and job describes under two separate, clearly labelled sections instead of one mixed list — see `docs/AgentResultContract.md` |

### `OLD_*` methods

Methods prefixed `OLD_` are deprecated legacy helpers kept for reference.
They are **not called** anywhere in the current codebase and should not be
relied upon in new code:

- `OLD_startPortforwarding` / `OLD_stopPortforwarding` — manual port-forward lifecycle
- `OLD_getChildProcesses` — psutil child enumeration (no-op body)
- `OLD__getTimediff` — pod/host clock-skew measurement
- `OLD_continueBenchmarks` / `OLD_runReporting` — legacy benchmarker flow
- `OLD_copyLog` / `OLD_copyInits` / `OLD_downloadLog` — legacy pod log copying

### Public name contract

Do **not** rename any public class, attribute, or method — they are referenced
by name from `configurations/`, experiment notebooks, and external scripts.
`testbed` no longer exists; it was merged into `Kubernetes` in v0.9.6.
Internal (local variable) names may be changed freely.

### Style conventions

- Every class and method carries a Sphinx-style `:param` / `:type` / `:return:` / `:rtype:` docstring.
- Logger calls use `self.logger.debug(...)` — no `print()` for debug output.
- `print()` is reserved for user-visible status lines (component start/stop).
- Label-selector construction follows the pattern `label = 'app=' + app; if len(x): label += ',x=' + x`.
- Retry loops always pass keyword arguments to avoid positional-order bugs on recursion.

---

## configurations/ (subpackage)

### Overview

`configurations/` is a subpackage that defines the DBMS configuration layer for Bexhoma
experiments via **composition**.  `configurations.py` no longer exists; import paths remain
the same (`from bexhoma import configurations`).

The module-level alias `configurations.default = SutConfiguration` is kept for backward
compatibility with all entry scripts.

### Files

| File | Contents |
|---|---|
| `__init__.py` | Re-exports all public symbols; defines `default = SutConfiguration` alias |
| `base.py` | `SutConfiguration` — the primary class; all `__init__` attributes, `set_*`/`patch_*`/`add_*` helpers, worker-naming methods, direct pod helpers |
| `status.py` | `ComponentStatus` — SUT/monitoring/loading readiness predicates |
| `host.py` | `HostProbe` — `get_host_*` and `check_volumes()` methods; probes run through `execute_command_in_pod_api()` (kubectl as fallback), `df`/`du` output is parsed in Python (no awk `$` that a local shell could expand), and the values that do not change while a pod lives (`STATIC_HOST_INFO`) are measured once per pod UID |
| `manifest.py` | `ManifestBuilder` — YAML template creation for loading/benchmarking jobs; module-level helpers `find_workloads`, `ensure_arg_pairs`, `patch_container` |
| `metrics.py` | `MetricsCollector` — Prometheus metric fetching |
| `loading.py` | `LoadingCoordinator` — loading pod lifecycle; module-level `load_data_asynch` thread function |
| `benchmarking.py` | `BenchmarkRunner` — benchmarker pod lifecycle (`run_pod()`) |
| `lifecycle.py` | `LifecycleManager` — SUT start/stop, monitoring, port-forward; contains `start_sut()` |

### Composition pattern

Each helper class is instantiated in `SutConfiguration.__init__` and holds a
`self._config` back-reference to the owning `SutConfiguration`:

```python
self.status  = ComponentStatus(self)
self.host    = HostProbe(self)
self.lifecycle = LifecycleManager(self)
self.loader  = LoadingCoordinator(self)
self.runner  = BenchmarkRunner(self)
self.metrics = MetricsCollector(self)
self.manifest = ManifestBuilder(self)
```

Call sites in `experiments/base.py` use the helper attributes:
`config.lifecycle.start_sut()`, `config.loader.start_pod(...)`, `config.runner.run_pod(...)`, etc.

### Branching attributes for DBMS-specific behaviour

Rather than monkey-patching methods in entry scripts, `SutConfiguration` provides
instance attributes that change the behaviour of existing methods:

| Attribute | Default | Effect when set |
|---|---|---|
| `worker_metric_strip_container` | `False` | `set_metric_of_config()` strips the `container="dbms"` PromQL filter (YugabyteDB) |

Worker StatefulSets of every DBMS are named `bx-<w|component>-<storage name>-<storage_label>`
by `get_worker_name()` (short: Kubernetes limits StatefulSet names to 52 characters,
Redis limits hostnames); the storage name starts with the DBMS abbreviation of the
cluster config (`dockers.<DBMS>.abbreviation`).

`statefulset_name` (declared in `__init__`, not new) causes `get_worker_pods()` to call
`cluster.api.get_stateful_set_pods()` and `get_worker_endpoints()` to return bare pod names.

Entry scripts set these attributes instead of defining `types.MethodType` monkey patches.

### Constructor attributes

All instance attributes of `SutConfiguration` are declared in `SutConfiguration.__init__`.
`reset_sut()` is called from `__init__` and resets a subset of attributes —
this is intentional; the attributes are still declared in `__init__` first.

Key attribute groups:

| Group | Attributes |
|---|---|
| Identity | `experiment`, `docker`, `configuration`, `code`, `appname`, `path`, `alias` |
| Templates | `dockertemplate`, `sut_template`, `jobtemplate_loading` |
| Scripts | `script`, `initscript`, `indexing`, `indexscript` |
| Component parameters | `resources`, `ddl_parameters`, `eval_parameters`, `storage`, `nodes`, `connectionmanagement`, `loading_parameters`, `sut_parameters`, `benchmarking_parameters` |
| Patch dicts | `loading_patch`, `benchmarking_patch` |
| Scaling | `num_worker`, `num_loading`, `num_loading_pods`, `num_tenants`, `tenant_per` |
| Monitoring flags | `monitoring_active`, `monitor_app_active`, `loading_active`, `loading_deactivated`, `monitor_loading`, `monitoring_sut` |
| Timing | `timeLoading`, `timeGenerating`, `timeIngesting`, `timeSchema`, `timeIndex`, `timeLoadingStart`, `timeLoadingEnd`, `loading_timespans`, `benchmarking_timespans` |
| State | `is_sut_ready`, `are_worker_ready`, `loading_started`, `loading_finished`, `experiment_done` |
| Deployment bookkeeping | `deployment_infos`, `statefulset_name`, `sut_service_name`, `sut_pod_name`, `volumeid`, `service` |
| Benchmark sequencing | `benchmark_list`, `benchmark_list_template`, `benchmarking_parameters_list`, `benchmarking_parameters_list_template`, `client`, `connection`, `current_benchmark_start`, `current_benchmark_connection` |
| DBMS branching | `worker_metric_strip_container` |
| Volume contents | `ddl_given`, `volume_check` (DDL and loading values of a reused volume, see `apply_volume_parameters()`) |
| SUT throttling | `max_sut_dbms` — max concurrent SUT pods with the same `dbms` label allowed in the cluster; `None` means no limit |

### Key design decisions

| Decision | Reason |
|---|---|
| `reset_sut()` called from `__init__` | Centralises the "no load yet" state so that the same method can be called to restart cleanly mid-experiment |
| `add_benchmark_list()` populates `benchmark_list` | The list is consumed as a queue during the benchmark sequence; the template copy allows future reconstruction |
| `storageConfiguration` local variable in several methods | Dict key `self.storage['storageConfiguration']` is a string; the local variable of the same camelCase name is intentional to match the dict key — do **not** rename the local variable without also renaming the dict key everywhere |
| YAML patching via `hiyapyco` | Deep-merges experiment-level patches onto the base job template without rewriting the template |
| `load_data_asynch` is a module-level function | It is executed in threads; making it a standalone function avoids holding a reference to `self` across thread boundaries |
| `load_data_asynch` takes a frozen `LoadTask`; `run_pod()`, `create_manifest_job()` and its wrappers take a frozen `JobSpec` | The same group of values (pod, scripts, labels; component, configuration, client, pod counts) was passed through by hand, 16–19 parameters each. `LoadingCoordinator.load_data()` builds one `LoadTask` and derives the tenants' tasks with `dataclasses.replace()`; frozen, so a thread cannot change what another one runs |
| `cluster.exec.kubectl()` returns output or `None`; `kubectl_result()` and `kubectl_checked()` say whether a command worked | `kubectl()` is for reads, where `None` is handled by each caller. A command that changes the cluster (`create -f`, a cleanup `delete`) goes through `kubectl_checked()`: a failure is printed and kept in `calls_failed`, which `ExperimentBase._record_runtime_gaps()` turns into the failed test `Cluster call: ...`; with `missing_ok`, deleting what is already gone counts as success. `get_pod_restart_counts()` returns `None` when kubectl cannot read the counts (unknown), `{}` only for a pod that is gone. Port forwards run without the kubectl timeout (`_port_forward()`), which would end them after 10 minutes |
| `load_data_asynch` reports failures through `on_failure`, and stops on `stop` | The labels of the SUT pod are its only way to report to the experiment loop. A label write kubectl rejects is retried `LABEL_WRITE_ATTEMPTS` times; after that, and on any exception, the thread calls `LoadingCoordinator.report_thread_failure()` instead of dying silently. `check()` and `wait_for_schema()` take the failure over (`take_thread_failures()`): lost pod labels end the load with `fail_loading_fatally()`, so the experiment aborts with that reason instead of waiting for `<phase>=True` for good; lost PVC labels are a loading failure, and the load goes on. `fail_loading_fatally()` sets `stop_threads`, so other loader threads of that load run no further script and stop waiting for earlier tenants |

### `OLD_*` methods

Methods prefixed `OLD_` are deprecated legacy helpers kept for reference.
They are **not called** anywhere in the current codebase:

- `OLD_prepare` — legacy per-config SUT startup
- `OLD_start` — legacy per-config data load

### Public name contract

Do **not** rename any public class, attribute, or method — they are referenced
by name from `experiments.py`, experiment notebooks, and external scripts.
Internal (local variable) names may be changed freely, **except** the camelCase
local variable `storageConfiguration` (see design decisions above).

### Style conventions

- Every class and public method carries a Sphinx-style docstring.
- `self.logger.debug(...)` for internal tracing; `print(...)` for user-visible status.
- All instance attributes are declared in `__init__` before first use, even those
  later overwritten by `reset_sut()` or `set_*` / `patch_*` helpers.
- Attribute comments use `#:` (Sphinx autodoc) so they appear in generated docs.

---

## Pod synchronization counters

All Kubernetes pods (generators, loaders, benchmarkers) synchronize their start using
Redis count-down counters before executing their workload.  The mechanism was redesigned
in issue #720 to eliminate race conditions between multi-configuration experiments.

### Semantics

Python initializes each counter to its target `N`.  Each pod decrements the counter by 1
on startup, then polls until the value is `<= 0`.  Using `<= 0` instead of `== 0` makes
the mechanism restart-safe: a restarted pod that decrements again drives the counter
further negative, but the wait condition is still satisfied immediately.

### Three counter levels

| Level | Scope | Key format |
|---|---|---|
| **Job** | All pods within one Kubernetes Job | `bexhoma-{type}-podcount-job-{CONNECTION}-{EXPERIMENT}` |
| **Round** | All benchmarker pods within one configuration's client round (e.g. query stream + refresh stream); all loader pods across every entry of one configuration's (single) loading phase (e.g. two parallel loading Jobs) | Benchmarker: `bexhoma-benchmarker-podcount-round-{EXPERIMENT_RUN}-{CLIENT}-{CONFIGURATION}-{EXPERIMENT}`; Loader: `bexhoma-loader-podcount-round-{CONFIGURATION}-{EXPERIMENT}` |
| **Experiment** | All pods of all configurations in the same phase; container tenancy only | `bexhoma-{type}-podcount-exp-{EXPERIMENT}` |

`{type}` is `benchmarker`, `loader`, or `generator`.  `{CONNECTION}` maps to
`self.configuration` / `$BEXHOMA_CONNECTION`.  `{EXPERIMENT}` maps to `self.code` /
`$BEXHOMA_EXPERIMENT`.

The benchmarker round counter key is unique per `(EXPERIMENT_RUN, CLIENT, CONFIGURATION, EXPERIMENT)`
quad. The `CONFIGURATION` segment scopes the counter to a single SUT so that benchmarkers of
different parallel configurations never share a round counter. The remaining fields prevent
stale values from one round affecting the next (the core fix for #720). The loader round
counter has no `EXPERIMENT_RUN`/`CLIENT` segment because loading has exactly one round per
`(CONFIGURATION, EXPERIMENT)` — unlike benchmarking, there is no `-ne`-style sweep that would
create multiple loading rounds to disambiguate.

Every loader entry's own job counter/messagequeue/per-pod-config keys are suffixed by the
entry's 1-based position (`data_job`) — **always**, even when `experiment_dict['loader']` has
only one entry, so concurrent Jobs with different pod counts never share countdown state. This
mirrors how the benchmarker side always includes `benchmark_run` in its job names/keys (e.g.
`PostgreSQL-1-1-1`) regardless of whether a refresh stream is active — no "only if there's more
than one entry" branch to forget on either the Python or the shell side. The same `data_job`
value is forwarded as `benchmark_run` when building the Job/pod name, and as the `BEXHOMA_DATA_JOB`
env var so the pod's shell script can reconstruct the identical suffix (default `1` via
`${BEXHOMA_DATA_JOB:-1}`, for standalone/manual invocations). The loader **round** counter itself
stays shared and unsuffixed (by design — see above), sized to the sum of `num_pods` across all
entries.

### Rules per pod type

**Benchmarker pods** always wait for all three counters, in order:

1. Job counter — unconditional.
2. Round counter — unconditional.
3. Experiment counter — only when `BEXHOMA_TENANT_BY=container`.

**Loader pods** wait conditionally on `BEXHOMA_SYNCH_LOAD > 0`, in order:

1. Job counter.
2. Round counter — always initialized by Python (even for a single loader entry, where it
   equals that entry's own job counter), so the pod script does not need to know how many
   loader entries exist.
3. Experiment counter — only when `BEXHOMA_TENANT_BY=container`.

**Generator pods** wait conditionally on `BEXHOMA_SYNCH_GENERATE > 0`
(TPC-H/TPC-DS) or `BEXHOMA_SYNCH_LOAD != 0` (YCSB, Benchbase):

1. Job counter.
2. Experiment counter — only when `BEXHOMA_TENANT_BY=container`.

The loader round counter is only waited on by the pod script that performs the actual
data-loading workload (the TPC-H/TPC-DS `loader.sh` scripts; the YCSB/Benchbase
`generator.sh` scripts, which perform the load themselves). The pure TPC-H/TPC-DS
data-*generation* step (`generator.sh`, gated by `BEXHOMA_SYNCH_GENERATE`) does not wait on
it, because that step can exit early when cached raw data already exists — a barrier placed
there could hang forever waiting for a peer that skipped its own decrement.

The experiment counter for generators uses the `generator-podcount-exp` key;
for loaders (including the YCSB generator which does `ycsb load`) it uses the
`loader-podcount-exp` key.

### Python initialization points

| Counter | Method | Value |
|---|---|---|
| Loader job counter | `configurations/loading.py::LoadingCoordinator.start_pod()` | Per-entry `num_pods` |
| Loader round counter | `configurations/loading.py::LoadingCoordinator.start_pod()` | Sum of `num_pods` across every entry in `experiment_dict['loader']` |
| Generator job counter | `configurations/loading.py::LoadingCoordinator.start_pod()` | Per-entry `num_pods` |
| Benchmarker job counter | `configurations/benchmarking.py::BenchmarkRunner.run_pod()` | `parallelism` |
| Benchmarker round counter | `experiments/base.py::_queue_round()`, for every configuration and round | Sum of `parallelism` across the entries of this configuration's round |
| Loader/generator experiment counter | `experiments/base.py::work_benchmark_list()` when all container-tenancy configs are ready to load | Sum of loader pod counts (across all entries) across all active configs |
| Benchmarker experiment counter | `experiments/base.py::_queue_round()` at `config.client > self.client`, when `self.tenant_per == 'container'`; the rounds of all container tenants are queued in the same pass (`_release_tenant_rounds()`) | Sum of the round counters of all configurations for this round |

The loader and generator experiment counters are both initialized to `total_loading_pods`
so that each key can be independently decremented by its own pod type without one type's
counter interfering with the other's.

### Multiple parallel loading Jobs and finalization

With more than one `experiment_dict['loader']` entry, several loader Kubernetes Jobs run
concurrently for the same configuration. `LoadingCoordinator.check()` (`configurations/loading.py`)
tracks how many of them have finished via a `num_data_jobs_ready` label on the SUT pod,
incremented once per finished Job. Only the Job whose increment reaches `num_data_jobs`
(`len(experiment_dict['loader'])`) writes the terminal `data=True` label and triggers the
index-phase kickoff; earlier finishers only clean up their own pods/logs. This is safe without
Redis (a plain label patch, `cluster.label_pod()`) because a single orchestrator process is the only
writer of that label — unlike the pod-to-pod counters above, which coordinate genuinely
independent processes and therefore need Redis's atomic `decr`.

### Chunk-assignment queue (separate from the counters above)

Each loader entry's parallel pods also need a *unique* 1..`entry_parallelism` chunk index
(which physical data partition/pod each one loads), handed out via a Redis list at
`bexhoma-loading-{CONFIGURATION}-{EXPERIMENT}-{EXPERIMENT_RUN}-{DATA_JOB}`
(`LoadingCoordinator.start_pod()`, populated with `RPUSH` via `cluster.queue.fill_messagequeue()`;
each pod's `generator.sh` claims its index with `LPOP`). A same-keyed
`...-config-{i}` entry per pod (`SutConfiguration._push_pod_configs()` /
`cluster.queue.set_messagequeue_values()`) optionally carries per-pod parameter overrides.

Unlike the podcount counters above, this queue is populated with `RPUSH` (append), not `SET`
(overwrite) — so it is **not** naturally idempotent across repeated calls with the same key.
The key **must** include `EXPERIMENT_RUN`, unlike the round/job counters, because loading is
redone from scratch for every `experiment_run` in a repeat-run sweep (a fresh SUT pod is
deployed per run — the counters' "loading has exactly one round per (CONFIGURATION,
EXPERIMENT)" assumption above does not hold across runs). `start_pod()` fills the queue via
`cluster.queue.fill_messagequeue()`, which clears any leftover entries and pushes
1..`entry_parallelism` in one exec (`refill_messagequeue()`), and verifies that the
returned list length matches exactly. A wrong length is retried from a cleared queue
(`MESSAGEQUEUE_FILL_MAX_ATTEMPTS` attempts, `MESSAGEQUEUE_FILL_RETRY_SECONDS` apart,
`cluster/queue.py`) before raising `RuntimeError` — a failed exec whose reply was lost,
e.g. from a brief VPN drop, would otherwise leave the queue short by one entry, and the
unlucky pod's `LPOP` would come back empty. The benchmarker queue
(`bexhoma-benchmarker-{CONNECTION}-{EXPERIMENT}`, filled by `BenchmarkRunner.run_pod()`)
goes through the same method. `generator.sh` treats that
as fatal (`exit 1`) rather than defaulting `BEXHOMA_CHILD` to a fixed value, which used to
silently duplicate another pod's chunk (and leave some other chunk never loaded at all).

This same queue/config-key format is shared by every workload with a parallel loading phase
(`images/tpch`, `images/tpcds`, `images/benchbase`, `images/ycsb`) — their `generator.sh` (and,
for TPC-H/TPC-DS, each DBMS-specific `loader.sh`, which independently reconstructs the
`...-config-{i}` key to read its own per-pod overrides) must stay byte-for-byte in sync with
this Python-side key format.
