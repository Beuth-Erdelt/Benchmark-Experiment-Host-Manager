# Catalog Contract

[`contracts/contract_catalog.yml`](../contracts/contract_catalog.yml) says what
an `experiment.yml` may contain: which workloads and systems exist, their
parameters, knobs and profiles, and the experiment schema. It is the catalog
itself, not a schema for one; where the code says `catalog.yaml`, it means a
copy of this file. Its rationale is in `contracts/contract_catalog_comments.md`.

## In scope

| Workload | Systems | Varies | Produces |
|---|---|---|---|
| `tpch` | PostgreSQL, PgDuckDB | system, concurrency (`rounds`), cpu, memory, storage_class | per-query latency; Power@Size, Throughput@Size, Geo Times; SQL errors and warnings |
| `ycsb` | PostgreSQL | concurrency (`rounds`), cpu, memory, storage_class; no `post_load` | throughput and latencies per operation type; time series |

Other workloads and systems run through their own entry scripts, not through
this contract.

## An experiment

```yaml
title: PgDuckDB vs PostgreSQL under concurrency
hypothesis: PgDuckDB has a lower Geo Times than PostgreSQL at every concurrency level
discriminates: [system, concurrency]   # exactly the factors that vary
workload:
  name: tpch
  params: {scaling_factor: 10, active_queries: [1, 13, 18]}
  rounds: [1, 4, 8]                    # concurrent streams per phase
  repetitions: 3
loading: {pods: 8, timeout_minutes: 60} # top level, not under workload
systems:
  - {name: PostgreSQL, profile: analytical-ssd}
  - {name: PgDuckDB, profile: analytical-ssd}
resources:
  cpu: {request: 16, limit: 16}
  memory: {request: 64Gi, limit: 64Gi}
placement: {sut: <node>}
```

[`dev/catalog/experiment.yml`](../dev/catalog/experiment.yml) is the
maintained, runnable example, annotated field by field.

## Rules worth knowing

- `title`, `hypothesis`, `discriminates` are required. `follow_up_of` names the
  experiment code a run continues.
- `loading` is a top-level block. Nested under `workload` it silently resolves
  to nothing.
- `resources.cpu` and `resources.memory` are a single `{request, limit}` or a
  list to sweep. Lists are paired by position, not crossed, and must have the
  same length.
- Each system and resource cell is benchmarked on its own, one SUT at a time
  (`max_sut_experiment: 1`), so systems never share a node.
- `fail_fast` stops the experiment at the first failed test (`-ff`, see
  [Stopping at the first failed test](Malfunctions.md#stopping-at-the-first-failed-test)).
  It is on by default; set `fail_fast: false` (`-nff`) when SUT restarts under
  load can be the finding itself.
- A profile derives knobs from the experiment's limits, e.g. `shared_buffers =
  0.3125 × memory_limit` for `analytical-ssd`. That profile also derives the
  parallel workers and `duckdb.threads` from `cpu_limit`, and the memory per
  query from `clients` and `max_cpu_limit` (the largest cpu limit of a
  sweep), so a cpu sweep changes cores, not memory.
- Memory knob values: an integer with one of the system's units (`40GB`), a
  Kubernetes quantity (`40Gi`), or a bare integer in the knob's base unit.
- TPC-H repetitions: 1 is a smoke test; a comparison needs at least 3.
- Every TPC-H benchmarker pod is limited to 16 cores and 16Gi, independent of
  `resources`, which size only the SUT.
- `duckdb_force_execution: true` makes DuckDB execute every query; `false`
  lets pg_duckdb decide per query, which is not the same as "PostgreSQL only".

## Draft contract

[`contracts/contract_catalog_draft.yml`](../contracts/contract_catalog_draft.yml)
is the catalog contract plus the options that no experiment has verified yet.
Everything else in the two files is identical. The agent and the validators
use it when given `--catalog contracts/contract_catalog_draft.yml`. A part moves into
the catalog contract once an experiment has verified it.

- DDL parameters: `systems[].ddl` selects schema parameters a system declares
  per workload in `systems.<name>.ddl.<workload>`, such as PostgreSQL's
  `fillfactor` for YCSB. A list sweeps them, and `discriminates` then names
  `ddl`.
- Monitoring: `observe:` switches on hardware metrics of the SUT or of the
  whole cluster, and the database's own statistics. `observe.metrics` lists
  the hardware metrics the hypothesis relies on, and it is required exactly
  when SUT or cluster monitoring is on. The `ceph_*` metrics (the SUT's Ceph
  volume, the other volumes in its pool, the whole pool) need a Ceph storage
  class in at least one `storage_class` cell, as `environment.yml`'s `needs`
  and `ceph` entries say; other cells show `n/a`.

## Known gaps

- Only `tpch` and `ycsb` translate to a run; `hammerdb`, `benchbase` and
  `tpcds` fail resolution.
- `follow_up_of` is recorded, not verified; nothing checks the named run
  exists or is comparable.
- `extends` merges knobs and profiles only; every other key, including
  `physical_design`, must be repeated.

## The contract

```{literalinclude} ../contracts/contract_catalog.yml
:language: yaml
```

---

<!-- SPDX-License-Identifier: CC-BY-4.0 -->
This specification is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (text: `LICENSES/CC-BY-4.0.txt` in the Bexhoma repository), separately from the AGPL-licensed code of Bexhoma. Credit: Bexhoma, Patrick K. Erdelt and contributors, see AUTHORS.md.
