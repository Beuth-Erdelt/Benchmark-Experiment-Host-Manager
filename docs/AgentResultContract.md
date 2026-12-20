# Result Contract

[`contracts/contract_result.yml`](../contracts/contract_result.yml) says what a
finished experiment's result folder contains, how its names decode, which
checks decide whether a number can be trusted, and how an answer is shaped. Its
version equals the report's `schema_version`. Its rationale is in
`contracts/contract_result_comments.md`.

## Result folder

```
<resultfolder>/<code>/
  report/index.md            tier 1: start here (only with -rp; always for experiment.py)
  report/{workflow,loading,benchmarking,monitoring,connections}.md
                             tier 2: evidence, each only if that phase ran
  report/files.md            tier 3: links every raw file below, once
  experiment.yml, contract_catalog.yml, contract_result.yml, environment.yml
                             inputs of a catalog-driven run, copied at start
  connections.config, queries.config, <job>.config
                             what ran; read these when there is no report
  *.yml                      Kubernetes manifests as submitted (concrete image tags)
  *-loading-*.{sql,sh,stdout,stderr,sensor,datagenerator}.log
  bexhoma-benchmarker-*.log, query_<component>_metric_<key>.csv
  bexhoma-sut-*.{<container>,describe}.log, *.<container>.previous.log, *-restarts.json
  agent_summary.yml          written by the agent harness only
```

`<code>` is the start time in Unix seconds: unique and increasing, but not
evidence that two codes ran under comparable conditions.

## Identifiers

Decode by counting dash-separated segments from the right.

| Identifier | Shape | Example |
|---|---|---|
| configuration | `<system>-<n>` | `pgduckdb-1` |

`<n>` is the resource cell: entry *n* of the `resources` sweep lists
(`cpu`, `memory`, `storage_class`). `connections.md` names each
configuration's storage as `sut_storage_storageClassName` (unset: ephemeral)
and `sut_storage_storageConfiguration`. When the cluster config defines Ceph
storage metrics, `storage_monitoring_*` adds the Ceph pool and volume behind
it, or in `storage_monitoring_reason` why there are none (ephemeral, `ramdisk`,
CephFS without per-volume statistics, no Ceph metrics in Prometheus).
`monitoring.md`'s Ceph Storage tables show, per phase, the SUT's own volume,
the other volumes in its pool and the pool as a whole; a configuration
without them reads `n/a`. They are descriptive: the pool is shared and
normally busy, and load from other volumes matters for a comparison only
when it differs between the compared configurations or phases.

| Identifier | Shape | Example |
|---|---|---|
| phase | `<configuration>-<experiment_run>-<client>` | `pgduckdb-1-3-2` |
| job | `<phase>-<benchmark_run>` | `pgduckdb-1-3-2-1` |
| connection | `<job>-<pod>` | `pgduckdb-1-3-2-1-4` |

`experiment_run` counts repetitions, `client` the phases (rounds) within one,
`benchmark_run` parallel jobs in a phase, `pod` driver pods in a job. File
names follow `<app>-<component>-<configuration>-<code>[-<run>[-<client>[-<benchmark_run>]]]`,
plus a Kubernetes pod suffix where the file belongs to one pod; decode them from
`<code>`.

## Validity checks

`index.md`'s Tests table. Only a failed row restricts what can be claimed; a
skipped row never does, with one exception: loading measured in this
experiment is skipped, not failed, when a configuration reused a loaded volume,
and its loading times are still inherited (see the table).

| Check | Fails when | Restricts |
|---|---|---|
| workflow as planned | submitted jobs or pods differ from the plan | comparisons across phases |
| no SUT container restarts | a SUT container restarted | its configuration from the restart on |
| SUT data survived restarts | a restarted SUT had no data volume | every later query of it ran on an empty database |
| loading measured in this experiment | never fails; **skipped** with `(storage reused, loading times inherited: …)` when a configuration found its volume already loaded by an earlier experiment (`storage_reused` in `connections.md`) | the listed configurations' loading times, which are inherited; benchmarking stays valid |
| key metric present | a headline metric is 0 or NaN | that metric |
| no SQL errors (TPC-H) | a query failed | that query; the pooled totals |
| all active queries in the totals (TPC-H) | a query failed in some connection and left the pooled totals | the pooled per-phase metrics |
| no SQL warnings (TPC-H) | result sets differ inside one driver process | correctness of those queries |
| component CPU non-zero | monitoring read 0 or NaN for a measurable phase; a phase shorter than 1.2 scrape intervals (SUT, workers, jobs selected by their own pods) or 2 (jobs with an old query) shows `n/a` and is left out (skipped when no phase is measurable) | monitoring data only |
| no monitoring metrics missing | Prometheus returned no data, filled with zeros (skipped when every gap is expected, e.g. data pre-existing, a sparse metric, or a phase shorter than the scrape interval) | those metrics |
| EXPLAIN captured (TPC-H) | an active query has no plan (skipped without `store_explain`) | evidence of which engine ran |

Not a check: `loading_inherited` (in `connections.md` and the loading Per
Run table) marks a repetition that found its volume already loaded, by an
earlier experiment or an earlier repetition. Its loading times are copies;
leave them out of loading statistics across repetitions. Repetitions load
every time on ephemeral storage or with `resources.storage.remove_per_repetition`.

Headline metrics: TPC-H `Geo Times [s]`, `Power@Size [~Q/h]`,
`Throughput@Size`; YCSB `[OVERALL].Throughput(ops/sec)`; HammerDB `NOPM`;
Benchbase `Throughput (requests/second)`.

## Answer contract

1. **Hypothesis**: quote `experiment.yml`'s hypothesis; without that file, say
   no hypothesis was recorded.
2. **Verdict**: supported, refuted, inconclusive or invalid, then the
   pass/fail/skip counts. Start from the first failure in the report's Failure
   Timeline; the order is evidence, not a diagnosis.
3. **Evidence**: cite the file and value behind every claim.
4. **Lineage**: for a follow-up whose `follow_up_of` chain was read, join levels
   of an earlier experiment with this run's only when both share a level that
   agrees within its repetitions, or their deployments are identical (Bexhoma
   version, catalog, nodes, CPU models, kernel, images). Otherwise report each
   run separately and say why they cannot be joined. Quote every number with
   its experiment code. Never join with an experiment outside the chain.
5. **Follow-up**: decided on the merits, neither is the default. Propose one
   follow-up when a single affordable experiment would settle an open part of
   the question or tell apart the explanations this result leaves open;
   otherwise finish with a limited conclusion. A proposal names the open
   question, the intervention (or an unchanged rerun, for reproducibility)
   and its cost. A follow-up that extends a range repeats one of this run's
   levels. Its `experiment.yml`, with `follow_up_of` set to this code, is
   written in a separate step.

`agent_summary.yml` holds the agent's compact verdict for lineage: code,
`follow_up_of`, hypothesis, verdict with evidence paths, failed-check count
and scope, unresolved question, and since summary version 1.1.0 the study and
a design block (workload, scale factor, systems, `discriminates`, levels per
factor), and since 1.2.0 the observations: each value the verdict quotes as one
report table cell (`source` page and heading, `metric` column, `condition`
picking the row, `value`, `unit`, `experiment`), or the mean over every
repetition of one phase (`aggregate: mean`, `repetitions`), looked up and
checked by the harness, which also names the matched `row` (its `phase` where the table has
one), so observations line up on `(experiment, source, row, metric)` however
their condition picked the row; and the claims the verdict rests on (kind
value, comparison, trend, interaction or check; stance toward the hypothesis;
the observations and assessor claims each rests on), so interpretations line
up on `(kind, factor, by, metrics)`. A reader accepts every summary of the same major version. Evidence paths are relative to the result
folder; a file of an earlier experiment of the chain is `../<code>/<path>`.
Summaries are never evidence.

What the harness checks before it writes a summary or an answer, when it
refuses a verdict, and what an incomplete record or a measurement restriction
means for the quality of a result is explained without code in
[What the harness checks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/agent/HARNESS-CHECKS.md).

## Known gaps

- Image tags are recorded, digests are not; dbmsbenchmarker's own version is not.
- No check compares experiments; compare only within one code, or within one
  `follow_up_of` chain under the lineage step.
- Nothing reads the loaded tables. Completeness rests on the loaders' own
  replies (`BEXHOMA_INGEST` lines, test `Loader pods without errors`) where a
  loader image prints them; older images and results show a table that failed
  to load only in tier 3: each loader pod's `*.sensor.log` and the statistics
  script's row counts.
- `no_sql_warnings` compares result sets only within one driver process; a
  pass says nothing about agreement between systems or runs.
- Which `post_load` steps a system received is visible only in
  `*-loading-*.sql.log`.

## The contract

```{literalinclude} ../contracts/contract_result.yml
:language: yaml
```

---

<!-- SPDX-License-Identifier: CC-BY-4.0 -->
This specification is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (text: `LICENSES/CC-BY-4.0.txt` in the Bexhoma repository), separately from the AGPL-licensed code of Bexhoma. Credit: Bexhoma, Patrick K. Erdelt and contributors, see AUTHORS.md.
