# contract_catalog.yml — design rationale and provenance

This file is **not** required to build a valid `experiment.yml`.
`contracts/contract_catalog.yml` is fully self-contained on its own: every
field an agent needs — including the full `experiment.yml` top-level shape
and the `resources:` quantity format — is encoded as actual parseable YAML
data in that file (its `catalog_concepts:` and `experiment_schema:` keys),
not as comments. Nothing in `contract_catalog.yml` should ever require
reading this document, or any other file, to construct or hand-check a
valid `experiment.yml` against it — the only other files an agent needs are
`environment.yml` (cluster-specific facts: which nodes/storage classes
actually exist) and `contract_result.yml` (what a completed run's result
folder contains).

This document exists purely for human maintainers: the *why* behind the
choices baked into the contract, its provenance, and pointers to the wider
design history that produced it.

## Status and provenance

`contracts/contract_catalog.yml` is active and consumed by `bexhoma/spec.py`
(`validate_experiment()`, `build_argv()`), `validate_experiment.py`, and
`experiment.py`'s catalog-driven dispatch. It was promoted out of `dev/`
once it graduated from exploratory prototype to the real input contract
those consume.

Its scope is narrowed to the TPC-H/PostgreSQL/PgDuckDB slice chosen for the
first implementation, plus a basic YCSB/PostgreSQL workload (see below) —
see `dev/Design-Catalog-Contract.md` for the full
design rationale, the complete (all-workload, all-system) breadth pass this
was extracted from, and open questions.

## Two catalog concepts kept intentionally separate

- `workloads:` — what to run (params, loading behavior, physical-design
  semantics)
- `systems:` — what to run it on (server knobs, physical-design support,
  profiles)

## `derive:` expression language

Deliberately minimal: arithmetic over exactly `{memory_limit, cpu_limit,
storage_class, scaling_factor, clients}` — no functions, no conditionals. A
profile's `knobs:` are literal values an expert chose; `derive:` is only
for the handful of quantities that should scale with an experiment's own
resource limits. Richer than plain arithmetic and the catalog stops being
writable by the people who hold the tuning knowledge; forcing every knob
into a formula would invent false precision most of them never had.

## `physical_design:` — capability, not selection

A system's `physical_design:` block says which post_load-style options
(`indexes`/`constraints`/`statistics`/`storage_format`) that system CAN
support at all. Being capable of an option is necessary but not sufficient
for actually receiving it in a given run — that's a separate,
per-experiment *selection* choice made via `loading.post_load` /
`systems[].post_load` in `experiment.yml`. PgDuckDB's `physical_design` is
fully capable of all three, and an experiment can still choose not to apply
them there.

## `fail_fast` — stop at the first failed test (2026-12-15, 1.17.0)

`experiment_schema.fields.fail_fast` (bool, `default: true`) maps to
`-ff/--fail-fast` (#1091), which is the default of the entry scripts;
`-nff/--no-fail-fast` turns it off. Both translators emit `-nff` only
when it is false; `validate_experiment()` refuses anything but a bool. It is in both
the catalog and the draft.

Design points:

- **On by default.** Mostly a failure only wastes time: a load that
  failed, a benchmarker pod that failed or a SUT pod that was replaced
  makes the rest of the plan unusable; `-ff` keeps the logs, removes the
  experiment and leaves the failed test `Stopped early ...` in the
  result, where `Workflow as planned` is skipped.
- **Off when the failure is the question.** A study may be about exactly
  what `-ff` stops at: a SUT restarted by an OOM kill under concurrency
  is a finding of the result contract (restart reasons,
  `failure_causality`), not only a broken run. `fail_fast: false` keeps
  the rounds that show it.
- **Terse on purpose.** The draft is close to the catalog size ceiling;
  the field carries one `semantics:` and one `when:`, the details live
  in `docs/Malfunctions.md`.

## Derived `analytical-ssd` moved into the catalog (2026-12-16, 1.17.0)

The `max_cpu_limit` derive input, the derived `analytical-ssd` profiles of
PostgreSQL and PgDuckDB and PgDuckDB's one-engine `memory_budget` (the three
sections below) moved from `contract_catalog_draft.yml` into
`contract_catalog.yml`. A cohort of 9 agent designs (cohort
20261216T161922115603, pg_duckdb vs PostgreSQL, TPC-H SF 10, 64Gi, cpu 8 to
64) resolved them as the formulas say: `work_mem` 156Mi to 281Mi,
`duckdb.max_memory` 5.5Gi at 8 streams and 2.75Gi at 16, workers and
`duckdb.threads` following each cpu level. Only DDL parameters and
`observe:` stay in the draft.

The same cohort set `duckdb_force_execution` in 3 of 9 designs, so its
`when:` now says it must be true whenever the question is about pg_duckdb's
engine, and names the spelling (`duckdb_force_execution`, not the GUC
`duckdb.force_execution`, which one design wrote and then lost while fixing
the error).

## PgDuckDB's budget charges one engine, not both (2026-12-16, 1.17.0)

A cohort of 10 agent designs (cohort 20261216T153116970696, pg_duckdb vs
PostgreSQL, TPC-H SF 10, 64Gi, 16/32 or 32/64 cores, up to 8 streams) got
`duckdb.max_memory` of 563MB to 1.2GB per connection: about 35 MB per DuckDB
thread for Q18, which most likely spills, so the comparison would have
been biased against DuckDB. The cause was the budget: it charged
PostgreSQL's parallel workers (`W * H * work_mem * 2`) on top of the
costlier engine per connection, and the derive reserved one share per
worker for them. With `duckdb_force_execution` a query runs in DuckDB
and starts no PostgreSQL workers.

The budget now charges the costlier engine as a whole:
`shared_buffers + max((W + S) * H * work_mem * 2, S * duckdb.max_memory)`,
and `duckdb.max_memory = 0.6875 * memory_limit / clients`. Both engines get
the same pool past shared_buffers: PostgreSQL splits it across clients and
workers, DuckDB across clients (5.5Gi per connection at 64Gi and 8 streams).
It still does not depend on cpu, so a cpu sweep changes cores, not memory per
query. At a smaller cpu level PostgreSQL leaves part of the pool unused while
DuckDB does not; that difference comes from how each engine uses memory, it
is not a sizing choice.

Not covered: the bound is exact only when every query runs in one engine. A
query DuckDB cannot plan falls back to PostgreSQL silently, and a mix of
fallbacks with all workers busy beside DuckDB instances can go over it
(`out_of_scope`). Still open: `duckdb.threads = cpu_limit` is per
connection, so S streams start S * cpu_limit DuckDB threads, while
PostgreSQL's workers are capped by `max_parallel_workers` across all
connections. That is a cpu asymmetry, and deriving threads from `clients`
would leave cores idle at one stream.

## `max_cpu_limit`: a cpu sweep changes cores, not memory (2026-12-16, 1.17.0)

A cohort of 10 agent designs (cohort 20261216T134124001745, pg_duckdb vs
PostgreSQL, cpu as a factor) showed the trade-off of the derived profile
below: dividing memory by `clients + cpu_limit` cut `duckdb.max_memory` from
3.7 GiB at 8 cores to 662 MB at 64, so the measured effect of cores included
less memory per query. With the slim catalog's fixed workers every agent
declared the parity warning "the mechanism under test" instead.

`max_cpu_limit` is a new derive input: the largest `resources.cpu` limit of
the sweep, the same in every cell (`cpu_limit` without a sweep). The memory
knobs divide by it, so they are sized once for the largest cpu level:
`work_mem = 0.6875 * memory_limit / (4 * (clients + max_cpu_limit))`,
`duckdb.max_memory = 0.6875 * memory_limit / (clients + max_cpu_limit)`.
The worker knobs and `duckdb.threads` still follow `cpu_limit`. Both
`memory_budget` formulas reach the limit at the largest level and stay below
it at the others; the smaller levels leave memory unused, alike in both
systems. Without a cpu sweep nothing changes.

## `analytical-ssd` scales alike in both systems (2026-12-15, 1.17.0)

Parked in `contract_catalog_draft.yml` until 2026-12-16 (see above). Until
then `contract_catalog.yml` kept the earlier values of `analytical-ssd` (fixed
parallel workers 2/4/6, `work_mem = 0.015625 * memory_limit`,
`duckdb.max_memory = 0.25 * memory_limit`); only the `clients` derive input
was part of the catalog contract. A first study (20261215T153400574046) showed
that the derived knobs tie the per-operation memory to the core count, so a
cpu sweep with this profile changes cores and memory together.

Two agent studies (pg_duckdb vs PostgreSQL, cpu as a factor, #1090) showed
the profile was not symmetric: `duckdb.threads` followed `cpu_limit` while
PostgreSQL's parallel-worker knobs were literals (2/4/6), and
`duckdb.max_memory` gave every connection a quarter of the memory limit while
`work_mem` was 1/64 of it per plan node and process. The added cores reached
DuckDB only, and PgDuckDB's `memory_budget` exceeded the limit from 4 clients.

The profile now derives both:

- CPU: a query may use every core in either engine.
  `max_parallel_workers_per_gather = cpu_limit - 1` (the leader works too),
  `max_parallel_workers = cpu_limit`, `max_worker_processes = cpu_limit + 2`
  (6 at 4 cores, as before), `duckdb.threads = cpu_limit`.
- Memory: what `shared_buffers` (0.3125) leaves is split into equal shares,
  one per client and one per PostgreSQL parallel worker:
  `duckdb.max_memory = 0.6875 * memory_limit / (clients + cpu_limit)`,
  `work_mem` a quarter of a share (2 plan nodes at 2x, TPC-H's
  `plan_memory_nodes`). Both `memory_budget` formulas then reach the limit
  exactly, for any core and client count. PgDuckDB keeps PostgreSQL's worker
  pool, so its share is reserved there too; giving DuckDB the whole remainder
  per client would exceed the limit whenever engines mix within a run.

`clients` is a new derive input, the largest `workload.rounds` entry (1 when
absent), so the knobs are fixed across the rounds of one experiment and sized
for the busiest one.

No specification that validated before is refused, but `analytical-ssd`
resolves to different values than in the slim catalog, so
results are not comparable with runs resolved by an earlier catalog. At
64 GiB: `work_mem` 1 GiB before, 1.4 GiB at 4 cores and 4 clients, 469 MB at
16 cores and 8 clients; `duckdb.max_memory` 16 GiB before, 5.5 and 1.8 GiB.

The resource-scaling warning now compares how many of each system's bounding
knobs follow the limit (all, some, none), so an override fixing one of them is
warned about too.

## `memory_budget` as a formula, checked for every system (2026-12-15, 1.17.0)

`memory_budget` was prose marked "not checked", so a design could estimate
one system's worst case and not the other's. It now has machine-readable
fields:

- `worst_case:` a formula over the system's knob names, `S` (largest
  `workload.rounds` entry) and `H` (the workload's
  `resource_profile.plan_memory_nodes`: tpch 2, ycsb 1);
- `terms:` named sub-formulas evaluated first, in order (`W`, the parallel
  workers).

Formulas allow `+ - * /`, `min()` and `max()`; a dotted knob name such as
`duckdb.max_memory` is one name. `extends:` does not merge `memory_budget`, so
PgDuckDB states its own.

PgDuckDB's worst case charges each connection the costlier engine:
`shared_buffers + W * H * work_mem * 2 + S * max(H * work_mem * 2,
duckdb.max_memory)`. pg_duckdb chooses the engine per query, even with
`duckdb_force_execution` (a query DuckDB cannot plan falls back silently), so
concurrent connections can run in different engines. The PostgreSQL
parallel-worker pool is counted once, since only PostgreSQL-executed queries
use it. The previous prose ("PostgreSQL's budget plus `S * duckdb.max_memory`")
counted both engines for every connection at once.

The agent's validator evaluates every system's budget in every configuration,
with the knob values that configuration resolves to (profile, derive,
override, else the catalog default), and reports all of them in
`estimate.memory_worst_case`. When any exceeds its configuration's memory
limit, a `memory_budget` warning lists every system's figure, so a remedy is
weighed against all of them. It is a warning, not an error: the figure is an
upper bound. TPC-H's H is 2, the low end of its ~2-4 nodes: with H = 4 the
analytical-ssd profile exceeds any memory limit from 2 clients on, so the
warning would fire on every concurrent design. With H = 2, PostgreSQL on 64 GiB
is estimated at 68 GiB for 8 clients (ran without OOM) and 100 GiB for 16
(OOMKilled).

New fields; the `memory_budget` prose changed.
No specification that validated before is refused.

## Knob `bounds:` and the resource-scaling warning (2026-12-15, 1.17.0)

A knob may now carry `bounds: cpu` or `bounds: memory`, naming the resource
whose use it limits (`catalog_concepts.knob_bounds`). Tagged so far:
PostgreSQL's `max_worker_processes`, `max_parallel_workers` and
`max_parallel_workers_per_gather` (cpu), `shared_buffers` and `work_mem`
(memory); PgDuckDB's `duckdb.threads` (cpu) and `duckdb.max_memory` (memory).
PgDuckDB inherits the PostgreSQL tags through `extends:`.

The agent's validator reads the tags when cpu or memory varies between
configurations and at least two systems are compared. A system whose
bounding knobs include one whose `derive:` uses the resource's limit
follows the resource; when some systems follow it and others do not, the
verdict carries a `resource_scaling_parity` warning that lists every
bounding knob of every system and where its value comes from (override,
derive, profile, template default). The specification stays valid. Comparable
tuning effort (handbook M2.4) covers how settings respond to a resource that
is a factor: settings that follow the limit in one system only give the added
resource to that system's settings, and the measured effect includes the
difference.

`analytical-ssd` is such a case for cpu: `duckdb.threads` derives from
`cpu_limit`, PostgreSQL's parallel-worker knobs are literals. Whether the
profile should derive them as well is open (issue #1090); until then every cpu
sweep comparing the two systems with this profile is warned about.

Minor bump (1.16.0 -> 1.17.0), one for the release, covering every 1.17.0
section above: new optional fields. No specification that validated before
is refused.

## DDL parameters and `observe:` parked in a draft (2026-12-10, 1.16.0)

The catalog contract is slimmed down to the options that experiments have
verified. Two parts are taken out:

- DDL parameters: `catalog_concepts.ddl`, `systems[].ddl`,
  `systems.PostgreSQL.ddl` and `ddl` in `discriminates.values`;
- monitoring: the whole `observe:` block.

They stay, unchanged, in `contracts/contract_catalog_draft.yml`. That file is
the catalog contract plus these parts and nothing else:
`tests/test_catalog_draft.py` removes them from the draft and compares the
rest with `contract_catalog.yml`, so a change made to only one of the files
fails. Its version is the catalog contract's with `-draft` appended. Once an
experiment has verified a part, it moves back into `contract_catalog.yml`
and the catalog contract's version gets a minor bump.

Effects:

- The agent's validator (`_check_contract_shape`) refuses `observe:` and
  `systems[].ddl` as unknown fields against the catalog contract, and
  accepts them with `--catalog contracts/contract_catalog_draft.yml`.
- `spec.validate_ddl()` reads the capability from the catalog it gets, so
  against the catalog contract every system declares no DDL parameter and
  `validate_experiment.py` refuses `systems[].ddl` too. It has no
  unknown-field check, so it still accepts `observe:`.
- `build_argv()` still maps `observe:` to `-m`/`-mc`/`-ma`/`-mm` and
  `systems[].ddl` to `-xddl`, so the draft runs through `experiment.py`.
- The catalog contract shrinks from 54,315 to 49,066 characters, which leaves
  room under the agent's whole-file limit (56,000).

Minor bump (1.15.1 -> 1.16.0), as for the `loading.split` removal and the
first parking of `observe:` below: a specification that validated before
is refused now.

## Own collector: network, not disk I/O (2026-11-29, 1.15.1)

The `observe.metrics` note said bexhoma's own collector reports no disk or
network metrics. Its cAdvisor is started with
`--disable_metrics disk,network,...`, but in cAdvisor `disk` is disk *usage*;
`container_fs_reads_bytes_total`/`container_fs_writes_bytes_total`
(`total_fs_read`/`total_fs_write`) belong to `diskIO`, which stays on. So
filesystem I/O is reported and network traffic is not. Rather than spell out
groups in the catalog, `environment.yml` now names the collector
(`monitoring.collector`) and marks each metric that collector cannot serve
`available: false` with an `unavailable_reason`; the note points there. The
groups stay disabled (scrape size and cardinality).

## YCSB `verify_result` removed (2026-11-25, 1.15.0)

bexhoma always records and evaluates the summary tests and exits 1 when one
fails; the `-tr` flag that `verify_result` switched on is gone. A spec that
still sets `verify_result` is rejected as an unknown field.

## `observe:` — what is measured, and when it is worth it (2026-09-24)

The three monitoring switches used to carry a one-line `semantics:` each and
no `when:`, which hid three facts. First, the whole block only matters when
the hypothesis needs hardware metrics (CPU, memory, GPU) or database-internal
statistics, so that is now the block's `when:`, together with the warm-up
note that used to be labelled `why:` although it describes when readings can
be trusted. Second, `monitoring_app` was described as benchmarker/loader
metrics, but bexhoma actually attaches the database's own metrics exporter to
the SUT; and it only takes effect when `monitoring_sut` or
`monitoring_cluster` is also on, because bexhoma sets up no monitoring at all
otherwise. Third, `monitoring_cluster` replaces rather than adds to the
per-experiment collection, so turning on both equals cluster monitoring
alone.

The new wording deliberately says what is measured, not how it is collected.
An earlier draft described SUT monitoring as sidecar containers, which is no
longer how bexhoma collects it; naming the mechanism is what makes such text
go stale. "Hardware metrics" deliberately omitted disk and network, because
the metric collector bexhoma deploys is configured to skip both. Corrected
on 2026-10-10 (see below): a cluster with its own monitoring does report
them.

The block moved the version 1.5.1 -> 1.6.0 (minor: meaning of existing
fields corrected and conditions added; nothing that validated before is
rejected now), with `spec.CATALOG_CONTRACT_VERSION` kept in lockstep.

## tpch `loading.pods` defaults to 8 (2026-09-30)

`workloads.tpch.loading.pods` now carries `default: 8`, and its `why:` tells
the agent to keep it unless the hypothesis states a reason to change it.
Loader pod count is rarely the variable under study, and an arbitrary
choice per experiment made loading times incomparable across runs.
`tpch.py`'s own `-nlp` default stays 1, so `tpch_catalog.build_tpch_argv()`
reads the catalog default and emits `-nlp 8` explicitly when `pods` is
omitted. Folded into 1.9.0 (not yet released) as an additive change.

## Which hardware metrics an experiment can rely on (2026-10-10)

`observe.when` named only CPU, memory and GPU, which was true for the
collector bexhoma installs itself (cAdvisor with `--disable_metrics
disk,network,...`) but not for a cluster whose own Prometheus is used: there
the filesystem, network and I/O-wait metrics in `cluster.config` have data,
and `environment.yml` marks them available. The list now points at
`monitoring.hardware` instead of naming metrics.

`observe.metrics.out_of_scope` states three limits that hold on any
cluster and matter as soon as metrics back a claim:

- `available: true` is checked against the cluster's Prometheus at
  generation time (`environment.py::collect_monitoring_metrics`, any series
  of that name), so it says nothing about the collector a run installs, or
  about this experiment's pods.
- Metrics differ in scope: container, pod or node. Node-level ones (I/O
  wait, per-core utilisation) include other workloads, which is easy to miss
  because the key does not say it; the title in `cluster.config` does.
- Container filesystem metrics are block-device counters. A volume on a
  network filesystem does its I/O over the network, so comparing storage
  backends on these metrics is fair only when every backend is a block
  device.

Wording only; no field changed. Folded into 1.11.0 (not yet released).

## YCSB accepts resource sweeps (2026-10-11)

`ycsb` now takes `resources.cpu`, `resources.memory` and
`resources.storage_class` lists like `tpch`: paired by position, one
configuration per (system, cell), knobs derived per cell and scoped to
`PostgreSQL-{cell}`. Both builders share `resource_sweep()`,
`resolve_resource_cells()` and `append_resource_flags()` in
`bexhoma/benchmarks/tpch/catalog.py`; on the bexhoma side,
`ExperimentBase.expand_resource_cells()` clones every configuration per cell
for every workload. The `out_of_scope` "ycsb accepts a single storage class
only" is gone.

One combination is refused: a sweep together with several
`loading_target_factors`. `ycsb.py` builds one configuration per factor,
and the sweep then names their cells after a process-wide counter, which the
builder cannot predict for its scoped `--set` operations.

Folded into 1.11.0 (not yet released) as an additive change.

## Ceph storage metrics in `observe.metrics` (2026-10-11)

`cluster.config` gained metrics for the Ceph side of the SUT's volume: its
own RBD volume, the other volumes in its pool, and the pool as a whole
(`dev/plan-ceph-pool-metrics.md`, `docs/Monitoring.md`). They are hardware
metrics like the others, so they reach the catalog only through
`environment.yml`: each carries `needs: ceph_pool` or `ceph_volume`, and each
Ceph storage class a `ceph` block saying which of them it can serve. A
listed metric that no `storage_class` cell can serve is refused, because
bexhoma would switch it off for every configuration and a metric the
hypothesis relies on would silently never be collected. In a sweep it is
enough that one cell serves it; the others show `n/a`.

They are descriptive and not a validity check: the reference cluster's Ceph
pools are always in use by others, and a check that treated that as a fault
would flag almost every run. The `out_of_scope` text says what they cover
and when load from other volumes matters (when it differs between compared
cells).

Folded into 1.11.0 (not yet released) as an additive change.

## Storage class sweeps and fresh volumes (2026-10-10)

`resources.storage_class` may now be a list, swept like `cpu`/`memory`:
paired by position, a single entry broadcast, null entries ephemeral. It is
a factor of its own (`storage_class` in `discriminates`), ranked like
`system` because backends have no order. A profile's `requires:` and the
`storage_class` input of `derive:` are evaluated per cell. Only `tpch`
sweeps it (`tpch.py` sets each configuration's class and names its volume
after it); `ycsb` refuses a list.

`resources.storage.remove_existing` maps to `-rsr`, which bexhoma had but
the contract could not reach. Without it, a volume left by an earlier
experiment is reused: loading is skipped and the loading times are copied
from the volume's labels, invisibly. It defaults to true whenever a cell
names a storage class, so an agent run measures its own loading; `false` is
refused when `storage_class` is the factor under test. The result side
records the reuse (`storage_reused`, result contract 1.10.0).

Also fixed: `build_tpch_argv()` emitted `-rst` only from a profile's
`requires:`, so a `storage_class` without such a profile silently ran on
ephemeral storage. It is now emitted from `resources` itself.

Folded into 1.11.0 (not yet released) as an additive change.

## Fresh volume per repetition (2026-10-13)

`-rsr` deletes a volume only before the first repetition. Repetitions 2..n
keep it: loading is skipped and the loading times of repetition 1 are
copied. `resources.storage.remove_per_repetition` maps to the new `-rsrp`,
which deletes the volume before every repetition, so each one loads into a
fresh volume, as on ephemeral storage. It defaults to false (it costs one
load per repetition) and is refused together with `remove_existing: false`,
which it contradicts.

On the result side, `loading_inherited` (result contract 1.11.0) marks each
repetition that did not load, whatever the reason, so copied loading times
can be told apart from measured ones.

This moved the version 1.11.0 -> 1.12.0 (minor: a new optional field; 1.11.0
is released in v0.11.3).

## SUTs are removed at the end, `load` included (2026-10-15)

`load` and `start` used to keep each configuration's last SUT running, and
nothing could stop that. Under `max_sut_experiment: 1` (the default) a sweep
or several systems in `load` then hung: the kept SUT held the one slot and
the next configuration waited forever. Bexhoma now has `-ks/--keep-sut
{auto,yes,no}` and never keeps a SUT another configuration waits for. The
translators emit `-ks no` for every mode but `start`: an agent cannot use a
SUT left running, and a kept SUT occupies the node of the next experiment.
The `mode` field says so. No new field, so folded into 1.12.0 (not yet
released).

## Only usable storage classes (2026-10-10)

`environment.yml` lists every `StorageClass` the cluster has, but bexhoma
can only use the ones declared in the cluster config: `-rst` refuses the
rest at run time. On the reference cluster that list includes `ceph` and
`cephxfs`, which use Rook's legacy FlexVolume provisioner (no new volume
since 2021), and `local-hdd`, which is not meant for SUT volumes; only
`cephcsi` and `shared` are declared. Validation accepted all of them, so a
spec naming `cephxfs` passed and only failed once submitted.

`environment.yml` (environment contract 1.3.0) now marks each class
`usable`, and `spec.validate_environment()` and the agent validator accept
only usable classes, naming them in the error. A file generated before the
flag carries the same fact as a non-null `alias`, which
`spec.usable_storage_classes()` falls back to.

This moved the version 1.10.0 -> 1.11.0 (minor, as for the
`loading.split` removal: a spec that validated before is rejected now,
though it would have failed at run time anyway), with
`spec.CATALOG_CONTRACT_VERSION` kept in lockstep.

## `observe.metrics`: single hardware metrics per experiment (2026-10-09)

`cluster.config` switches each monitoring query on or off with `active:`,
but that applied to every experiment alike. `observe.metrics` lets an
experiment override that flag per hardware metric, as
`{metric_key: true|false}`.

The vocabulary is not in the catalog: hardware metrics depend on the
cluster's Prometheus, so they are listed in the generated `environment.yml`
(`monitoring.hardware`, with `title`, `kind`, default `active`, `required`
and `available`). This keeps the catalog small (the field costs about
1,000 characters against the 56,000-character whole-file read limit) and
cannot drift from `cluster.config`. Application metrics are not selectable
yet; they belong under `systems.<name>` once the catalog is split.

Rules, enforced in `spec.validate_experiment()` (shape) and
`spec.validate_environment()` (keys): values are booleans; the field needs
`monitoring_sut` or `monitoring_cluster`; keys must exist in
`monitoring.hardware`; `required` metrics (the four CPU/RAM metrics the
summary table and the `monitoring_component_cpu_nonzero` check read) cannot
be switched off; metrics with `available: false` cannot be switched on.
`build_argv()` passes the field as `-mm key=on,key=off`; the experiment
checks the keys against `cluster.config` again before deploying, and
`configurations/metrics.py` applies them to each connection's `active` flag,
which dbmsbenchmarker's fetcher and bexhoma's evaluation already honour.

This moved the version 1.9.1 -> 1.10.0 (minor: a new field the agent can
set; nothing that validated before is rejected now), with
`spec.CATALOG_CONTRACT_VERSION` kept in lockstep.

### Revised the same day: a required list of the metrics the hypothesis relies on

In a first agent run the design left `observe.metrics` out and relied on the
defaults. That was a sound choice, but nothing in the spec showed that it was
a choice. Making every non-required metric opt-in would have forced one, at
the price that a forgotten metric is lost for good and needs a rerun.
Instead, `observe.metrics` is now a `list[str]` of the metrics the hypothesis
relies on, and it is required exactly when `monitoring_sut` or
`monitoring_cluster` is on. Listed metrics are switched on; unlisted ones
keep their default, so the default set is still collected. The argument for
the selection belongs in the hypothesis, not in a separate field; there is
no check that the hypothesis mentions the listed metrics.

A list cannot switch a metric off. That was not needed: metrics are queried
from Prometheus after the run, so a default metric costs almost nothing, and
switching one off can only lose data. Humans keep `-mm key=off`.
`build_argv()` passes the list as `-mm key=on,...`, so the CLI, the
experiment check and `configurations/metrics.py` are unchanged. The rules
are: a non-empty list of strings when hardware monitoring is on, no list
otherwise (`spec.validate_experiment()`); every key exists in
`monitoring.hardware` and is not `available: false`
(`spec.validate_environment()`).

Folded into 1.10.0. Neither 1.9.1 nor 1.10.0 is released yet, and the
released 1.9.0 has no `observe:` at all, so nothing that validates there
is rejected now. Against the unreleased 1.9.1, a spec that turns on
monitoring without listing metrics is rejected.

## `observe:` re-enabled (2026-10-09)

The parked block below was pasted back unchanged and `"observe"` restored
to the section tuple in `_check_contract_shape`, so the agent sees and may
set monitoring again. This moved the version 1.9.0 -> 1.9.1 (patch:
additive; nothing that validated before is rejected now), with
`spec.CATALOG_CONTRACT_VERSION` kept in lockstep.

## `observe:` parked while the agent is a prototype (2026-09-30)

Monitoring is switched off for the agent while it is a prototype: the
`observe:` block was taken out of `experiment_schema.fields`, leaving a
one-line placeholder comment where it stood, so the agent no longer sees the
option and the validator rejects `observe:` as an unknown top-level field.
The block is kept here verbatim; to re-enable monitoring, paste it back in
place of the placeholder (same indentation, between `systems:` and
`placement:`), add `"observe"` back to the section tuple in
`agent/harness/validation.py::_check_contract_shape`, and bump the version.

Only the agent loses the option. `build_argv()` still maps `observe` to
`-m`/`-mc`/`-ma`, so catalog runs through `experiment.py` can still monitor.

The block moved the version 1.8.0 -> 1.9.0 (minor, as for the
`loading.split` removal: a field that validated before is rejected now), with `spec.CATALOG_CONTRACT_VERSION` kept in
lockstep.

```yaml
    observe:
      type: object
      when: "only relevant when the hypothesis needs hardware metrics (CPU
        and memory use, and GPU use where present) or database-internal
        statistics -- leave all three off otherwise. Readings only become
        reliable after a few scrape intervals have accumulated: a phase
        shorter than roughly 2-5 minutes can show 0/NaN readings rather than
        a real signal, so keep rounds/query_repeats long enough for the phase
        to clear this warm-up window if monitoring results matter"
      fields:
        monitoring_sut: {type: bool, semantics: "collect hardware metrics of
          the system under test for this experiment"}
        monitoring_cluster:
          type: bool
          semantics: "collect the same hardware metrics from a monitoring
            installation that covers every node of the cluster; it is shared
            by all experiments and reused if it is already running"
          when: "use it instead of monitoring_sut when load outside the SUT
            matters, e.g. on the benchmarker's node; turning on both is the
            same as turning on monitoring_cluster alone"
        monitoring_app:
          type: bool
          semantics: "attach the database's own metrics exporter to the SUT
            and collect its internal statistics, such as connections, buffer
            cache hits and lock waits"
          when: "only takes effect together with monitoring_sut or
            monitoring_cluster, and only for systems that define an exporter
            (PostgreSQL and PgDuckDB in this catalog)"
```

## Pinning the SUT is recommended; max_sut has no default (2026-09-25)

`placement.sut` now carries a `when:` recommending it. `placement:` is
experiment-wide, so a pinned SUT node is shared by every configuration, which
keeps the hardware constant across the comparison on a heterogeneous cluster.
Unpinned, the scheduler may put different systems on different machines, and
the measured difference then mixes the node with the `discriminates` factor.
Comparing nodes takes one experiment per node, linked by `follow_up_of`.

The same change split the two concurrent-SUT caps by purpose. Keeping one
experiment's configurations apart is experimental design, so the
one-at-a-time reasoning and the default of 1 now live on
`max_sut_experiment` alone, which also says to stay at 1 when the SUT is
pinned. The cluster-wide `max_sut` is cluster etiquette: with a default of
1 it made an experiment wait for every other bexhoma experiment on the
cluster, even on other nodes. It now has no default, and the argv builders
emit `-ms` only when it is set. The tradeoff is that another experiment's
SUT may now land on the pinned node; an experiment that needs the node to
itself sets `max_sut: 1`. The old wording also suggested running parallel
SUTs "each pinned to a different node via placement:", which one
experiment.yml cannot do, since `placement.sut` names a single node; that
suggestion is gone.

This moved the version 1.6.1 -> 1.7.0 (minor: a default changed; nothing
that validated before is rejected now), with `spec.CATALOG_CONTRACT_VERSION`
kept in lockstep.

## Memory knobs take the DBMS's units, or a converted Kubernetes quantity (2026-09-28)

A run failed at SUT start with PostgreSQL's `invalid value for parameter
"shared_buffers": "40Gi"`. 40Gi is exactly the `analytical-ssd` formula
(0.3125 x 128Gi) worked out by hand and written as a
`systems[].override`. The `derive:` path already rewrote its result
through the system's memory formatter (whole MB), but overrides were
applied verbatim, and the contract never said which syntax a
`type: memory` knob takes. The only memory-format rule it did state,
`quantity_format`, is the Kubernetes one and explicitly rules out `GB`.
So the contract actively steered an author towards `Gi`.

`catalog_concepts.memory_knob_format` now defines the value, and
`systems.<name>.memory_units` lists each system's own suffixes
(PgDuckDB inherits PostgreSQL's via `extends:`). The resolver accepts both
spellings rather than only the DBMS one: a Kubernetes quantity is
converted to bytes and rewritten in the system's units, so a value
copied from `resources.memory` works as-is. Bare integers still pass
unchanged because PostgreSQL gives them a meaning (the knob's base unit),
and rejecting them would break specs that validated before. Anything
else (`40gb`, `40 GB`, `1.5GB`) is now a validation error instead of a
crash-looping SUT pod.

This moved the version 1.7.0 -> 1.8.0 (minor: a format was defined and a
second spelling accepted; the only values now rejected are ones the DBMS
would have refused at startup anyway), with `spec.CATALOG_CONTRACT_VERSION`
kept in lockstep.

## PostgreSQL `memory_budget` note (2026-10-01)

Experiment 1790463251 OOMKilled all 9 PostgreSQL SUTs (4 streams x Q18,
`work_mem=1GB`, `max_parallel_workers_per_gather=32`, 64Gi limit). No
single knob was wrong; their product was. `systems.PostgreSQL.memory_budget`
gives the estimate. It is descriptive only: nothing enforces it.

The first estimate was `streams x (max_parallel_workers_per_gather + 1) x
work_mem`. Checked against the PostgreSQL 18 docs (runtime-config-resource),
it is off in both directions:

- Overcounts workers. Parallel workers come from a shared pool, capped by
  `max_parallel_workers` and `max_worker_processes`. A Gather that can't get
  its workers runs with fewer. So the processes are `S + min(S x per_gather,
  max_parallel_workers, max_worker_processes)`: 4 + 16 = 20 here, not 132.
- Undercounts per process. `work_mem` is per sort/hash *node*, and a plan
  has several. Hash nodes may use `work_mem x hash_mem_multiplier`, default
  2.0. Each worker has its own limit ("Resource limits such as work_mem are
  applied individually to each worker"). A parallel hash join shares one
  table, but its budget also scales with the number of participants.
- Leaves out `shared_buffers`. That is shared memory, and the container's
  cgroup counts it once its pages are touched.

For the incident, with H = 1..3: 20 x 1..3 x 1GB x 2 = 40-120GB plus
`shared_buffers`, against 64Gi. The estimate is a ceiling: not every node
fills its budget at once. Since PG13, hash aggregation spills to disk at
the limit instead of growing past it. Also left out: per-backend overhead
and `maintenance_work_mem` per index build or autovacuum worker during
loading. PgDuckDB inherits the key through `extends:`, because a system
that doesn't declare a top-level key falls back to its base's value. DuckDB's
own memory is separate and not covered.

This is additive and folded into 1.9.0, which is not yet released.

## Pinning loader and benchmarker pods is uncommon (2026-09-25)

`placement.loading` and `placement.benchmarking` used to carry only a
one-line `semantics:`, so nothing told an agent whether pinning them was
normal. Design runs pinned them routinely, which adds a node choice to every
experiment without a reason in the hypothesis and can crowd many client pods
onto one node (see the YCSB `benchmarking:` section below for a run that
stalled that way). Both fields now carry a `when:` saying that pinning is
uncommon and only recommended when the network path between the client pods
and the SUT might play a role, in which case the network belongs in
`discriminates`. `placement.sut` is unchanged, because the node the SUT runs
on is a genuine factor on a heterogeneous cluster.

This moved the version 1.6.0 -> 1.6.1 (patch: guidance only; nothing that
validated before is rejected now), with `spec.CATALOG_CONTRACT_VERSION` kept
in lockstep.

## TPC-H loading timeout recommendation (2026-09-24)

`catalog_concepts.experimental_design.bounded_loading` tells an agent to set
`loading.timeout_minutes` but deliberately gives no universal value, and until
now nothing said what value suits TPC-H. `workloads.tpch.loading.timeout_minutes`
now recommends 10 minutes per unit of scaling factor. The rule is a
maintainer's rule of thumb and is advisory only: validation does not compare
the timeout against the scaling factor. The entry repeats the schema field's
`type: int`, `min: 1` and `required: false`, because the agent validator
merges the workload's loading block over the schema's and lets the workload
entry win. Without those keys the TPC-H entry would silently switch off the
integer and minimum checks.

Together with the `engine:` description below, this moved the version
1.5.0 -> 1.5.1, with `spec.CATALOG_CONTRACT_VERSION` kept in lockstep. Neither
change alters what validates, but a new version makes any agent or cache keyed
on the version string re-read the catalog.

## `engine:` — description, not option (2026-09-24)

Each system may carry an `engine:` block (`execution`, `data_layout`) that
describes in plain words how it runs queries and stores data — for
example, that PgDuckDB executes vectorized and ignores PostgreSQL indexes
while still reading the same heap tables. It exists so that whoever
interprets a result can explain a difference between systems, not so that
an experiment can choose anything. Unlike `physical_design:`, which states a
capability that `post_load` then selects from, `engine:` has no selection
counterpart at all.

Consequently it plays no part in validation or resolution. `bexhoma/spec.py`
never reads it, and it does not reach the generated command line. On the
`experiment.yml` side, the `systems[]` item fields are only `name`,
`profile`, `override` and `post_load`, so an entry that sets `engine:` is
rejected as an unknown field by the agent's validator. Because `engine:` is
not one of the keys `extends:` merges, a system that extends another falls
back to the base's description unless it declares its own — PgDuckDB does.

## Storage class mechanics (implementation detail)

`resources.storage_class` maps, underneath bexhoma, to
`bexhoma/clusters.py::Kubernetes.get_available_storage_types()` and the
`-rst`/`--request-storage-type` CLI flag. `None`/`''` (ephemeral) and
`'ramdisk'` (in-memory) are always valid regardless of cluster; any other
value must be one of the storage classes declared in the cluster config
(`credentials.k8s.context.<name>.storage_classes`), which `environment.yml`
marks `usable: true` (see below).

A volume is found again by its name alone, so since 2026-10-11 the name
always carries the class: `SutConfiguration.get_storage_configuration()`
appends it to `storageConfiguration` (`postgresql-cephcsi`) for the SUT
PVC, its `configuration` label and the worker StatefulSets. Ephemeral,
`''` (the cluster default) and `ramdisk` add nothing. As a second guard,
`start_sut()` refuses to reuse an existing volume whose class differs from
the requested one. Volumes named before this change are no longer found:
the next run loads again, and the old PVCs have to be removed by hand.

Note: `catalog_concepts.extends`/`.profile_ref`/`.requires`/`.arg_style`/
`.knob_status` in `contract_catalog.yml` cover the mechanics above (and a
few more: `extends:`/`ref:` merge semantics, `arg_style` GUC-vs-env-var
dispatch, `status: reference-only` vs. `fixed: true` on a knob) as actual
data now, not just this prose — keep both in sync if either changes.

## TPC-H params trimmed from the catalog (2026-08-01)

Three `workloads.TPCH.params` entries were removed as exposed options:

- `verbose_explain` — dropped entirely. It only prints EXPLAIN output for
  interactive debugging; `store_explain` (which persists EXPLAIN into the
  protocol) covers the real use case, so there's no reason to expose the
  print-only variant as a catalog option.
- `verify_result` — dropped as an option because it should always be `true`.
  Result-row sanity checking is not something an experiment should be able
  to opt out of.
- `limit_import_table` — dropped; the partial-reload use case it served
  isn't needed for this contract's scope.

None of these were removed from the underlying bexhoma code (`tpch.py`,
`bexhoma/spec.py`, `bexhoma/benchmarks/tpch/benchmark.py` still reference them) — only
from the catalog's exposed surface. If the code paths for these are later
found unused elsewhere, that's a separate cleanup, not implied by this one.

## Single SUT at a time by default (2026-08-26)

`catalog_concepts.sut_isolation` and two `experiment_schema` fields
(`max_sut`, `max_sut_experiment`, both `default: 1`) were added
(`catalog_contract_version` 1.0.0 -> 1.1.0, `spec.CATALOG_CONTRACT_VERSION`
kept in lockstep). The `-ms`/`-mse` CLI defaults are **unchanged** (still
`None` = no limit) — this is purely a catalog-contract addition.

Rationale: the default benchmarking situation is one system-under-test at a
time. A `systems:` list (and any `resources:` sweep crossed with it)
resolves to several configurations, and nothing stops bexhoma from bringing
two of their SUTs up concurrently on the same cluster. Co-located SUTs share
node CPU, memory bandwidth, disk and network, so a side-by-side run measures
that interference instead of the factor in `discriminates:`. A cap of 1
keeps every measurement attributable to a single configuration.

Design points:

- **The default lives in the contract, not the CLI.** `tpch.py`'s own
  `-ms`/`-mse` argparse defaults stay `None` (no limit); a bare
  `python tpch.py ...` is unaffected. The serial default applies only to
  catalog-driven runs: `build_tpch_argv()` reads `experiment.get(field, 1)`
  and always emits `-ms N` / `-mse N`, so an experiment.yml that omits the
  fields still gets `-ms 1 -mse 1` on the generated command.
- **Two independent caps, kept independent.** `-ms` counts SUTs
  cluster-wide (across every concurrent bexhoma experiment); `-mse` counts
  only the current experiment's own. `bexhoma/experiments/base.py` enforces
  both — a new SUT starts only if both allow it — so they compose without
  either subsuming the other.
- **`0` means "no limit".** In the YAML, `max_sut: 0` makes
  `build_tpch_argv()` *omit* the `-ms` flag, so `tpch.py` falls back to its
  own no-limit default. (`-ms 0` is never emitted — the entry scripts'
  `int(args.max_sut)` would read a literal 0 as "cap at zero".)
  `validate_experiment()` still requires a non-negative integer.

## Basic YCSB workload added (2026-08-27)

`workloads.ycsb` was added (`catalog_contract_version` 1.1.0 -> 1.2.0,
`spec.CATALOG_CONTRACT_VERSION` kept in lockstep). Like `workloads.tpch`, it
is deliberately trimmed to the prototype slice: `supports: [PostgreSQL]` only.

Scope decisions:

- **PostgreSQL only.** The full `ycsb.py` supports a dozen engines (MySQL,
  MariaDB, YugabyteDB, CockroachDB, TiDB, DatabaseService, PGBouncer, Redis,
  Citus, CedarDB, Dragonfly, Cassandra); all are listed under `out_of_scope.systems`.
  Connection pooling (PGBouncer's `-xnpp/-xnpi/-xnpo`) and the per-system
  knobs (`-xnsr` SUT replicas, `-xnpd` TiDB PD nodes) only matter for those
  engines, so they are left out of the catalog block entirely rather than
  documented as unused.
- **No `post_load` / `physical_design` for this workload.** YCSB creates and
  manages its own schema (one `usertable` + primary key) through the JDBC
  binding — there is no indexes/constraints/statistics/storage_format
  selection to make. `loading.out_of_scope` states this explicitly.
- **`params` mirror `ycsb.py`'s `-x*` flags**, renamed to catalog vocabulary:
  `workload` (`-xwl`), `scaling_factor` (`-sf`, rows = SF·1e6),
  `operations_scale` (`-xop`, millions), `target_base` (`-xtb`),
  `loading_target_factors` (`-xnlf`), `benchmarking_target_factors`
  (`-xnbf`), `batchsize` (`-xsbs`), `logging_interval` (`-xli`, seconds),
  `insert_order` (`-xio`), `max_execution_time` (`-xmet`).
- **`produces` grounded in `YcsbEvaluator`**: `per_operation` (one row per
  op type), whole-workload `summary`, and a `time_series` (per-interval
  `current_ops_per_sec`, both phases) — the running signal DBMSBenchmarker
  workloads can't produce. No `per_query` — YCSB has no query concept.

End-to-end wiring (2026-08-27, same change): a catalog-driven `ycsb`
experiment.yml now runs, not just validates.

- `bexhoma/benchmarks/ycsb/catalog.py::build_ycsb_argv()` translates the
  spec into a `ycsb.py` argv; `bexhoma/spec.py::build_argv()` dispatches
  `workload.name == "ycsb"` to it (alongside the existing `tpch` branch).
- `ycsb.py` gained `build_parser()` + `run(args, on_experiment_built=...)`,
  extracted from its `if __name__ == '__main__'` block exactly like
  `tpch.py` — a plain `python ycsb.py ...` invocation is unchanged.
- `experiment.py`'s catalog-driven branch dispatches by workload name
  (`_ENTRY_MODULE_BY_WORKLOAD`): `tpch` -> `tpch.run`, `ycsb` -> `ycsb.run`.
- No resource sweep and no per-system post_load for `ycsb`: `resources.cpu`
  / `resources.memory` must each be a single `{request, limit}` dict, and
  `build_ycsb_argv()` raises on a list. YCSB manages its own schema, so
  there is no `-xii/-xic/-xis`-style physical-design step.
- `ycsb.py` only constrains the PostgreSQL SUT pod's CPU/memory when the
  catalog run opts in (`args.apply_sut_resources`, set by `experiment.py`
  when the experiment.yml has a `resources:` block) — a plain CLI run still
  leaves the SUT pod unconstrained.

Still `tpch`-only: `bexhoma.benchmarks.tpch.benchmark.loader` (the *self-specified*
YAML path, `workload: ycsb` as a bare string), which is unrelated to the
catalog path.

## `loading.split` removed from the catalog surface (2026-08-30)

The `loading.split` field was removed from both `experiment_schema` and
`workloads.tpch.loading` (`catalog_contract_version` 1.2.0 -> 1.3.0,
`spec.CATALOG_CONTRACT_VERSION` kept in lockstep), and
`bexhoma/benchmarks/tpch/catalog.py::build_tpch_argv()` no longer emits the
`-xnls` flag it drove.

Rationale: `split` set `-xnls`, which `tpch.py` divides the total loader-pod
count by to decide how many pods run at once (`PODS_PARALLEL = pods //
split`). Any value above 1 therefore makes the Kubernetes loading job run its
pods in sequential waves. But `tpch.py` also hard-codes `BEXHOMA_SYNCH_LOAD=1`
and `BEXHOMA_SYNCH_GENERATE=1`, and the synchronized loader barrier waits for
*every* loader pod to check in before any of them proceeds. Sequential waves
plus an all-pods barrier is a deadlock: the first wave blocks on the barrier,
the later waves are never scheduled, and the run sits until
`loading.timeout_minutes` expires and tears everything down. A design run hit
exactly this on 2026-08-29 (`pods: 2, split: 2`).

Since synchronized loading can only ever use `split: 1`, the field could not
express anything valid and is gone from the contract. A spec that still
carries `loading.split` is now rejected by `validate_experiment()` as an
unknown field. This is a catalog-surface removal only: `tpch.py`'s `-xnls`
argument and `bexhoma/benchmarks/tpch/builder.py`'s `split` handling (the
separate self-specified-YAML path) are unchanged.

## Two-sentence `why:` fields in the TPC-H block (2026-08-31)

Every `why:` field under `workloads.tpch` was rewritten to a fixed two-part
shape: a first sentence that neutrally states what the field or value does,
then a second sentence that motivates when an experiment author would actually
set it — the trade-off it buys, the rival explanation it rules out, or the cost
it adds. For example, `post_load.constraints` now says both that it adds the
primary- and foreign-key constraints after loading and that you enable it when
the hypothesis depends on referential integrity or on the planner exploiting
guaranteed key uniqueness. Only descriptive prose in `why:` fields changed; no
field name, type, default, legal value, or `when:`/`out_of_scope:` text was
touched, and no code path reads these strings. `resource_profile.why` already
had this structure and was left as written.

The version moved 1.3.0 -> 1.4.0 with `spec.CATALOG_CONTRACT_VERSION` kept in
lockstep (required by `tests/test_naming_conformance.py`), even though the
contract shape did not change, so that any agent or cache keyed on the version
string re-reads the block.

## YCSB benchmarking-phase pods/threads split added (2026-09-12)

`workloads.ycsb` gained a `benchmarking:` block (`catalog_contract_version`
1.4.0 -> 1.5.0, `spec.CATALOG_CONTRACT_VERSION` kept in lockstep), mirroring
the pre-existing `loading:` block's `pods`/`threads` pair but for the
benchmarking phase, and `bexhoma/benchmarks/ycsb/catalog.py::build_ycsb_argv()`
now emits `-nbp`/`-nbt` from it.

Rationale: before this change, the only lever the catalog exposed for
benchmarking-phase concurrency was `rounds`, and each entry in that list
becomes one Kubernetes pod running the YCSB benchmarker with exactly one
thread (`ycsb.py`'s own `-nbp`/`-nbt` default to `1`, and neither was ever
wired into the catalog translator). An agent designing a concurrency sweep
had no way to ask for "128 concurrent clients" except `rounds: [128]`, i.e.
128 separate single-threaded pods. A design run on 2026-09-11 did exactly
that (`rounds: [64, 128]`, both pinned to one node via `placement.benchmarking`)
and stalled: Kubernetes nodes default to a 110-pod kubelet cap, so a chunk of
the 128 pods most likely sat `Pending` indefinitely, and the run had to be
killed by hand after an OIDC access-token refresh mid-poll (a known,
unrelated failure mode, see this repository's `CLAUDE.md` "Cluster access"
section) made the stall visible in the log.

`benchmarking.pods`/`benchmarking.threads` let an experiment reach a given
thread-level concurrency without multiplying pod count: `rounds: [1]` with
`benchmarking: {pods: 4, threads: 128}` runs 4 pods at 32 threads each, 128
total clients, instead of 128 pods. The two mechanisms are independent and
compose by multiplication rather than one replacing the other — `rounds`
still multiplies pod count on top of `benchmarking.pods`, and
`benchmarking.threads` splits only across `benchmarking.pods`, not across the
`rounds` multiplier — so a `rounds` sweep of more than one entry combined
with a non-default `benchmarking.threads` compounds concurrency; both
`contract_catalog.yml`'s `why:` text and `docs/AgentCatalogContract.md`
spell this out to head off that combination being set by accident. This is
purely a catalog-and-translator addition: `-nbp`/`-nbt` already existed on
`ycsb.py`'s CLI (via the shared `bexhoma/cli_args.py` base parser) and were
already read by `ycsb.py`'s own run loop; neither file needed a change.

## Three YCSB knobs that validated but silently did nothing, corrected (2026-09-12)

Reading `ycsb.py` end to end while investigating the incident above turned up
three places where `bexhoma/benchmarks/ycsb/catalog.py::build_ycsb_argv()`
either never translated a field the schema already accepted, or never gave
the workload a way to reach a real `ycsb.py` behavior at all. All three are
fixed in the same change as the `benchmarking:` block above.

- **`loading.timeout_minutes` reached the validator's timeout budget but not
  `ycsb.py`.** This field is generic (`experiment_schema.fields.loading`),
  and `agent/harness/validation.py`'s cost estimate already accounts for it
  for every workload. `bexhoma/benchmarks/tpch/catalog.py` translates it
  into `--loading-timeout`; `ycsb_catalog.py` never did, so a YCSB
  experiment declaring this field got a clean validation and a timeout
  figure in its budget that was never actually enforced against a stuck
  load. `build_ycsb_argv()` now emits `--loading-timeout` from it, exactly
  like the TPC-H builder.
- **The PostgreSQL reset script never ran.** `ycsb.py`'s PostgreSQL branch
  unconditionally calls `config.set_benchmark_resetscript(['reset-ycsb.sql'])`
  with a comment saying it runs CHECKPOINT + VACUUM ANALYZE before each
  benchmarking round "to produce a consistent, cold-cache starting state" —
  but that script only actually executes when `ycsb.py`'s shared `-ar`/
  `--activate-reset` flag is set (`bexhoma/experiments/base.py`'s
  `resetscript_active = args.activate_reset`), and no catalog path ever set
  it. Every catalog-driven YCSB run therefore skipped the reset regardless
  of what an experiment.yml said, letting table bloat and buffer-cache state
  carry over from one round or repetition into the next — a real confound
  for a workload whose entire point is comparing rounds. Unlike the other
  two fixes, this one is not exposed as a new `experiment.yml` field:
  `build_ycsb_argv()` now emits `-ar` unconditionally, because skipping the
  reset is never a valid experimental treatment, only a bug.
- **`-tr`/`--test-result` had no YCSB-side path to turn it on.** The
  underlying mechanism is workload-agnostic (`bexhoma/experiments/base.py`
  reads `self.args.test_result` directly), and `bexhoma/benchmarks/ycsb/evaluator.py`
  already implements `record_tests()` — non-zero loading/benchmarking
  throughput, the planned workflow actually ran, no `FAILED` operation
  column — so turning it on is meaningful, not a no-op. `tpch_catalog.py`
  gates its own `-tr` emission on a `params.verify_result` value, but that
  param was never added to `contract_catalog.yml`'s `workloads.tpch.params`,
  making it unreachable from the documented contract for TPC-H too (a
  pre-existing issue, left alone since fixing it wasn't asked for). YCSB
  gets its own, properly documented `params.verify_result` (`type: bool`,
  default `false`), and `build_ycsb_argv()` emits `-tr` when it is set.

No version bump beyond the 1.4.0 -> 1.5.0 move above: these three fixes and
the `benchmarking:` addition land together as one catalog-contract change.

## PgDuckDB's orphaned experiments directory (implementation detail)

`experiments/tpch/PgDuckDB/` exists on disk but is unused: `tpch.py` points
`PgDuckDB` at `experiments/tpch/PostgreSQL/` instead (DDL reuse, formalized
in the catalog via PgDuckDB's `extends: PostgreSQL`). Not relevant to
building a valid `experiment.yml` — noted here only so nobody "fixes" the
orphaned directory by wiring it back in without knowing why it was unused.

## See also

- `docs/Agent.md` — the end-to-end agent loop this file is the
  input half of: question → contracts → `experiment.yml` → validate → run →
  answer.
- `docs/AgentCatalogContract.md` — prose/condensed-YAML version of this
  file's shape, worked example, and known gaps — the input-side counterpart
  to `docs/AgentResultContract.md`.
- `dev/Design-Catalog-Contract.md` — full design rationale, the
  all-workload/all-system breadth pass this contract was trimmed from, and
  open questions.
- `contracts/contract_catalog.yml` — the actual contract.
- `contracts/contract_result.yml` — what a completed run's result folder
  contains.

---

<!-- SPDX-License-Identifier: CC-BY-4.0 -->
This specification is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (text: `LICENSES/CC-BY-4.0.txt` in the Bexhoma repository), separately from the AGPL-licensed code of Bexhoma. Credit: Bexhoma, Patrick K. Erdelt and contributors, see AUTHORS.md.
