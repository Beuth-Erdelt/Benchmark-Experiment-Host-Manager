# contract_result.yml — design rationale and provenance

This file is **not** required to read a completed experiment's result
folder. `contracts/contract_result.yml` is fully self-contained on its own:
every field an agent needs — `entry_point`, `structure`, `tiers`,
`provenance`, `versions`, `key_metrics_by_benchmark_type`, `validity`,
`verdict_shape`, `answer_contract`, `known_gaps` — is encoded as actual parseable YAML data in
that file, not as comments. Nothing in `contract_result.yml` should ever
require reading this document, or any other file, to know what a result
folder contains and how to decode its filenames — the only other files an
agent needs are `contract_catalog.yml` (what you can ask for) and
`dev/catalog/environment.yml` (what cluster capacity exists).

This document exists purely for human maintainers: the *why* behind the
choices baked into the contract, its provenance, and pointers to the wider
design history that produced it.

## Status and provenance

`contracts/contract_result.yml` is an active reference, promoted alongside
`contract_catalog.yml` out of `dev/` to `contracts/` for visibility — it is
not parsed by any code (it documents `export/report.py`'s own output shape,
it doesn't drive it). It is the third leg of a trio: `contract_catalog.yml`
(what you can ask for), `dev/catalog/environment.yml` (what cluster
capacity exists), and this file (what you'll get back once an experiment
runs). Read it before submitting an experiment (via `tpch.py`/`ycsb.py`/...
directly, or a `contract_catalog.yml` + `experiment.yml` pair resolved by
`bexhoma/spec.py`) to know what the result folder will contain and how to
decode its filenames, without needing a live cluster connection or the
bexhoma source tree.

## `answer_contract.follow_up` decided on the merits (2026-12-11, 1.18.0)

The instruction made a follow-up mandatory whenever the verdict did not fully
resolve the hypothesis, or `discriminates` named a factor not yet varied, and
asked for a new `experiment.yml` in the answer. Three parts disagreed with the
agent harness, which the model reads beside this contract:

- the harness weighs `finish` against `followup` on the merits, measured
  against the user's question, and the handbook (M8) asks to finish with a
  limited conclusion when no affordable experiment would resolve useful
  uncertainty;
- the agent's validator requires `discriminates` to name exactly the varied
  factors (M2.6), so "a factor not yet varied" never occurs in its runs;
- the interpretation must not write YAML; the follow-up is authored in a
  separate, bounded context.

The instruction now follows the harness: neither choice is the default, a
proposal names the open question, the intervention and its cost, and the
`experiment.yml` is written in a separate step. `validity.
cross_experiment_comparison.why` also mentions that an unchanged rerun
(`independent_repeat`) is a follow-up without a treatment change.

Minor bump: the result folder is unchanged; only the answer shape changes.

## `answer_contract.lineage`: a follow-up is read against its chain (2026-12-11, 1.19.0)

1.18.0 said a follow-up's numbers are never compared with its parent's. That
made a follow-up useless for the most common case, extending a sweep (cpu 1, 4,
8, then 16, 32): its interpretation saw only its own levels, and the answer to
"how does it scale from 1 to 32" needed both runs. The alternative, rerunning
the whole range, turns every first run into a pilot.

The agent harness now lets the interpretation of a follow-up read the full
reports of its `follow_up_of` chain, not a merged table: errors, restarts,
loading and the deployment matter as much as the performance numbers. The new
`lineage` step says when levels may be joined: a shared level that agrees within
its repetitions, or identical deployments. The harness supports the second with
a list of deployment differences (`lineage.yml`); it does not check the first.
The `follow_up` step asks a follow-up that extends a range to repeat one level.

Experiments outside the chain stay out: a cited or archived experiment needs
the anchor check of the study plan, which is not implemented.

`agent_summary_contract.interpretation_scope` and the `evidence_paths`
semantics follow: a verdict rests on this result and may cite a lineage file as
`../<code>/<path>`.

The agent summary itself goes to 1.1.0 in the same release, for the study plan
(`dev/plan-studies.md`, M2): optional `study` and `design` fields, the design
block holding the levels each factor had, so a study answer and a later
follow-up see which range an experiment covered. `version_rule` replaces the
former `const: "1.0.0"`: a reader accepts every summary of the same major
version, because a summary is written by the harness that interprets a result,
later than the archived contract that describes it.

An agent-designed result folder also carries `handbook.md` and
`handbook_appendix.md` as they were at submission (`provenance.workflow`,
`also_copied`): the trajectory held only their digest, and the handbook changes
between releases.

Minor bump: the answer shape and the optional summary fields change; the result
folder gains only the two optional handbook files.

## `structure.phase_factors`: what a phase was, on its row (2026-12-17, 1.20.0)

A phase is named by position (`<configuration>-<experiment_run>-<client>`). What
it was - its cores, its number of benchmarker pods, its DBMS settings - was
spread over `connections.md`: the configuration's section held the resources,
each connection's entry held `pods`. Interpreting three investigations 40 times
each with four models showed that reading the phase name was where many wrong
conclusions came from; one copy read `pgduckdb-1-2-4` (4 cores, repetition 2) as
16 cores and invented a reversal.

`benchmarking.md` now starts with Phase Factors: one row per phase with only the
setup that differs between phases (issue #1105). It is built generically from
the connection metadata (`bexhoma.collectors.base.get_phase_factors()`), so it
covers every benchmark and every factor a run varies, not a fixed list.

Minor bump: a new section; nothing is removed or renamed.

## `agent_summary_contract.observations` and `.claims`: quoted values as checked cells, and what rests on them (2026-12-17, 1.20.0, summary 1.2.0)

Several interpretations of one result folder (other models, other prompts,
replicas of a study) could be compared by their verdicts, but not by the values
behind them: those were in prose, and `evidence_paths` named whole pages
(issue #1109).

An observation is one table cell, named as a reader would find it: page and
heading (`source`), column (`metric`), row (`condition`). The harness looks the
cell up and refuses a value the report does not show, so every observation in a
summary is one a reader finds in the report, and a hallucinated number costs a
refused record instead of reaching the answer. Where a table has a `phase`
column, the Phase Factors columns of its page and the factors themselves
(`cpu`, `system`, the names the claims use) can pick the row, so a row is named
by the factor varied, not by a phase name to decode. Factor names came in after
the first two-model run: one model named every row that way and lost all its
observations to the refusal. A computed mean is
not an observation; its inputs are. The model names neither the experiment nor
the unit: the harness reads them off the folder and the column name.

Two interpretations may pick the same row by different columns (a test run
with two copies did: one by configuration and Phase Factors, one by the `DBMS`
column). The harness therefore names the row it matched itself, `row`: `phase`
where the table has it, else the first column that tells the rows apart.
`(experiment, source, row, metric)` is the key on which observations of
several interpretations line up. Judgements built on them (claims) follow separately.

Claims are the statements the verdict rests on: a value (one observation), a
comparison (the levels of an unordered factor ranked), a trend (an ordered
factor's sweep and its shape), an interaction (how the difference between the
levels of one factor changes along an ordered second one) or a check, each with
its stance toward the hypothesis and what it rests on (`derived_from`): observations, or claims of
the harness's comparison assessment, which the harness now numbers `a1`, `a2`,
... for the purpose. A claim resting on an assessor claim must keep its ranking
or shape; a model that disagrees rests its claim on observations and files a
dispute, so a disagreement is visible instead of a silent restatement. A
`supported` or `refuted` verdict needs a claim of that stance. A first test run
used the kinds loosely (a comparison over cores, a value resting on six
observations) and had no kind for the interaction its hypothesis was about, so
the kinds follow the assessor's split of factors into unordered and ordered,
a value is one observation, and interaction is a kind of its own.
A second test run showed three gaps, now closed. An interaction says whether
it means the difference or the ratio (`measure`): two copies read "PgDuckDB's
lead narrows" (ratio) and "widens" (difference) off the same cells, both
right. Every observation of this result carries the factor levels of its phase
(`setup`), decoded as the assessor decodes them, and a claim whose
observations do not have the shape its kind needs is refused, e.g. a trend
over cores resting on both systems, which is an interaction. A table with one
column per connection (the latency table) holds one metric, its heading; the
connection becomes part of the row, so the quoted column no longer poses as a
metric. A comparison's ranking is filed with the level names of `experiment.yml`, so
`pg_duckdb` and `PgDuckDB` rank the same system. `bexhoma agent compare interpretation`
puts several studies' summaries side by side on these keys and writes them as
CSV. Interpretations line up on `(kind, factor, by, metrics)`, and their stance, ranking and shape show
where they differ. `answer.md` lists each experiment's claims with the checked
values they rest on.

The summary goes to 1.2.0: two optional fields. The result folder is unchanged,
so the result contract keeps its version.

## See also

- `docs/Agent.md` — the end-to-end agent loop this file is the
  output half of: question → contracts → `experiment.yml` → validate → run →
  answer.
- `docs/AgentResultContract.md` — prose version of this file, with worked
  examples and rationale.
- `dev/Design-Catalog-Contract.md` — the input-side catalog contract
  (issue #764) this complements.
- `bexhoma/export/report.py` — implementation; `SCHEMA_VERSION` source of
  truth.
- `bexhoma/experiments/README.md` — full `show_summary()` call graph,
  per-benchmark-type detail.
- `docs/AgentReport.md` — design rationale for the tiered report.
- `contracts/contract_catalog.yml` — the input-side contract.
- `contracts/contract_result.yml` — the actual contract.

---

<!-- SPDX-License-Identifier: CC-BY-4.0 -->
This specification is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (text: `LICENSES/CC-BY-4.0.txt` in the Bexhoma repository), separately from the AGPL-licensed code of Bexhoma. Credit: Bexhoma, Patrick K. Erdelt and contributors, see AUTHORS.md.
