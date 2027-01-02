# `work_benchmark_list()` — Main Workflow Loop

`work_benchmark_list()` is the central orchestration method of a Bexhoma experiment.
It drives the full lifecycle of one or more DBMS configurations from startup through
benchmarking to teardown. The method is a single `while` loop that polls Kubernetes
state every `intervals` seconds and advances each configuration through a pipeline
of phases.

**Source:** `MainLoop.work_benchmark_list()` (`experiment.main_loop`) in [`bexhoma/experiments/main_loop.py`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/bexhoma/experiments/main_loop.py). The pseudocode simplifies the code; the method names are those of the code. A configuration delegates to its helpers: `config.lifecycle` (SUT, monitoring), `config.loader` (loading), `config.runner` (benchmarker jobs), `config.host` (volumes, restarts), `config.status` (pod states), see [Architecture](Architecture.md).

---

## Signature

```python
def work_benchmark_list(
    self,
    intervals: int = 30,
    stop_after_starting: bool = False,
    stop_after_loading: bool = False,
    stop_after_benchmarking: bool = False,
) -> None:
```

| Parameter | Default | Effect |
|---|---|---|
| `intervals` | `30` | Seconds to sleep between loop ticks |
| `stop_after_starting` | `False` | Exit after the SUT is up (phase 2) |
| `stop_after_loading` | `False` | Exit after data is loaded (phase 3) |
| `stop_after_benchmarking` | `False` | Leave SUT running after all benchmarks finish; do not tear down (phase 4) |

---

## High-level phase overview

```
┌─────────────────────────────────────────────────────────────────┐
│  Pre-loop                                                       │
│    • Check cluster monitoring health                            │
│    • Write experiment_dict JSON files for each config           │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  MAIN LOOP  (repeat every `intervals` seconds)                  │
│                                                                 │
│  Part A — for each configuration:                               │
│    Phase 1  Start SUT                                           │
│    Phase 2  Start monitoring (if needed)                        │
│    Phase 3  Wait for SUT health; start loading                  │
│    Phase 4  Submit benchmarker job(s)                           │
│    Phase 5  Collect SUT logs; stop / restart / mark done        │
│                                                                 │
│  Part B — for each configuration:                               │
│    Harvest completed benchmarker job pods (store logs, describe)│
│    On job success: call end_benchmarking(), delete job          │
│                                                                 │
│  Loop termination check                                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## Pseudocode

The loop itself only dispatches: every pass hands each configuration to
`_work_on_configuration()`, which calls the step of its phase. The state of a
pass (SUT pod counts, queued submissions, ready tenants, the next wait) is a
`LoopPass`.

```
FUNCTION work_benchmark_list(intervals, stop_after_starting,
                              stop_after_loading, stop_after_benchmarking):

    # ── Pre-loop ──────────────────────────────────────────────────────────
    _note_cluster_monitoring()      # cluster.components.monitor_cluster_exists
    _store_experiment_dicts()       # experiment_dict of each config as JSON

    intervals_wait = 0              # first pass is immediate
    WHILE do:
        wait(intervals_wait)
        IF _experiment_timed_out(start):     # --experiment-timeout
            RETURN                           # experiment removed
        loop_pass = LoopPass(intervals, _sut_pod_counts())

        # ── Part A: one step per configuration ───────────────────────────
        FOR each config IN self.configurations:
            IF NOT _work_on_configuration(config, loop_pass, ...):
                RETURN                       # experiment aborted
            IF fail_fast.stopped:            # -ff: a check after loading or at the end of a repetition failed
                RETURN                       # experiment removed

        FOR each tenant released by _release_tenant_rounds(loop_pass.tenants_ready):
            queue its round (_queue_round)
        run the queued submissions side by side (_submit_round: reset, then jobs)

        # ── Part B: harvest completed benchmarker jobs ───────────────────
        running, incomplete = _end_jobs_of_pass(loop_pass)   # -ff: checks after the jobs ended
        IF fail_fast.stopped OR fail_fast.check_runtime_failures():   # -ff
            RETURN                           # experiment removed

        intervals_wait = loop_pass.intervals_wait    # a step may have shortened it
        do = _loop_goes_on(running, incomplete, loop_pass.benchmark_submitted, ...)


FUNCTION _work_on_configuration(config, loop_pass):
    IF config.sut_removing:
        _sut_still_removing(config)          # old SUT of the previous repetition
        RETURN
    IF SUT is NOT running:
        _work_on_sut_not_running(config)     # Phase 1
        RETURN
    config.loader.check()                    # refreshes loading_started / loading_finished
    abort if loading has to be aborted or the init job of the cluster failed (_abort_loading_if_needed)
    IF NOT config.loading_started AND NOT _start_loading_when_ready(config):
        RETURN                               # Phases 2 and 3: still waiting
    abort if the load failed before it ran (loading_failed_fatal)
    IF loaded AND _has_rounds_left(config) AND _waits_for_monitoring(config):
        RETURN
    _store_init_job_pods(config)             # logs of ended init job pods
    IF tenant_per == 'container' AND NOT loaded:
        _start_tenant_phase(config)
    IF loaded:
        _work_on_loaded(config, loop_pass)   # Phases 4 and 5
    ELSE:
        _print_loading_progress(config)      # "is loading (n/m parallel loading jobs done)"


# ── Phase 1: start the SUT ───────────────────────────────────────────────
FUNCTION _work_on_sut_not_running(config, loop_pass):
    IF config.experiment_done: RETURN
    IF SUT is pending: print "is pending"; RETURN
    IF _sut_slot_free(config, loop_pass):    # -mse, -ms, max_sut_dbms; prints each cap that holds
        _start_sut_or_abort(config)          # config.lifecycle.start_sut()
        loop_pass.count_started_sut(config)  # counts for the configs after it in this pass


# ── Phases 2 and 3: monitoring, health, delay, then load ─────────────────
FUNCTION _start_loading_when_ready(config):
    IF _has_rounds_left(config) AND _waits_for_monitoring(config):
        RETURN False                         # starts monitoring if not pending
    IF _waits_for_health(config):            # SUT, then workers
        RETURN False
    IF config.loading_after_time is None:
        delay = _delay_prepare(config)       # delay_prepare of the DBMS, default 60 s
        IF delay > 0:
            config.loading_after_time = now + delay
            RETURN False
    ELIF now < config.loading_after_time:
        print "will start loading but not before <time>"
        RETURN False
    IF tenant_per == 'container':
        config.tenant_ready_to_load = True   # started with all tenants, see below
    ELSE:
        _start_loader(config)                # loader.start_exec(), and loader.start_pod() if loading_active
    RETURN True


FUNCTION _start_tenant_phase(config):        # tenant_per == 'container'
    IF NOT config.tenant_started_to_load:
        IF all tenants are ready to load:
            _start_tenants_loading()         # experiment-wide loader counters, then _start_loader() each
    ELIF NOT config.tenant_started_to_index:
        IF all tenants are ready to index:
            _start_tenants_indexing()        # index scripts of every tenant


# ── Phases 4 and 5: benchmark rounds, then stop or repeat ─────────────────
FUNCTION _work_on_loaded(config, loop_pass):
    IF _waits_for_health(config): RETURN
    IF _waits_before_benchmarking(config): RETURN   # delay_prepare after a start from a PVC
    IF _has_rounds_left(config) AND _waits_for_monitoring(config): RETURN
    IF _has_active_jobs(config):             # running, or succeeded but not ended yet
        RETURN                               # a round that did not start is skipped
    IF experiment_dict has a round left:
        IF tenant_per == 'container':
            loop_pass.tenants_ready[config] = _next_round_position(config)
            RETURN                           # released after the loop
        queue the round (_queue_round)       # counters, client += 1
    ELIF NOT _leaves_sut_running(config):
        _stop_repetition(config)
    ELSE:
        _keep_sut(config)


FUNCTION _stop_repetition(config):
    IF mode load: run a prepare-only benchmarker pod
    print "can be stopped"
    _store_sut_logs(config)                  # logs, previous logs, descriptions, restarts JSON
    config.lifecycle.stop_sut()
    config.num_experiment_to_apply_done += 1
    IF more repetitions remain:
        _prepare_next_repetition(config)     # reset; later passes wait for the old SUT
                                             # (_sut_still_removing), then Phase 1 starts it
                                             # again, so the caps are checked anew
    ELSE:
        config.experiment_done = True


FUNCTION _keep_sut(config):                  # last repetition, -ks yes
    print "can be stopped, but we leave it running" and the port-forward command
    IF this was the first client and repetitions remain:
        run a prepare-only benchmarker pod; mark the repetitions as done
    config.experiment_done = True


# ── Part B ───────────────────────────────────────────────────────────────
FUNCTION _end_jobs_of_pass(loop_pass):
    FOR each config, side by side: _end_finished_jobs(config)
        # store pods of finished jobs; for a succeeded (or terminally failed) job:
        # end_benchmarking(), delete job, config.host.check_volumes()
    an ended job shortens the next wait (_follow_up_wait)
    RETURN running (a job is listed), incomplete (a job has not succeeded)


FUNCTION _loop_goes_on(running, incomplete, benchmark_submitted):
    IF NOT running:
        RETURN NOT all configs are experiment_done
    do = benchmark_submitted                 # a new job may not be listed yet
    FOR each config:
        IF SUT is pending:                        do = True
        IF not yet loaded:                        do = True
        IF still has benchmark entries to submit: do = True
        IF more repetitions pending:              do = True
    IF incomplete:                                do = True
    RETURN do
```

---

## Key design decisions

### Single polling loop over a configuration list

All configurations (`self.configurations`) are advanced in the same loop tick.
Because each step returns as soon as the configuration has to wait, a configuration
that is blocked in an early phase simply skips all later phases without disturbing
the others.

### Separation of Part A (submit) and Part B (harvest)

The loop deliberately separates submission from harvesting within the same tick.
Part A never touches completed job objects; Part B never submits new jobs.
This avoids a race condition where a just-submitted job might be mistakenly
collected before its first pod is scheduled.

### `benchmark_submitted` guard

After submitting a job, the Kubernetes API may not yet return it from
`cluster.jobs.get_jobs()`. The `benchmark_submitted` flag of the pass forces at least one more
loop iteration before `_loop_goes_on()` can end the loop.

### SUT pod-count gating

When `max_sut` limits are configured (per-experiment and/or per-cluster), the
loop counts running and pending SUT pods each tick and defers `start_sut()` for
any configuration that would exceed the limit.

### Loading delay (`delay_prepare`)

Before loading begins, the loop enforces a configurable warm-up window (default
60 s after SUT start). The same window is re-applied before benchmarking when a
system was loaded from a pre-existing PVC and no explicit `loading_after_time`
was recorded.

### Tenant-per-container synchronisation

When `tenant_per == 'container'`, each tenant has its own SUT container, i.e. its
own configuration. The tenants share the cluster, so they are synchronised to run
side by side, like the tenants of one schema or database:

- **Schema and loading**: once its SUT is healthy and the loading delay has
  passed, a configuration does not load on its own; it only sets
  `tenant_ready_to_load`. When **all** configurations are ready, the loop starts
  loading in every container at once (`tenant_started_to_load`): the schema
  scripts (`initscript`, which also create schema or database) and, for
  loader-pod loading, the loader jobs. The experiment-level loader and generator
  counters are set to the loading pods of all containers together, so the loader
  pods of all tenants start their work at the same moment.
- **Indexing**: when its last data job has finished, a configuration sets
  `tenant_ready_to_index` instead of running its index script. When all are
  ready, the index scripts run in every container (`tenant_started_to_index`).
- **Client rounds and reset**: a configuration that could start its next client
  round (no jobs left, healthy, monitoring running) does not submit; it reports
  the round in this pass (`tenants_ready`). After the loop,
  `_release_tenant_rounds()` starts the round when every tenant that still runs
  it, or an earlier one, is ready; tenants that are done or have no further round
  are not waited for. All tenants of the round then submit in the same pass, side
  by side (`_submit_round()`): each runs its reset scripts (`-ar`) and then
  submits its jobs. So the resets run together, and no reset runs while another
  tenant still benchmarks. Readiness counts per pass: a tenant that is not ready
  in a pass (e.g. unhealthy) holds the others back. With more tenants than
  `max_parallel_steps`, the submissions, and so the resets, run in batches.
- **Benchmarking**: the benchmarker pods of all containers wait on an
  experiment-level counter, so the measured work of each round starts in all
  tenants at the same moment (see the pod synchronisation counters in
  `bexhoma/README.md`).

### Rounds

The rounds of a configuration are `config.experiment_dict["benchmarker"]`: a
list of client rounds, each a list of entries (`name`, `benchmarker`,
`template`, `parallelism`, `parameters`, `resetscript`, ...) that run side by
side. `add_benchmark_list([1, 2])` builds one round per element from the first
round's entries; a configuration without benchmarker entries runs no round.
`config.client` is the 1-based number of the next round; a configuration has
rounds left (`_has_rounds_left`) while `client` does not exceed the number of
rounds.

With monitoring (`-m`, `-mc`), the loop waits for it only while rounds are
left: before loading and before every round, not after the last round before
the SUT stops. A configuration without rounds (`-m start`, `-m load`) does not
wait for monitoring.

### Repetition (`num_experiment_to_apply`)

After all benchmarks of a single repetition are done, the SUT is stopped,
removed, reset (`client` back to 1), and restarted. The loop
continues until `num_experiment_to_apply_done == num_experiment_to_apply`.

---

## State flags per configuration

| Attribute | Set when |
|---|---|
| `loading_started` | `loader.start_exec()` is called |
| `loading_finished` | `loader.check()` confirms the load job completed |
| `experiment_done` | All repetitions of this configuration are complete |
| `client` | Incremented each time a benchmark job is submitted |
| `num_experiment_to_apply_done` | Incremented each time `lifecycle.stop_sut()` is called after a full benchmark sequence |

---

## Termination conditions

The loop exits (`do = False`) when one of the following is true:

1. No benchmarker jobs exist anywhere in the cluster **and** every configuration
   has `experiment_done = True`.
2. Benchmarker jobs were seen this tick, but after all continuation conditions of
   `_loop_goes_on()` are evaluated, none of them is still `True`.
