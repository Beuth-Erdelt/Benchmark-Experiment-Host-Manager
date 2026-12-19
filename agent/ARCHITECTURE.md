# Contract-driven benchmark agent

This is the complete description of the prototype pipeline: its two contracts,
phase and context boundaries, tools, deterministic enforcement, optional local
lifecycle wrapper, replay rules, evidence, and known limits. For commands only,
see [README.md](README.md).

The prototype demonstrates a bounded autonomous experimenter, not a general
agent framework. Its implemented catalog slice is TPC-H with PostgreSQL and
PgDuckDB, and YCSB with PostgreSQL. Bexhoma executes experiments through its
normal entry point; agent
policy remains in `agent/`.

The current interface requires at least two treatments and limits the declared
factors to system, concurrency, CPU, and memory. It can answer comparisons and
resource or concurrency sweeps within that catalog. A single-configuration
measurement, a dataset-size sweep, or a joint CPU-and-memory change without
separate effects is outside its accepted design space. These are implementation
limits, not requirements of sound benchmarking. The handbook's broader method
does not make those designs executable through the current interface.

## Annotated end-to-end flow

```mermaid
flowchart TB
    classDef human fill:#eef2ff,stroke:#4f46e5,color:#111827
    classDef model fill:#ecfeff,stroke:#0891b2,color:#111827
    classDef guard fill:#fff7ed,stroke:#ea580c,color:#111827
    classDef backend fill:#f0fdf4,stroke:#16a34a,color:#111827
    classDef artifact fill:#f8fafc,stroke:#64748b,color:#111827
    classDef local fill:#fdf4ff,stroke:#a21caf,color:#111827

    Q([Research question]):::human

    subgraph L[Optional local test lifecycle · agent/lifecycle.py]
        direction TB
        L0[Start or resume one investigation]:::local
        LU[Ensure vLLM is UP<br/>retry until a listed GPU node is free]:::local
        LD[Ensure vLLM is DOWN<br/>wait until pod is deleted]:::local
        LW[Poll exact experiment code<br/>report or failed process]:::local
        LF[Final cleanup: vLLM DOWN<br/>also on error or Ctrl-C]:::local
    end

    subgraph D[1 · DESIGN context · agent.py + prompts.py]
        direction TB
        D1[Read the complete input contract<br/>catalog + target environment]:::model
        D2[Author one experiment YAML<br/>inside the inbox only]:::model
        D3{validate_spec<br/>parse → catalog → environment → methodology}:::guard
        D4[Repair first reported error<br/>bounded validation attempts]:::model
        D5{submit exact validated bytes}:::guard
        D1 --> D2 --> D3
        D3 -- rejected --> D4 --> D2
        D3 -- accepted --> D5
    end

    subgraph B[2 · EXECUTE · existing Bexhoma path]
        direction TB
        B1[experiment.py<br/>catalog resolution and dispatch]:::backend
        B2[Detached benchmark<br/>serialized by result-root lock]:::backend
        B3[Write raw evidence and tiered report]:::backend
        B1 --> B2 --> B3
    end

    subgraph I[3 · INTERPRET evidence context · fresh model window]
        direction TB
        I1[Read one exact report/index.md<br/>consult its archived result contract]:::model
        I2[Establish validity before metrics<br/>open targeted evidence only]:::model
        I3[Deterministic comparison-quality check<br/>when linked TPC-H evidence exists]:::guard
        I4{Record questions and one decision<br/>finish · followup}:::guard
        I1 --> I2 --> I3 --> I4
    end

    subgraph F[4 · FOLLOW-UP authoring · fresh model window]
        direction TB
        F0{Follow-up recorded<br/>and budget remaining?}:::guard
        F1[Authoring context<br/>reread catalog + environment]:::model
        F2{Exact follow_up_of and<br/>controlled change or approved repeat?}:::guard
        F3[Write → validate → submit]:::model
        F0 -- yes --> F1 --> F2 --> F3
    end

    A([One-result answer.md]):::artifact
    P[(reports/<br/>one report per phase)]:::artifact
    T[(one trajectory.jsonl<br/>append-only across all phases)]:::artifact
    C[(Input contract<br/>contract_catalog.yml + environment.yml)]:::artifact
    R[(Result folder<br/>experiment + archived contracts + report + provenance)]:::artifact

    Q --> L0 --> LU --> D1
    C -. read by model .-> D1
    C -. enforced by code .-> D3
    D5 --> B1
    D5 -. immutable copy + hashes .-> T
    B3 --> R
    B3 -. submitted code .-> LD --> LW
    LW -- report finished --> LU --> I1
    R -. authoritative evidence .-> I1
    I4 --> F0
    F0 -- no --> A --> LF
    F3 -- new code --> B1

    D1 -. logged .-> T
    I1 -. logged .-> T
    F3 -. logged .-> T
    D5 -. phase account .-> P
    I4 -. phase interpretation .-> P
```

The purple lifecycle lane is local operator automation. It is not visible to
the model, imported by the agent, or required by the paper prototype. Without
it, an operator or scheduler invokes the same durable phases separately.

## The two-sided contract

The input side defines what may be run. The output side defines what may be
concluded.

| Side | Authoritative artifacts | Guarantee |
|---|---|---|
| Design | `contracts/contract_catalog.yml`, `environment.yml` (from `bexhoma environment create`) | Legal schema, supported workloads/systems/knobs, experimental guidance, node and storage availability, current node occupancy, resource ceilings, monitorable hardware metrics |
| Result | Archived `contract_result.yml`, `report/index.md`, linked evidence and raw provenance | Result layout, validity checks, metric meanings, identifiers, versions, and interpretation rules |

Prompts contain role, phase, tools, budgets, and stopping conditions. Domain and
deployment facts remain in files the model must read, which makes contract
consultation measurable in the trajectory.

## Runtime sequence and modules

| Step | Code used | Responsibility and durable output |
|---|---|---|
| CLI setup | `agent/harness/agent.py::main` | Creates one investigation at design; later phases reopen it and append to its trajectory |
| Model exchange | `model_client.py::ChatModel` | Calls an OpenAI-compatible endpoint; parses tool calls; logs but does not replay reasoning |
| Design instructions | `prompts.py::design_messages` | Requires contract reads, one attributable design, validation, and submission |
| Tool boundary | `tools.py::Workspace` | Canonical read/write scopes; complete-file writes; structured tool errors, each with a stable `kind` beside its message |
| Harness identity | `revision.py` | `HARNESS_VERSION`, a digest of the model-visible text and of the sources, and the bexhoma version, recorded in every phase's `meta` event and in `agent_summary.yml`; no git needed |
| Agent validation | `validation.py::validate_spec` | Shape, catalog, environment, and methodology checks; expanded run count and conservative declared-timeout budget |
| Shared resolution | `bexhoma/spec.py` | Existing profile, override, quantity, environment, and command resolution |
| Submission | `tools.py::submit`, `submit.py` | Full catalog-and-environment fingerprint check, immutable provenance snapshot (inputs, contracts, handbook and appendix), code allocation, result-root lock, agent-side catalog launch adapter, and result-folder archive |
| Execution | Bexhoma workload and lifecycle modules | Workload execution, optional per-configuration loading deadline, diagnostics-before-teardown, raw files, validity results, and tiered report |
| State recovery | `agent.py::_carry_forward` | Rebuilds the question, exact current specification, code, and budget from trajectory data without carrying an earlier result into interpretation |
| Evidence interpretation | `prompts.py::interpret_messages`, `agent.py::_InterpretationGate` | Selects one exact report; requires its Tests evidence, result contract and comparison-quality assessment; verifies cited read paths and one finish/follow-up decision; files the harness's own failed-check count, phase scope and result claims beside the model's verdict and disputes; after four refusals accepts a record incomplete, leaving out failing parts but never waiving the reads or the verdict's evidence |
| Deterministic comparison | `tools.py::assess_comparison_quality` | Reports query coverage where applicable, throughput comparability, repetition-anomaly warnings, and checkable factor results without relying on model arithmetic or workload names |
| Lineage | `agent.py::_result_lineage`, `agent.py::_write_lineage_facts` | Follows `follow_up_of` through the archived `experiment.yml` of sibling result folders; writes `lineage.yml` into the phase directory with each earlier experiment's deployment differences (Bexhoma version, catalog hash, nodes, CPU models, kernels, images) |
| Follow-up authoring | `prompts.py::followup_author_messages`, `agent.py::_author_followup` | Fresh mutation context; receives compact ancestor summaries and may read the reports of the parent's lineage, rereads the design contract, and enforces the current experiment code as lineage, a material controlled change (or, for an approved independent repeat, unchanged execution settings), and any approved query subset before shared validation |
| Portable lineage summary | `agent.py::_write_agent_summary`, `contracts/contract_result.yml` | Persists one experiment code, parent, hypothesis, scientific verdict, technical validity, and unresolved question without copying ancestor reports into context |
| Design-space gate | `agent.py::_DesignSpaceGate` | Refuses initial or follow-up authoring until that context has reread the catalog and environment |
| Bare-model baseline | `prompts.py::baseline_messages`, `agent.py::run_baseline` | One toolless model call answering the question with no catalog, contract, or handbook; same trajectory-and-`answer.md` output; run by the lifecycle wrapper as its own investigation and linked from the design trajectory; toggled by `--baseline`/`--no-baseline` (`AGENT_BASELINE`), off by default |
| Local automation | `agent/lifecycle.py`, `agent/model_server.sh` | Optional vLLM switching, result polling, retry, resume, model cleanup, and exact experiment cleanup after a definitive benchmark-process failure |

One reusable loop, `agent.py::_converse`, drives every model context with a
different prompt, tool list, stopping predicate, and budget. The baseline phase
is the exception: it has no tools and no design space, so it runs its own short
loop rather than that one. `run_interpret`
uses one evidence context and, only when that context records a useful
follow-up, one fresh authoring context. A text answer is rejected when the
phase still requires a structured record.

The interpretation assessor reads the archived `discriminates` declaration as
the authoritative factor list. Concurrency, CPU, and memory become ordered
series, split so every other declared factor stays fixed; system and
storage_class (the storage backend, `ephemeral` for node-local disk) become
categorical rankings at each fixed context. Concurrency is counted in client
threads where the report totals them (YCSB) and in benchmarker pods otherwise.
A round that reports zero or NaN for a characterized metric did not measure it,
so it is left out of that metric's shapes and rankings and listed; it still
counts for the metrics it did measure (a benchmarker without a latency profile
still measured its throughput). A round that measured none of them is left out
entirely. A phase rate that adds up several pods' own rates
(YCSB's overall throughput) is first compared with the pods' work spread over
the longest pod duration. When the sum exceeds that by more than 20%, or the
per-pod rows needed to check it are missing or unusable, no shape or ranking is
built on that metric in any comparison the phase belongs to. A measured excess
keeps its comparison withheld even when the round is also left out for reporting
zero or NaN, whereas a left-out round that merely could not be checked restricts
nothing further. The claim is listed as withheld and other metrics keep their
claims. Whenever the check finds a sum it cannot vouch for, the harness appends
a qualification to the answer, even if no comparison could be built at all, and
files the same qualification in `agent_summary.yml` and in the follow-up
author's context, because the model's verdict may still rest on that sum. The
approximation is a check on the sum, not a
corrected throughput. The validator separately warns, without refusing, when a
YCSB round runs several pods without an execution-time cap. A step between two levels counts only when it
exceeds the sum of both levels' standard errors, each taken from the repetitions'
standard deviation or a 5% per-measurement floor, whichever is larger, so
agreeing repetitions resolve smaller steps than a single run. The harness files
the computed claims beside the model's verdict; the model can dispute them with
a reason. These shape and ranking rules are descriptive checks, not statistical
significance tests. A report shape
that cannot expose one of its declared factors reports that limitation without
inventing a comparison. Failed monitoring checks are similarly traced to their
zero or non-finite phase rows, so a monitoring-only defect cannot silently
consume or invalidate unrelated performance evidence.

A failed query normally withholds every shape and ranking, because the pooled
per-phase table counts only queries that succeeded in every connection. When the
report also carries a query completion table and a per-phase table over the
phases that completed every query (DBMSBenchmarker, report schema 1.9.0), the
claims are built from those complete phases instead, conservatively: only when
every level of a sweep, and every system of a ranking, kept at least two complete
repetitions. Each such claim is marked `complete_phases_only` and carries how many
phases per level completed, and the record is refused until its validity scope
names every incomplete phase. The SQL-error and pooled-metric checks are then
located in the incomplete phases; every other failed check that is not
monitoring-only still counts against the whole result. A record refused on the
last turn gets a turn to repair it, at most as many times as the gate refuses
before accepting a record incomplete.

## Capability boundary

The model never receives a shell, Kubernetes client, network client, or general
filesystem access. Tools are exposed by context:

| Context | Tools |
|---|---|
| Design | `read_file`, `write_file`, `validate`, `submit` |
| Evidence interpretation | `read_file`, `assess_comparison_quality`, `record_interpretation` |
| Follow-up authoring | `read_file`, `write_file`, `validate`, `submit` |

Writes resolve to one YAML file directly inside the inbox. During design,
reads resolve only inside contracts, the inbox, or the explicitly allowed
environment file; no result folder is readable. During interpretation, the
initial readable set is the exact report, its result contract, and its archived
experiment, plus the report and archived experiment of every earlier experiment
of its `follow_up_of` chain and the harness's `lineage.yml`. Follow-up
authoring adds the reports of that chain, the just-interpreted result included,
to the design set. Reading a Markdown page adds only existing local files linked
from that page and still inside the result directory the page belongs to.
Another result and an unlinked file remain unreadable. Canonicalization happens
before authorization, blocking `..` and symlink escapes.

A verdict cites at least one file of the interpreted result and may cite files
of its lineage as `../<code>/...`; a verdict or question conclusion that names
an earlier experiment's code must cite a file read from it. Whether levels of
two experiments may be joined is the result contract's `lineage` step, a
judgement the harness supports with the deployment comparison but does not check.

Successful validation stores a fingerprint of the specification, catalog, and
environment. Submission recomputes it and refuses changed bytes. The result
folder archives those exact inputs, while the trajectory records their hashes.

## Phase state and follow-ups

Each process performs one durable phase and exits, but all processes belonging
to the same question share one investigation directory and trajectory:

1. Design creates the study record `study.yml` and ends after submission,
   recording the experiment code there and in the trajectory. The
   investigation directory keeps its timestamp name throughout; that name is
   the study ID. A design that ends without an experiment closes the study
   with a reason (`refused`, `design_failed` or `budget_exhausted`). A slow
   launch may still be in `starting` state; the lifecycle follows that exact
   code until its result directory and report appear.
2. Execution is detached and owns the result-root lock.
3. Interpretation reopens the investigation only after its exact report exists
   and appends its events to the same `trajectory.jsonl`.
4. Evidence interpretation examines that result, and the reports of its
   `follow_up_of` chain, and records whether one follow-up is justified. With
   budget, follow-up authoring uses a separate context and file-read allowance.
   The harness records the result's derived standing (sound, qualified or
   failed) in `study.yml`. An interpretation that ends without a record closes
   the study as `failed`; rerunning it resumes the study.
5. A submitted follow-up ends that invocation and is added to `study.yml` as
   `follow_up`, or `repeat` for an independent repeat. Its result is
   interpreted by a later process. Its `follow_up_of` field preserves lineage.
   Follow-up authoring receives the ancestors' compact `agent_summary.yml`
   records and may read the chain's reports, never trajectories.

The follow-up count is persisted in outcomes. A successful submission consumes
one unit. The loop ends when interpretation is complete without a new code.

## User-facing answer contract

Every phase response is preserved under `reports/`. The top-level `answer.md`
is not an intermediate status file: it is written only when an interpretation
finishes without submitting another experiment. The interpretation first
records a compact validity, question-coverage, comparison-quality, and
follow-up assessment, then writes the answer in a tool-free turn according to
the archived result contract's `answer_contract`. The answer covers the current
experiment and, under the contract's `lineage` step, the experiments of its
chain: its hypothesis, validity verdict, evidence, and one proposed follow-up
when needed. The harness opens `answer.md` with the study's experiments in
order (code, role, parent, standing, hypothesis, verdict, validity checks,
levels, flags, report link), built from each experiment's `agent_summary.yml`;
a missing summary is reported as missing. The model's answer follows
unchanged, and the model never sees that list. A study without an experiment
gets its reason and the design phase's account instead.

Before accepting the structured record, the harness requires the exact report
index, its Tests section and the result contract to have been read, and the
deterministic comparison-quality assessment to have been run when benchmarking
evidence exists. It rejects evidence paths that were not read in that context.
The failed-check count, the affected phases, the comparison-quality summary and
the typed result claims are the harness's own values, filed beside the model's
verdict rather than retyped by it; a model that thinks a computed claim is
wrong says so in `disputes`. A suspect repeat is disclosed but not
automatically invalidated. A settled question also requires evidence marked as
supported.

After four consecutive refusals the harness accepts the record incomplete
instead of losing the interpretation, but only the parts beside the verdict can
be waived: the disputes, the validity account, the question assessments and the
follow-up decision. Each of those that still fails is left out rather than
filed unchecked. The required reads, the assessment and the verdict's own
evidence, which must have been read and lie inside the current result folder,
are never waived. These checks establish that the cited files were read, not
that their contents support the conclusion; that judgment remains the model's.
An incomplete record names its omitted parts and their
refusals in the outcome, in `agent_summary.yml` and at the end of the answer,
and it starts no follow-up. The investigation contains `task.txt`,
immutable per-phase submission/log artifacts under `phases/`, all phase
accounts and their rendered turn-by-turn reasoning traces under `reports/`, and
one append-only `trajectory.jsonl` for lineage and audit, not model context
aggregation.

Successful interpretation writes `agent_summary.yml` beside the selected
result. It separates the scientific hypothesis status from the report's
mechanical pass/fail/skip counts and rewrites cited evidence as paths relative
to that result directory. A record accepted incomplete adds an
`incomplete_record` entry with the refusal count and each omitted part, so a
later follow-up does not read it as settled history. A result whose summed
throughput the assessor could not vouch for adds a `measurement_restriction`
entry beside the model's verdict, for the same reason. A follow-up walks
`follow_up_of` and loads only valid summary records, oldest first. The current report remains the sole evidence for
the current interpretation; history is supplied only to authoring so it can
avoid returning to a settled hypothesis.

## Local lifecycle wrapper

`agent/lifecycle.py` implements the phase re-entry loop for this cluster's
testing only. It calls the public agent CLI and reads only trajectories, status
files, and reports. Neither the agent nor Bexhoma imports it.

For a new question it performs:

```text
vLLM up → design → vLLM down → wait for report
        → vLLM up → interpret
        → [follow-up code: vLLM down → wait → vLLM up → interpret]*
        → final answer → vLLM down
```

The vLLM steps happen only for a server this machine owns. `AGENT_MODEL_SERVER`
in `.env` says whether it does: the default `bundled` gives the chain above,
`external` names an endpoint that is already answering — a hosted API, or an
Ollama on the workstation — and leaves the same chain with the four switch steps
removed, and `shared` serves several lifecycles running side by side: each
starts the server if it is not running and reuses it if it is, but none stops
it, so the pod's idle watchdog releases the GPU once no lifecycle has sent a
request for a while. Nothing else about a run changes with it, and the agent CLI
starts no server in any case. The server runs as a Kubernetes Job, so a finished
one removes itself.

The low-level switch refreshes the local OIDC login noninteractively, clears a
pod that has already finished or carries an older immutable manifest generation,
applies the pinned vLLM manifest, waits for
readiness and the local API, and waits for pod deletion on shutdown. The wrapper retries startup indefinitely by default
because releasing a shared GPU creates a race: another workload can take it
before interpretation begins. Set a finite `--server-start-attempts` to fail
instead. `--resume` continues a submitted investigation without submitting it
again. The `finally` block requests shutdown after success, failure, or
interruption, including a `SIGTERM` or a terminal `SIGHUP`, which the wrapper
converts into that same path rather than letting them end the process outright;
the weights PVC is retained.

Shutdown does not depend on the wrapper. The model server pod carries its own
idle watchdog beside the server process and releases the GPU once nothing has
sent a request for twenty minutes, so a phase launched by hand does not strand a
Hopper node. Both in-flight gauges and monotonic completion counters count as
use, and metrics that cannot be read, or that a future vLLM no longer publishes
under these names, keep the server up rather than ending it on unexplained
silence. The pod's `OnFailure` restart policy lets a crashed server return while
allowing the watchdog's clean exit to end the pod; every other exit path is
forced non-zero so only idleness can end it. The wrapper remains the prompt
path, since it hands the GPU back the moment a benchmark starts rather than
twenty minutes later.

Autonomous switching does not mean guaranteed immediate capacity. The vLLM pod
accepts any node its manifest's `gpu` selector lists (`gpu in [h200, b200]` for
most manifests), whichever becomes available first. If all are allocated, it
remains Pending and interpretation waits until one returns. Kubernetes priority or a reserved GPU would be required
for a bounded restart time.

## Kubernetes lifecycle controller

`agent/k8s/lifecycle-controller.yml` turns the local phase loop into a durable
Kubernetes Job. The Job owns one investigation, stores its trajectory, status,
and reports on a persistent volume, and uses `restartPolicy: OnFailure`. A
replacement controller recovers a submission from durable status even if the
previous process stopped after BeXhoma started but before the agent wrote its
phase outcome. It then uses the ordinary lifecycle `--resume` path, so the
experiment is not submitted twice. If Pod replacement also ended the detached
BeXhoma process, the controller reacquires the shared result lock and restarts
BeXhoma's own resume path with the same code, archived catalog, and immutable
submitted specification.

The controller creates a kubeconfig that follows the Pod service account's
rotating token, replaces the source configuration's local login context with
that in-cluster context, and refreshes `environment.yml` before design. This
removes the workstation and expiring interactive login from the lifecycle. Its
role can mutate BeXhoma and model-server objects only in its namespace. A
separate read-only cluster role exposes node, storage-class, and priority-class
facts needed to build the bounded environment descriptor. That role cannot list
pods cluster-wide, so node occupancy comes from the cluster's Prometheus,
queried from the dashboard pod in the namespace; when no dashboard pod is
running yet, the descriptor has no free capacity and node pins are refused.
The `service_monitoring` URL in the `cluster.config` given to the Job must
therefore be reachable inside the cluster. The model itself has neither
credential nor Kubernetes tool access.

The controller passes its own environment on unchanged, so the Job's environment
block is where an in-cluster run chooses its model server (`AGENT_MODEL_SERVER`)
and its handbook (`AGENT_METHOD`, empty for the without-handbook arm of the
ablation), exactly as `.env` does locally.

The catalog's `max_sut_experiment` field defaults to one. Database
configurations therefore execute sequentially, while the query streams inside
the active configuration still follow the experiment's concurrency rounds.
This is both an isolation rule for credible measurements and an agent-side
workaround for BeXhoma's shared raw-data cache: a cold scale-factor directory
has one producer rather than two concurrent generators.

## Placement and replay

The definitive submitted specifications contain:

```yaml
placement:
  sut: cl-worker36
  loading: cl-worker36
  benchmarking: cl-worker36
```

These are literal Kubernetes node names selected from the original
`environment.yml`. A different cluster usually has no node named
`cl-worker36`, so its validator correctly rejects the unchanged file. This is
the local placement referred to in the reproducibility assessment.

There are three useful replay levels:

1. **Audit the original run.** Keep the submitted file unchanged beside its
   archived environment and result evidence. It records exactly what ran.
2. **Repeat the same experimental design elsewhere.** Copy the specification,
   replace each placement value with a node from the target's freshly generated
   environment, or omit `placement` so the target scheduler chooses. Revalidate
   before submission. This changes deployment binding, not the workload,
   treatment, resources, rounds, or repetitions.
3. **Let the agent adapt the design.** Generate the target environment and ask
   the original question again. The agent chooses legal placement from that
   descriptor and produces a new auditable specification.

This working tree also carries local `nodeSelector` edits in several Kubernetes
templates. They intentionally force this test cluster onto `cl-worker36` and
must not be included in a portable release. Removing placement from YAML is not
enough while those local template overrides remain. A portable repository must
leave templates unpinned and let the experiment's placement flags, or the
target scheduler, supply the binding.

An unchanged byte-for-byte specification can run elsewhere only if the target
also exposes the same node names and compatible resources. For a future
portable replay format, abstract roles such as `sut-node` would need a separate
per-cluster role-to-node binding; the current schema uses literal names.

## Evidence from the definitive run

The unedited successful chain predates the single-investigation layout and is:

| Role | Trajectory | Outcome |
|---|---|---|
| Initial design | `20260819T233939862899` | Submitted `1787175665`; one follow-up remained |
| First interpretation and follow-up | `20260820T003559431500` | Recorded comparison unresolved; submitted `1787179264` |
| Final interpretation | `20260820T015516527941` | Recorded every explicit question settled; final answer |

Both reports passed all seven validity checks. For each experiment, the
submitted YAML and archived `experiment.yml` had identical SHA-256 hashes. One
premature prose completion was rejected until the model called
`record_interpretation`, directly demonstrating enforcement rather than prompt
compliance alone.

The historical final `answer.md` predates both the self-contained answer
contract and the single-investigation layout. Its surrounding study record is
split across the three trajectory directories,
their two submitted YAML files, the first interpretation/follow-up answer, and
the two external result reports. Historical model output remains unchanged.

This supports the paper claim that, given machine-readable input and result
contracts, a tool-bounded agent can design, validate, submit, interpret, and
follow up on a supported benchmark while preserving an auditable record across
process boundaries.

## Known limits

- The catalog implements a narrow prototype surface, not every Bexhoma workload
  and system.
- Validation reports a conservative declared-timeout budget, not a calibrated
  runtime prediction; startup, teardown, and ordinary early query completion
  mean actual duration will differ.
- Environment validation checks declared capacity and may lack current free
  capacity.
- The filesystem lock serializes harness launches on one host/result root, not
  direct Bexhoma commands or cluster-wide submissions.
- The result root is read from Bexhoma's own `cluster.config`, so agent and
  benchmark cannot disagree about it; a checkout without that file is told to
  create one rather than defaulted to a path belonging to this cluster.
  Investigation trajectories, the draft inbox, and the submission-status
  registry are all written under that root's `agent/` subdirectory unless
  `--trajectories`/`--inbox`/`--status` override them, so a checkout holds no
  run artifacts of its own.
- The harness performs no cross-run validity check. A follow-up's
  interpretation may read and join the reports of its `follow_up_of` chain; the
  harness lists deployment differences but does not check that a shared level
  agrees. Experiments outside the chain stay unreadable.
- Exact cross-cluster numbers require pinned images and package versions plus
  captured hardware, storage, and runtime conditions.
- Temperature zero does not guarantee identical model decisions; exact model
  weights, tokenizer, and serving configuration are not archived by the
  trajectory.
- The optional local lifecycle can wait for shared GPU capacity but cannot
  create or reserve it.
- The pod's idle watchdog bounds how long a forgotten server holds a GPU, but it
  deliberately fails open: if its metric names stop matching a future vLLM, the
  server keeps running and the release falls back to an explicit shutdown.

## Documentation ownership

- This file is the single full pipeline and decision description.
- [README.md](README.md) is the single quick-start guide;
  `docs/AgentHarness.md` carries the same operating instructions in the
  published documentation and must be updated together with it.
- [HARNESS-CHECKS.md](HARNESS-CHECKS.md) is the user-facing explanation of
  what the harness checks, refuses and records; update it when a check, a
  threshold or a refusal kind changes.
- [WEAKNESSES.md](WEAKNESSES.md) is the open repair backlog.
- `contracts/contract_catalog.yml` and `contracts/contract_result.yml` are the
  normative machine-readable interfaces.
- `dev/Design-Catalog-Contract.md` and `docs/AgentResultContract.md` explain
  the broader reusable Bexhoma contracts.
- `design-decisions.md` and `prototype-architecture.md` are the original v0.1
  design record, kept for history.
