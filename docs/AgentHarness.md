# Agent Harness

Options, model servers, deployment, and internals of the agent in `agent/`.
For a first run, start at [Agent](Agent.md). The design rationale is in
`agent/ARCHITECTURE.md`.
What the harness checks, when it refuses and what it records is explained
without code in [What the harness checks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/agent/HARNESS-CHECKS.md).

## Commands

| Command | Does |
|---|---|
| `bexhoma agent lifecycle` | a whole investigation: design, benchmark, interpretation, follow-ups; starts and stops the bundled model server |
| `bexhoma agent design` | one design phase |
| `bexhoma agent interpret` | one interpretation phase |
| `bexhoma agent baseline` | the bare model's answer, without catalog, handbook or tools |
| `bexhoma agent validate` | validate a hand-written `experiment.yml`; no model, no cluster |
| `bexhoma agent study list` | one line per study |
| `bexhoma agent compare design` | the designs of several studies side by side, setting by setting |
| `bexhoma agent compare interpretation` | several interpretations of the same results side by side |

`bexhoma agent <x>` forwards its arguments unchanged to `python -m
agent.lifecycle` (lifecycle) or `python -m agent.harness.agent --phase <x>`
(design, interpret, baseline) or `python -m agent.harness.<x>` (validate, study,
compare).

## Configuration

A command-line flag overrides an exported variable, which overrides `.env`.

| Variable | Flag | Default | Meaning |
|---|---|---|---|
| `AGENT_MODEL` | `--model` | – | model name the endpoint serves |
| `AGENT_BASE_URL` | `--base-url` | `http://localhost:8001/v1` | OpenAI-compatible endpoint |
| `AGENT_API_KEY` | `--api-key` | `EMPTY` | credential; `EMPTY` for a server that checks none |
| `AGENT_INTERPRET_MODEL` | `--interpret-model` | `--model` | a different, usually stronger, model for interpretation |
| `AGENT_MODEL_SERVER` | – | `bundled` | who owns the endpoint, see *Model servers* below |
| `AGENT_ENABLE_THINKING` | `--enable-thinking` | off | ask a hybrid reasoning model (Qwen3, GLM-4.5) for thinking mode |
| `AGENT_EXTRA_BODY` | `--extra-body` (phase CLI only) | – | JSON added to every request, e.g. OpenRouter provider routing |
| `AGENT_METHOD` | `--method` | `agent/handbook/handbook.md` | design handbook; empty means none (the ablation arm) |
| `AGENT_BASELINE` | `--baseline` / `--no-baseline` | off | also answer with the bare model, as a separate investigation |
| `AGENT_RESULTS` | `--results` | `resultfolder` of `cluster.config` | Bexhoma's result root |
| `AGENT_ALLOW_PARALLEL_RUNS` | `--allow-parallel-runs` | off | submit while another agent experiment still runs |
| `AGENT_CLUSTER_LOGIN` | – | – | command that renews cluster credentials just before submission; stopped after 120 s |

The shipped `.env.example` sets `AGENT_BASELINE=1`, so a copied `.env` turns
the baseline on.

### `agent.lifecycle`

| Flag | Default | Meaning |
|---|---|---|
| `--task TEXT` / `--resume DIR` / `--execute IDS` / `--interpret IDS` | required, one of | new question; continue a submitted investigation; submit the validated designs of existing investigations; interpret their latest results (see [Running one step](#running-one-step)) |
| `--no-interpret` | off | with `--execute`: stop once the report exists |
| `--followups N` | 1 | follow-up experiments allowed in the whole investigation |
| `--attempts N` | 3 | validation calls per design or follow-up |
| `--max-tokens N` | 16384 | tokens per reply, thinking included |
| `--temperature T` | none sent | sampling temperature for every request; without it the model server's default applies, which each manifest in `agent/k8s` sets to the model card's value; `0` decodes greedily |
| `--catalog PATH` | `contracts/contract_catalog.yml` | input contract |
| `--environment PATH` | `environment.yml` | cluster snapshot; `""` skips placement checks (dry runs only) |
| `--dry-run` | off | design and validate, never submit |
| `--model-server-manifest PATH` | `MODEL_SERVER_MANIFEST` | vLLM manifest to deploy |
| `--server-script PATH` | `agent/model_server.sh` (`.ps1` on Windows) | server switch |
| `--server-start-attempts N` | 0 = until capacity | fail a stuck server start; use 3 on a new cluster |
| `--server-retry-seconds S` | 60 | wait between start attempts |
| `--poll-seconds S` | 30 | how often a running benchmark is checked |
| `--benchmark-timeout-seconds S` | 0 = wait forever | give a benchmark up after S; failed benchmarks are cleaned up by experiment code |
| `--unschedulable-timeout-seconds S` | 0 = wait forever | give a benchmark up once its pods were unschedulable for S |
| `--replicas N` | 1 | run N investigations of the task in step on one model server, needs `--allow-parallel-runs`; with `--interpret`, interpret each result N times, each in a copy of its investigation; not with `--resume` or `--execute` |
| `--root`, `--trajectories`, `--status`, `--inbox` | repository, `<results>/agent/…` | working locations |

### `agent.harness.agent` (one phase)

Takes the same model, endpoint, catalog, environment, method, location,
`--attempts`, `--followups`, `--max-tokens`, `--temperature`, `--dry-run` and
`--allow-parallel-runs` options, plus:

| Flag | Meaning |
|---|---|
| `--phase design\|interpret\|baseline` | which phase |
| `--task TEXT` | the question; for interpret it defaults to the archived hypothesis |
| `--run DIR` | continue this investigation (interpret) |
| `--report PATH` | interpret exactly this `report/index.md`, without trajectory or status |
| `--extra-body JSON` | request-body additions |
| `--run-record FILE` | write the investigation directory here; used by the lifecycle |
| `--no-summary-beside-result` | interpret: write `agent_summary.yml` only into the investigation's `summaries/`, not beside the result; used by the lifecycle for copies |

```sh
bexhoma agent design    --task "<question>" --followups 1
bexhoma agent interpret --run <resultfolder>/agent/<run-id> --followups 1
bexhoma agent interpret --report <resultfolder>/<code>/report/index.md --followups 0
```

An interpretation reads its result and the files its report links to. When
the result's `experiment.yml` sets `follow_up_of`, it also reads the reports of
that chain, and the harness writes their deployment differences to
`lineage.yml` in the phase directory. The design phase reads no result folder.

### `agent.harness.study`

```sh
bexhoma agent study list [--trajectories DIR] [--model TEXT] [--status STATUS]
```

One line per study under `<resultfolder>/agent/`: ID, model, scale factors,
status, number of experiments, and whether a baseline exists.

### `agent.harness.compare`

```sh
bexhoma agent compare design         ID|PATH [...] [options]
bexhoma agent compare interpretation ID|PATH [...] [--trajectories DIR] [--experiment CODE] [--csv DIR]
```

Both name studies the way `lifecycle --execute` does: by path, by folder name
under `--trajectories` (default `<resultfolder>/agent` from `cluster.config`),
or by a prefix of that name no other study has. A cohort names all of its
studies: its folder `<trajectories>/cohorts/<timestamp>`, the path to it, or
the timestamp alone; the cohort's logs say which investigation each lifecycle
ran. A cohort is looked for before a prefix, as the timestamp of a cohort of
replicas is also a prefix of their names. Wildcards are expanded by the command
and match studies only. Each study is compared once, in the order named. Exit
code 0 when something was compared, 1 when there was nothing to compare, 2 when
a name matches no study, or a rule file or the catalog cannot be read.

#### `compare design`

```sh
bexhoma agent compare design ID|PATH [...] [--trajectories DIR]
    [--phase initial|latest|all] [--keep-copies] [-d|--diff-only] [-w|--width N]
    [--raw] [--catalog FILE] [--no-stats] [--outlier-share F]
    [--groups FILE|NAME | --no-groups] [-o|--output FILE] [--csv DIR]
```

Puts the validated designs side by side, one row per setting (a flattened YAML
key path) and one column per design; it also takes experiment YAML files.
`--phase` picks the designs of each study: `initial` (default) the first
phase's, `latest` the last phase that validated one (a follow-up when an
interpretation authored one), `all` every one, labelled `<study>/<NN-phase>`
after the first. Of studies copied from one another (`copy_of` in `study.yml`,
as `lifecycle --interpret --replicas N` makes them) only the first named is
compared; `--keep-copies` compares all. When the studies ask different
questions (`task.txt`), the output says which column asks which.

The output has a **Runs** table (per design the model, the turns of its phase,
the `validate` calls and the checks that refused them, read from the
trajectory), the **Settings** matrix and the **Statistics** (per setting the
majority value, the other values, the outliers that at most `--outlier-share`
of the designs have, and how often each list item occurs; per model too when
there are several). Whether a row differs is decided on the values as the
catalog reads them (`--raw` compares them as written): an unset field counts as
its default, quantities by amount, lists of fixed values as sets. Each system's
knobs appear as Bexhoma resolves them (profile, `derive:`, `override:`) with
their source, and a setting every system has alike is shown once as
`systems[*]`.

A **Groups** section sorts each design into the first group of a rule file
whose conditions it meets and says what outcome to expect from it, e.g.
"PostgreSQL without ANALYZE: confounded baseline". What a design means depends
on the question, so rules belong to one question: a rule file may name it
(`question:`, the text of the `task.txt` it was written for; whitespace does
not count). Rule files live in `<trajectories>/groups/`, and the one written
for the question every design asks is used without being named; none means
no groups, several are refused. `--groups NAME` picks
`<trajectories>/groups/NAME.yml` and `--groups FILE` any file; rules written
for another question are used with a warning naming the designs that ask
something else. `--no-groups` leaves the section out.
`dev/agent/groups-pgduckdb-aggregation.yml` is an example. A condition names a `setting` as the matrix does (`systems[*]`
matches every system) and one operator: `is`, `is_not`, `in`, `not_in`,
`has_all`, `has_any`, `lacks_any`, `min_ge`, `min_lt`, `max_ge`, `max_lt`,
`items_lt`, `items_ge` or `written_contains`. A group lists its conditions
under `any:` or `all:`; one without conditions takes the rest.

A **Medoid** section (with the statistics, from three designs on) names the
most typical design: the one with the fewest differences to all the others,
followed by the next ones. It is a design an agent wrote, not one assembled
from the most common values, and it does not depend on how ties between common
values are broken. A difference is a setting whose values differ, each
counting 1, as the catalog reads them. Title and hypothesis are left out. A
knob both designs get from `derive:` follows from their resources and is not
counted again, while an `override:` counts. A resource's request and limit
count as one setting. When several designs tie, all are named, with the
settings they differ in. With more than one model, each model's own medoid is
shown too. `--no-stats` leaves the section out.

`--text FIELD` shows a field of every design in full, e.g. `--text hypothesis`,
one section per field; the option can be repeated, and a field is a dotted
path (`workload.name`). Within a section the most typical design comes first,
by the same differences as the medoid; with several models the designs are
grouped by model, and medoids are marked.

`--csv` writes `designs.csv` (per design its study, phase, file, run, group,
`distance_sum`, the sum of its differences to all other designs, and its title
and hypothesis in full),
`settings.csv` (the matrix, untruncated), `statistics.csv` (per setting and
value its count, share, unset count, models and designs) and `distances.csv`
(the differences between every pair of designs).

#### `compare interpretation`

Compares the interpretations of several studies, e.g. other models or the
copies of `lifecycle --interpret --replicas N`, from each study's own
`summaries/<code>.yml` (never the summary beside the result, which is whichever
interpretation wrote last). Per experiment it prints the verdicts, the
observations lined up on `(source, row, metric)` with the value each study
quoted, and the claims lined up on `(kind, factor, by, metrics)` with each
study's stance and finding (ranking, shape, or change and measure); a last
column says whether the studies that have an entry agree.

Each verdict is also checked against the study's own claims. The claims are
grouped by the question they answer, and each question takes one stance:
`supports`, `refutes`, `mixed` (both) or `open` (only neutral). `check` claims
are about validity and take no part. Read as a conjunction of the questions,
one refuting question implies `refuted`, all supporting imply `supported`,
anything else `inconclusive`. The column *against claims* says how the
recorded verdict relates to that: `follows`, `stronger than claims` (supported
or refuted where the claims leave it open), `weaker than claims` (inconclusive
where the claims settle it), `contradicts`, or `no claims` (none recorded, for
instance because the harness left them out after failed repairs). Each
experiment lists the verdicts that do not follow, with every question's stance
and claims. The questions come from the request, not from the hypothesis, so a
mismatch is a reason to read the record, not proof of a wrong verdict.

`--csv` also writes
`verdicts.csv` (with the implied verdict and each question's stance),
`observations.csv` (with each cell's factor levels) and
`claims.csv`, one row per entry, for analysis elsewhere.

### `agent.harness.validate`

```sh
bexhoma agent validate experiment.yml --environment environment.yml [--catalog PATH] [--indent 2]
```

Prints the verdict the design agent receives: `valid`, `{stage, message}`
errors, `environment_checked`, an estimate of runs, declared-timeout budget
and each system's worst-case memory, and, when several systems are compared,
`tuning_differences`: every setting whose value differs between them, with
its source (override, derive formula, profile, catalog default or template).
Exit code 0 when valid. `--environment` is required; `""` skips the
placement checks and says so in the verdict. Needs no model and no `agent`
extra.

## Model servers

`AGENT_MODEL_SERVER` decides who owns the endpoint:

- `bundled`: the lifecycle starts a vLLM Job on the cluster for each model
  phase and stops it while the benchmark runs.
- `external`: the endpoint already exists (hosted API, local Ollama); the
  lifecycle never touches a server.
- `shared`: several lifecycles run at once and share one server. Each starts it
  if it is down; none stops it. The pod's idle watchdog releases the GPU after
  20 minutes without a request.

With any endpoint, the agent resolves the model name against the endpoint's
model list (an endpoint serving exactly one model may name it freely), and
retries quota refusals with a growing wait.

**Bundled manifests** in `agent/k8s/`, selected with `--model-server-manifest`
or `MODEL_SERVER_MANIFEST`. Edit the storage class and GPU node labels in the
manifest for your cluster.

| Manifest | Model | GPU | Temperature |
|---|---|---|---|
| `vllm-qwen38-27b.yml` (default) | Qwen3.8 27B | H200, B200 | 0 |
| `vllm-glm45-air-int4.yml` | GLM-4.5-Air INT4 | H200, B200 | 0 |
| `vllm-llama33-70b-int4.yml` | Llama-3.3-70B INT4 (one tool call per reply) | H100, H200, B200 | 0 |
| `vllm-muse-glimmer-30b.yml` | Muse Glimmer 30B | H200, B200 | 0 |
| `vllm-gemma4-31b.yml` | Gemma 4 31B | H200 | 0 |
| `vllm-nex-n25-mini.yml` | Nex-N2.5-mini | H200, B200 | 0.7 |
| `vllm-ornith-15-35b-a3b.yml` | Ornith-1.5-35B-A3B | H200, B200 | 0.6 |
| `vllm-glm47-flash-30b.yml` | GLM-4.7-Flash | H200, B200 | 0.7 |

`agent/model_server.sh` (`.ps1` on Windows) reads:

| Variable | Default | Meaning |
|---|---|---|
| `MODEL_SERVER_CONTEXT`, `MODEL_SERVER_NAMESPACE` | none, required | where the server runs; the namespace must match `cluster.config` |
| `MODEL_SERVER_MANIFEST` | `k8s/vllm-qwen38-27b.yml` | manifest |
| `MODEL_SERVER_JOB`, `MODEL_SERVER_SERVICE` | `bexhoma-agent-model` | object names |
| `MODEL_SERVER_PORT` | 8001 | local port forward |
| `MODEL_SERVER_BASE_URL` | `http://localhost:$PORT/v1` | endpoint |
| `MODEL_SERVER_IN_CLUSTER` | 0 | 1 inside the cluster (no port forward) |
| `MODEL_SERVER_SHARED` | 0 | 1 never stops; set by `AGENT_MODEL_SERVER=shared` |
| `MODEL_SERVER_IDLE_SECONDS` | the manifest's, 1200 | seconds without a request until the watchdog releases the GPU; 0 never |
| `MODEL_SERVER_STOP_TIMEOUT_SECONDS` | 300 | wait for the Job to go |
| `KUBE_LOGIN_SCRIPT` | – | login refresh before kubectl calls |

`agent/model_server.sh down` releases the GPU at once. The watchdog checks
once a minute, so it releases the GPU up to a minute after the window has
passed. `MODEL_SERVER_IDLE_SECONDS` replaces the manifest's
`IDLE_SHUTDOWN_SECONDS` and is part of the server's generation: `up` replaces
a running server with another window, and refuses to when the server is shared.

**Hosted APIs.** `.env.example` has blocks for OpenRouter, OpenAI, Mistral,
local Ollama and the BHT API. For OpenRouter, pin one full-precision provider
through `AGENT_EXTRA_BODY`, as the block shows; otherwise OpenRouter may route
to a reduced-precision provider or one without tool calls. Tested models and
token limits are in the [agent README](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/agent/README.md).

## Running in Kubernetes

`agent/k8s/lifecycle-controller.yml` runs the lifecycle as a Job with its own
service account and a persistent volume for trajectories, status and results.
After a restart it resumes the newest submission instead of submitting again.

```sh
docker build -f agent/Dockerfile.lifecycle -t <registry>/bexhoma-agent:<tag> .
docker push <registry>/bexhoma-agent:<tag>
kubectl -n <ns> create configmap agent-lifecycle-input \
  --from-file=cluster.config=cluster.config --from-file=task.txt=task.txt
kubectl -n <ns> apply -f agent/k8s/lifecycle-controller.yml
kubectl -n <ns> logs -f job/<job-name>
```

Before applying, edit in the manifest: the image, the Job name and
`AGENT_LIFECYCLE_ID` (same new value), the ClusterRoleBinding subject
namespace, the state PVC storage class, and the model server's storage and GPU
labels. The Job's environment sets `AGENT_MODEL_SERVER`, `AGENT_METHOD`,
`AGENT_FOLLOWUPS`, `AGENT_ATTEMPTS` and `AGENT_MAX_TOKENS`; `AGENT_ROOT`,
`AGENT_STATE_ROOT`, `AGENT_INPUT_DIRECTORY` and `AGENT_TASK_FILE` only change
with the volume mounts.

## Parallel investigations

An agent-started benchmark holds a lock on the result root, so a second
investigation refuses to submit while the first one runs: two benchmarks on one
cluster measure each other. To run several anyway, pin them to different nodes
with `placement:` and start each with

```sh
AGENT_MODEL_SERVER=shared bexhoma agent lifecycle --allow-parallel-runs --task "<question>"
```

All shells must use the same manifest. A draft name already taken in the shared
inbox is saved as `name_01.yml`, `name_02.yml`, …

To ask the same question several times, run the investigations in step:

```sh
bexhoma agent lifecycle --replicas 3 --allow-parallel-runs --task "<question>"
```

The model server starts once when every replica needs it and stops once when
none does: all designs share one start, the benchmarks run without it, and all
interpretations, including the design of a follow-up, share the next. A replica
that reaches its final verdict, or fails, leaves; a follow-up round runs with
the replicas that proposed one. Each experiment starts as soon as its design
submits it. Each replica's phases write to
`<trajectories>/cohorts/<timestamp>/replica-<i>.log`; the console shows the
lifecycle messages, labelled by replica.

### Running one step

Design, benchmark and interpretation can also run one at a time, on
investigations that already exist. An investigation is named by its folder
name under `<trajectories>`, a unique prefix of it, or its path; several are
separated by commas and run in step on one model server, like replicas.

```sh
# 1. design only: each design is validated, nothing is submitted
bexhoma agent lifecycle --replicas 3 --allow-parallel-runs --dry-run --task "<question>"

# compare the designs
bexhoma agent compare design <cohort timestamp> --diff-only

# 2. run the benchmarks of some of them, without interpreting
bexhoma agent lifecycle --execute <id1>,<id2> --allow-parallel-runs --no-interpret

# 3. interpret one result ten times
bexhoma agent lifecycle --interpret <id1> --replicas 10
```

`--execute` submits the validated design of each investigation's latest phase:
its design, or the follow-up an interpretation authored. The design is validated
again against the current catalog and `environment.yml` first, and an
investigation whose latest phase validated nothing, or whose design already ran
or may still run, is refused before anything starts. The benchmark's
`bexhoma.log` and the archived specification and contracts go into
`phases/<n>-<phase>/<code>/`. A design whose earlier submissions all ended
without a report (`stopped` or `failed` in `status/<code>.json`) is submitted
again. `study.yml` keeps both experiments: the earlier one gets its standing
`stopped` and `superseded_by: <code>`, the new one `supersedes: <code>`, and
`answer.md` lists both. Without
`--no-interpret`, the lifecycle then continues like `--resume`: it interprets
the result and runs follow-ups within `--followups`. With `--no-interpret`, it
stops once the report exists, and the model server is never started. Several
investigations need `--allow-parallel-runs`.

`--interpret` interprets the latest result of each investigation once and
stops. The phase runs as a dry run: a follow-up it decides on is authored and
validated, not submitted, so `--execute` runs it. With `--replicas N`, each
investigation is first copied to `<id>-1` … `<id>-N` (the next free numbers),
and every copy interprets the result on its own. A copy is a study of its own:
its `study.yml` names it and records `copy_of`. The copies share one result
folder, so they keep their `agent_summary.yml` only in their own `summaries/`
folder, and the summary beside the result stays the one of the original
investigation. Every study reads its own `summaries/<code>.yml` first, for its
answer and for the ancestors of a follow-up.

The investigation does not store the options it was started with, so pass
`--execute` and `--interpret` the model options again: `--model` and
`--model-server-manifest` for the model that designed it, and `--max-tokens`
and `--enable-thinking` as before. Otherwise the defaults from `.env` apply.
`--followups` decides whether an interpretation may author a follow-up, and
`--attempts` how often that follow-up is validated.

## Internals

### Phases and budgets

| Phase | Context | Turn budget | Tools |
|---|---|---|---|
| design | fresh | 6 × attempts + 2 | `read_file`, `write_file`, `validate`, `submit` |
| interpret | fresh | 24 + 2, plus up to 4 repair turns and up to 9 prerequisite turns | `read_file`, `assess_comparison_quality`, `record_interpretation` |
| follow-up authoring | fresh | 6 × attempts + 2 | as design |
| baseline | fresh | 4 | none |

- A reply with only reasoning (no tool call, no answer) is nudged, and the
  next turn is sent with the chat template's reasoning switched off
  (`enable_thinking: false`) so the model acts instead of deliberating again.
  A stall on the last turn adds one turn for that retry. Three stalls in a row
  end the phase.
- An interpretation that ends without a structured record sets the study
  status to `failed`; rerunning that interpretation resumes the study.
- File text per context is capped at 60% of (context window − `--max-tokens`),
  at about 3.5 characters per token, or 110,000 characters when the server does
  not publish its window. Rereading unchanged text is free.
- A Markdown file over 24,000 characters can only be read by section (at most
  12,000 characters per read, continued by offset). Contracts and
  specifications are returned whole, up to 56,000 characters, or refused.

### Rules the harness adds

These are enforced by the harness itself. The contracts say what is legal and
claimable; the handbook says what is sound; the rules below say what the
harness lets the model do with them.
For the same rules in plain terms, with what they mean for the quality of a
result, see [What the harness checks](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/agent/HARNESS-CHECKS.md).

**Design**

- Before writing a specification the context must read the catalog, the
  environment, and the handbook's `## Navigation` chapter.
- Drafts can only be written into the inbox, as `.yml` or `.yaml`.
- `validate` may be called `--attempts` times. When the budget is spent, tools
  are withdrawn, except `submit` when the last validation passed.
- `--dry-run` removes `submit` from the tool list.

**Validation**, beyond the catalog's own schema:

- Every structural problem is reported in one verdict, not one per attempt.
- `discriminates` must name exactly the factors the experiment varies (M2.6).
  An experiment varying nothing is refused.
- The hypothesis must name an outcome a measurement could contradict (M1.1).
  It is refused when it uses only adequacy words ("handle", "acceptable",
  "scale well", …) with no direction, comparison or number.
- CPU and memory `request` must equal `limit` (M2.3).
- When two of CPU, memory and storage class are declared factors, each must
  vary alone in some pair of configurations (M2.1). The lists are paired by
  position, not crossed.
- A declared `storage_class` factor needs fresh volumes:
  `resources.storage.remove_existing: false` is refused, and an unpinned SUT
  draws a warning. By default only the first repetition loads into a fresh
  volume; `resources.storage.remove_per_repetition: true` reloads in every
  repetition (and is refused together with `remove_existing: false`).
- An experiment that compares anything needs `repetitions` at least the
  workload's `minimum_for_conclusions` (TPC-H: 3), otherwise at least 2 (M5.1).
- Against `environment.yml`: every storage class is marked usable; pinned nodes exist and are
  not tainted out; resource ceilings hold; a pinned benchmarking node can host
  the benchmarker pods of the largest round.
- Every verdict carries an estimate: number of runs and a declared-timeout
  budget, which assumes every query hits its timeout.

**Submission**

- Only the exact bytes that passed a full validation (catalog and environment)
  can be submitted, and only while catalog and environment are unchanged.
- A lock on the result root refuses a second agent-started benchmark while one
  runs, unless parallel runs are allowed.
- `AGENT_CLUSTER_LOGIN` runs first; a failure or a hang stops the submission.
- The experiment, catalog, result contract and environment are archived in the
  result folder; Bexhoma runs detached, so the agent can exit.

**Follow-up authoring**

- Runs in a fresh context that must reread catalog, environment and handbook.
- Receives the interpretation, the decision, and ancestors' `agent_summary.yml`
  in its prompt, and may read the reports of the `follow_up_of` chain, the
  just-interpreted result included; never trajectories.
- `follow_up_of` must equal the parent's experiment code.
- At least one execution-relevant field must change (everything except title,
  hypothesis, discriminates, follow_up_of). An approved independent repeat
  must change none of them.
- The decision's `workload_scope` fixes `active_queries`: `parent` keeps the
  parent's list (or its absence), `subset` must equal `target_queries`, and
  `full` omits it. Only `full` widens what the parent ran.

**Interpretation**

- Reads start at the report index, the archived `experiment.yml`, the result
  contract and the handbook; any other file becomes readable only once a page
  already read links to it.
- Before a verdict can be recorded, the context must have read the report index
  and its Tests, the result contract, and the handbook chapters `Navigation`,
  `M2`, `M3`, `M5`, `M7`, and must have run `assess_comparison_quality`.
  - The harness runs `assess_comparison_quality` on the result's
    `benchmarking.md` before the first turn and hands the result to the model.
  - A record refused for missing prerequisites names all of them at once. When
    that refusal leaves too few turns for the reads plus the record, the phase
    is extended by one turn per missing item, within the prerequisite turns.
  - The handbook is also served when only its file name is given, and a
    section is found whatever the level or case of the heading asked for.
- The assessor, not the model, computes the claims: sweeps over concurrency,
  CPU and memory, rankings of systems and storage classes, query coverage, suspect repetitions,
  validity scope. They are filed with the record; the model can only dispute
  them with a reason.
  - A sweep needs every declared level present. A step counts only when it
    exceeds both levels' standard errors (with a 5% noise floor), so shapes are
    descriptive, not significance tests.
  - Rounds with 0 or NaN in a metric measured nothing and are excluded.
  - A repetition 3× away from its peers' median is flagged, never dropped.
  - Any failed query withholds all claims. When the report has a completion
    table, claims are built from the complete phases instead, only if every
    level kept at least 2 complete repetitions; they carry `scope:
    complete_phases_only` and the completion per level. Per-query timings
    follow the same rule, from the complete-phases latency table.
  - YCSB summed throughput is checked against a common-duration approximation;
    above 20% excess the claim is withheld.
  - A failed monitoring check is scoped to its phases; query-failure checks to
    the incomplete phases; every other failed check counts against the whole
    result.
- The record is checked: verdict status and conclusion; every cited path read
  and inside this result or its `follow_up_of` chain, at least one inside this
  result, and a file cited from every earlier experiment a conclusion names by
  its code; a validity scope when checks failed, naming every
  incomplete phase when complete-phase claims are used; one assessment per
  explicit question ("settled" needs supported evidence and nothing missing);
  a consistent finish-or-follow-up decision (`workload_scope` is `parent`,
  `subset` with `target_queries`, or `full`; `full` only when this experiment
  ran a query subset).
- A refused record gets the reason back. After 4 refusals it is accepted
  incomplete: failing parts are dropped and no follow-up starts. A refusal for a
  missing prerequisite read or assessment does not count toward the 4. A refusal on
  the last turn earns a repair turn.

**Answer**

- The harness appends its own qualifications to the answer: withheld summed
  throughput, and an incomplete record.
- It writes `agent_summary.yml` into the result folder: code, parent,
  hypothesis, verdict, technical validity, unresolved question, any
  qualification, the study, the design (workload, scale factor, systems,
  levels per factor), the observations, and the harness version.
- Observations are the report values the verdict quotes, one table cell each:
  `source` (`<file>#<heading>`), `metric` (column) and `condition` (columns
  that pick one row; a table with a `phase` column also takes the factors the
  claims name, such as `cpu` and `system`, and the Phase Factors columns). The harness looks each one up and refuses a record whose
  value the report does not show; it adds the experiment code, the unit from
  the column name, the matched `row` (its `phase` where the table has one),
  the same however the condition picked it, and the phase's factor levels
  (`setup`). In a table with one column per connection the metric is the
  table's heading and the connection part of the row, and a quote may name
  the cell that way (`condition.connection`). A claim whose
  observations do not fit its kind is refused, e.g. a trend resting on two
  systems.
- Claims are what the verdict rests on: kind `value` (one observation),
  `comparison` (system or storage_class ranked), `trend` (concurrency, cpu or
  memory swept, with its shape), `interaction` (how the difference between the
  levels of `factor` changes along the ordered factor `by`: widens, narrows,
  reverses, constant or non_monotone, of the `absolute` difference or the
  `relative` one; at least four observations) or `check`, a stance toward the
  hypothesis,
  and `derived_from`, the observations (`o1`, ...) and claims of the
  comparison assessment (`a1`, ..., numbered by the harness) it rests on. A
  claim resting on an assessor claim keeps its ranking or shape; disagreement
  rests on observations and goes into `disputes`. A `supported` or `refuted`
  verdict needs a claim of that stance. `answer.md` lists each experiment's
  claims with the checked values behind them. They are empty only for an `invalid` verdict.
- When the study ends, `answer.md` lists the study's experiments from their
  summaries, each with a table of the settings that differ between its
  systems, then the model's answer unchanged.
- A dry run's design closes the study as `designed`. Its `answer.md` opens by
  saying that nothing ran and how to execute the design. `--execute` reopens
  the study and removes `answer.md`; every phase keeps the answer it wrote as
  `reports/<n>-<phase>-answer.md`.
- A phase report whose phase validated a specification comparing several
  systems ends with the same table, written by the harness.

### What a run writes

```
<resultfolder>/agent/
  <timestamp>/                         one study, named by its start time
    study.yml                          model, status, experiments with role, parent, standing, interpreting model
    task.txt                           the question
    trajectory.jsonl                   every prompt, reply, tool call, budget and outcome
    phases/<n>-<phase>/                validated-experiment.yml
    phases/<n>-<phase>/<code>/         one submission: specification, validation inputs, bexhoma.log
    phases/<n>-interpret/lineage.yml   deployment differences to the follow_up_of chain
    reports/<n>-<phase>.md             each phase's account
    reports/<n>-<phase>-reasoning.md   the model's reasoning, verbatim
    reports/<n>-<phase>-answer.md      the answer.md that phase wrote, kept when execute removes it
    answer.md                          the study's experiments, then the final answer
  inbox/                               drafts
  status/<code>.json                   running | finished | stopped | failed, for resume
<resultfolder>/<code>/agent_summary.yml
```

A benchmark whose process ended without a report is `stopped` once it had
created its result folder, else `failed`. A benchmark the lifecycle gave up on
stays `running`, since its process may still use the cluster.

Each start and stop of a model server the lifecycle owns adds a
`model_server` event to `trajectory.jsonl`: the node and GPU it ran on (from
the node's GPU feature discovery labels), the image, the vLLM version, and
when it was asked for, became ready and was stopped (`startup_seconds`,
`online_seconds`). Each stop also records `sampling`: the sampling parameters
(temperature, top_p, top_k, …) the server applied to the requests since it
started, read from vLLM's request log, so what a run got is measured, not only
configured. `agent/README.md` lists the fields.

### Which harness drove it

The prompts, the tool descriptions and the refusal messages are what the model
reads, so they are part of what a run measures. Each phase records the harness
in the `harness` field of the trajectory's `meta` record, and
`agent_summary.yml` carries `harness_version`:

- `version`: `HARNESS_VERSION` in `agent/harness/revision.py`, the label to
  compare runs by. Major: a tool or a phase changes, or the harness starts or
  stops reading a contract. Minor: text the model reads from the harness
  changes. Patch: nothing the model sees changes. A change inside a contract
  does not bump it: contracts have their own versions, and each phase's
  `meta` record carries the digests of the contracts it used
  (`catalog_sha256`, `result_contract_sha256`, `method_sha256`). Runs are
  compared by the harness version together with those.
- `text_sha256`: a digest of the text the harness can show the model. A test
  fails when it changes and `HARNESS_VERSION` does not.
- `sources_sha256`: a digest of the harness modules and the bexhoma validation
  modules, uncommitted edits included.
- `bexhoma_version`.

Nothing is read from git, so the record is complete in an installed package or
an image as well.

Every refusal carries a stable `kind` beside its message, e.g.
`changed_since_validate` or `below_minimum`; the wording may change between
versions, the kinds do not.

### Replay on another cluster

The maintained examples pin nodes by name. Elsewhere, keep the original file
for auditing, or copy it, replace `placement` with nodes from the new
`environment.yml` (or drop it), and revalidate. Or ask the original question
again and let the agent design for the new cluster. This working tree also
carries local `nodeSelector` edits in some Kubernetes templates; they must not
ship.

### Verification

```sh
python -m unittest tests.test_agent_harness tests.test_agent_query_evidence tests.test_harness_partial_results
```

No cluster and no model server are needed.
