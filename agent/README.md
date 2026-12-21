# Benchmark agent quick start

The prototype turns a research question into a catalog-valid benchmark,
submits it through Bexhoma, interprets the finished report, and may submit a
budgeted follow-up. See [ARCHITECTURE.md](ARCHITECTURE.md) for the full annotated
pipeline, contracts, module map, replay rules, and limitations.
[HARNESS-CHECKS.md](HARNESS-CHECKS.md) explains for users, without code, what
the harness checks, when it refuses and what it records.
[WEAKNESSES.md](WEAKNESSES.md) is the open repair backlog;
[design-decisions.md](design-decisions.md) and
[prototype-architecture.md](prototype-architecture.md) are the original v0.1
design record and are kept for history, not as current reference.

## The short path

Six commands take a fresh checkout from nothing to an answered question. Each
one is explained in full further down; the sections after
[One-command local lifecycle](#one-command-local-lifecycle) are operator
reference material — self-hosting the model server, the unattended Kubernetes
Job, driving the phases by hand, and replaying a run elsewhere — and are not
needed for a first run.

```sh
# 1. install with the agent extra, which ordinary bexhoma use does not include
python3 -m venv .venv && .venv/bin/pip install -e ".[agent]"

# 2. point bexhoma at the cluster, then edit the copy
cp k8s-cluster.config cluster.config

# 3. describe the cluster the agent will design against (writes ./environment.yml)
.venv/bin/bexhoma environment create

# 4. choose the model endpoint, then edit the copy
cp .env.example .env

# 5. answer a question end to end: design, benchmark, interpretation, follow-up
.venv/bin/python -m agent.lifecycle --task "<benchmark question>" --followups 1

# 6. continue an investigation whose benchmark was already submitted
.venv/bin/python -m agent.lifecycle --resume <result-folder>/agent/<run-id>
```

The run prints the investigation directory it writes to and, at the end, the
path of the final verdict. To check the installation without a cluster, run the
test suite in [Verification](#verification).

## The `bexhoma agent` command

Every agent entry point is also reachable through the `bexhoma` CLI, which is
often shorter to type and consistent with `bexhoma tpch run` and
`bexhoma environment create`:

```sh
bexhoma agent lifecycle --task "<benchmark question>" --followups 1
bexhoma agent design    --task "<benchmark question>"
bexhoma agent interpret --run <result-folder>/agent/<investigation-id>
bexhoma agent baseline  --task "<benchmark question>"
bexhoma agent validate  experiment.yml --environment environment.yml
```

Each subcommand forwards its remaining arguments unchanged to the module named
below (`bexhoma agent design` is `python -m agent.harness.agent --phase design`,
and so on), so every flag documented for the direct form works here too. The
command needs the `agent` extra and says so plainly if it is missing. The rest
of this guide uses the `python -m ...` form, which is exactly equivalent.

## Prerequisites

1. Create an environment and install the repository **with the agent extra**.
   The agent needs a client for its OpenAI-compatible server that ordinary
   bexhoma use does not, so a plain install will not run it:

   ```sh
   python3 -m venv .venv
   .venv/bin/pip install -e ".[agent]"
   ```

2. Configure bexhoma for the target cluster:

   ```sh
   cp k8s-cluster.config cluster.config   # then edit it
   ```

   The agent reads this file too, for the `resultfolder` that decides where
   results land. See the repository's configuration guide for the rest.

3. Provide an OpenAI-compatible model endpoint and the name it serves. The
   bundled self-hosted server below is one way; any such endpoint works.

4. Generate a current descriptor of the target cluster. Run this again whenever
   the cluster changes, since it is what grounds the agent's placement and
   sizing choices in reality. It writes `environment.yml` in the working
   directory, which every agent command reads by default:

   ```sh
   .venv/bin/bexhoma environment create
   ```

   Optionally add a hardware baseline, so the agent sees measured CPU, RAM,
   disk and network speeds instead of only specifications. It deploys short
   benchmark pods on every node, so it changes the cluster and takes minutes
   rather than seconds. `-xhwsc` also measures each named storage class on a
   throwaway volume, which is worth doing before a question about storage
   backends; name classes the descriptor marks `usable`. `-xhwt` raises the
   default 10-minute cap for larger clusters:

   ```sh
   .venv/bin/bexhoma environment create -xhw -xhwsc <class>,<class> -xhwt 30
   ```

   Add `-cx <context>` when the current kubectl context is not the target
   cluster. See [Environment](../docs/Environment.md) for every field and
   option. The in-cluster controller regenerates the descriptor without a
   baseline before each design, so a baseline is only available to local runs.

The active catalog is `contracts/contract_catalog.yml`. The current prototype
supports TPC-H with PostgreSQL and PgDuckDB, and YCSB with PostgreSQL.

Three documents govern a run. The catalog says what an experiment may express.
The result contract, `contracts/contract_result.yml`, says what may be claimed
from a finished result. The experiment design handbook, `agent/handbook/handbook.md`, says
what makes a design sound rather than merely legal: it is read before every
design and every follow-up, its digest is recorded in the trajectory, and the
few principles a machine can decide are enforced by the validator, which cites
them by identifier. `AGENT_METHOD` in `.env` says which handbook that is, and an
empty value designs without one, which is the other arm of the with/without
ablation. `--method` overrides the file for a single run, on the agent CLI and on
the lifecycle wrapper alike; any path that is not a file means no handbook.

The handbook's appendix (the local agent interface and the full source list)
sits beside it in `handbook_appendix.md`; the agent may read it but is not
required to. Each conversation may receive a limited amount of file text, sized
from the served context window minus `--max-tokens` (60% of the remainder, at
about 3.5 characters per token; 110,000 characters when the server publishes no
window). Re-reading unchanged text already returned costs nothing.

## Choosing the model server

Three settings decide which server answers the agent: `AGENT_MODEL` is the name
the server serves the model under, `AGENT_BASE_URL` is its OpenAI-compatible
endpoint, and `AGENT_API_KEY` is the credential (the placeholder `EMPTY` for a
server that checks none). Copy `.env.example` in the repository root to `.env`
and edit it; the agent CLI and the local lifecycle wrapper both read that file
at startup. It is ignored by git, so real API keys stay out of the history. The
lifecycle wrapper also keeps the key in the child process's inherited
environment rather than copying it into a command-line argument visible to
process-listing tools.

An exported shell variable overrides the file, and a command-line flag
(`--model`, `--base-url`, `--api-key`) overrides both, so one run can use a
different server without editing anything.

`.env.example` carries a ready block for each backend we use: the bundled vLLM
server through a local port forward, the same server reached by its in-cluster
service name, a local Ollama, OpenAI, Mistral, and OpenRouter (see
[Using OpenRouter](#using-openrouter)). Ollama and Mistral serve the
same protocol under a `/v1` path, so nothing but these three values changes.

Two differences are worth knowing when you leave the self-hosted server. The
agent first resolves the configured model name against the endpoint's model
list. A dedicated endpoint advertising exactly one model may choose its own
identifier, which the agent adopts; an endpoint advertising several models
requires an exact configured match. The agent then asks how long a context it
accepts and shrinks each turn's
output budget to fit; servers name that figure differently, so both the vLLM
spelling and the hosted one are read. A server that publishes neither leaves the
agent on the fixed per-turn ceiling `--max-tokens` sets, which still works but
loses that safety margin. And a metered API refuses turns once a per-minute
quota is reached, where a self-hosted server would simply queue them, so a
refused turn is retried with a widening wait before the phase gives up.

`AGENT_ENABLE_THINKING` (or `--enable-thinking`), off by default, pins the
served chat template's thinking mode on via `chat_template_kwargs` — vLLM's
documented switch for a hybrid reasoning model such as GLM-4.5-Air or
Qwen3 — rather than leaving it to the server's own default. It cannot force
non-empty reasoning on every turn: a hybrid model may still answer a
straightforward turn with none. It is off unless set because `ChatModel` is
generic to any OpenAI-compatible endpoint, and a stricter one (the OpenAI or
Mistral blocks in `.env.example`) could reject an unrecognised field.

`AGENT_EXTRA_BODY` (or `--extra-body`) is a JSON object added to every request
body, for fields an endpoint defines beyond the OpenAI API. OpenRouter is the
case it was added for; [Using OpenRouter](#using-openrouter) explains the
fields it takes. The object is recorded in each phase's `meta` event, so a
trajectory shows which routing produced it.

One more setting decides who owns the endpoint. `AGENT_MODEL_SERVER=bundled`,
the default, means the lifecycle wrapper below starts and stops the vLLM server
around every phase. `AGENT_MODEL_SERVER=external` means the endpoint is already
there — a hosted API, or an Ollama running on your machine — so the wrapper
only chains the phases and never touches a server. `AGENT_MODEL_SERVER=shared`
is for several lifecycles running side by side: each starts the vLLM server if
it is not running and reuses it if it is, but none stops it, because another
may still be using it; the pod's idle watchdog releases the GPU instead (see
"Running two investigations at once" below). Each block in `.env.example`
already carries the right value, and an exported `AGENT_MODEL_SERVER` overrides
the file for one shell, exactly as the three settings above do. The agent CLI
itself never starts a server in either case.

## Using OpenRouter

OpenRouter is a paid API that serves many models through one OpenAI-compatible
endpoint, so the agent needs no GPU and no model server. The benchmarks still
run on the cluster.

**1. Put the key and model in `.env`.** Create a key at
<https://openrouter.ai/keys>, copy `.env.example` to `.env`, and uncomment its
OpenRouter block:

```sh
AGENT_MODEL=google/gemma-4-31b-it
AGENT_BASE_URL=https://openrouter.ai/api/v1
AGENT_MODEL_SERVER=external
AGENT_API_KEY=sk-or-v1-replace-with-your-key
AGENT_EXTRA_BODY={"provider": {"order": ["crusoe"], "allow_fallbacks": false, "quantizations": ["bf16"]}, "reasoning": {"enabled": true}}
```

**2. Run.** Add `--dry-run` to stop once the design is validated, without
submitting a benchmark. The study is then `designed`, and its `answer.md` says
that nothing ran.

```sh
.venv/bin/python -m agent.lifecycle --task "<benchmark question>" --max-tokens 65536
```

The last `.env` line pins one provider at full 16-bit precision (BF16), forbids
falling back to any other, and turns thinking on. Without it OpenRouter picks
any provider, and some serve reduced-precision weights or lack the tool calls
the agent depends on. The lifecycle has no `--extra-body` flag, so this setting
always comes from `.env` or an exported variable.

**Other models.** Change `AGENT_MODEL`, the provider in `AGENT_EXTRA_BODY`, and
`--max-tokens`. Each provider below is the model's full-precision one on
OpenRouter as of 2026-09-27. If it is down, requests fail instead of being
rerouted; to run anyway, name another provider and drop `quantizations`, and
the run is then at lower precision.

| Model | `AGENT_MODEL` | Provider | `--max-tokens` |
|---|---|---|---|
| Gemma 4 31B | `google/gemma-4-31b-it` | `crusoe` | 65536 |
| Muse Glimmer 30B | `meta/muse-glimmer-30b` | `deepinfra` | 16384, the provider's cap |
| Qwen3.8 27B | `qwen/qwen3.8-27b` | `deepinfra` | 65536 |

**In the cluster.** Store the key as a secret, then set these entries in the
Job's `env` list in `agent/k8s/lifecycle-controller.yml`:

```sh
read -rs OPENROUTER_KEY   # paste the key; it is not echoed
kubectl -n <namespace> create secret generic agent-openrouter \
  --from-literal=AGENT_API_KEY="$OPENROUTER_KEY"
```

```yaml
- name: AGENT_MODEL
  value: google/gemma-4-31b-it
- name: AGENT_BASE_URL
  value: https://openrouter.ai/api/v1
- name: AGENT_MODEL_SERVER
  value: external
- name: AGENT_API_KEY
  valueFrom:
    secretKeyRef: {name: agent-openrouter, key: AGENT_API_KEY}
- name: AGENT_EXTRA_BODY
  value: '{"provider": {"order": ["crusoe"], "allow_fallbacks": false, "quantizations": ["bf16"]}, "reasoning": {"enabled": true}}'
- name: AGENT_MAX_TOKENS
  value: "65536"
```

## Self-hosted model server

`agent/k8s/vllm-qwen38-27b.yml` and `agent/model_server.sh` (`agent/model_server.ps1`
is its PowerShell port for Windows workstations) run a vLLM server on
the cluster. They are a convenience, not part of the pipeline: any
OpenAI-compatible endpoint does. If you use them, four values are specific to
the cluster they were written for.

| Manifest | Model | GPU node | Temperature | Notes |
|---|---|---|---|---|
| `vllm-qwen38-27b.yml` | Qwen3.8 27B | H200 or B200 | 1.0 | the default |
| `vllm-glm45-air-int4.yml` | GLM-4.5-Air INT4 | H200 or B200 (not H100) | checkpoint | quantized here from the full model |
| `vllm-llama33-70b-int4.yml` | Llama-3.3-70B INT4 | H100, H200 or B200 | checkpoint | one tool call kept per reply |
| `vllm-muse-glimmer-30b.yml` | Muse Glimmer 30B | H200 or B200 | checkpoint | first start downloads ~60 GB |
| `vllm-gemma4-31b.yml` | Gemma 4 31B | prefers H200 | checkpoint | not yet served self-hosted |
| `vllm-nex-n25-mini.yml` | Nex-N2.5-mini | prefers H200, or B200 | 0.7 | not on OpenRouter |
| `vllm-ornith-15-35b-a3b.yml` | Ornith-1.5-35B-A3B | prefers H200, or B200 | 0.6 | not on OpenRouter |
| `vllm-glm47-flash-30b.yml` | GLM-4.7-Flash | prefers H200, or B200 | 0.7 | not yet served self-hosted |

The temperature column is what a request gets when it sends none, which is
every agent request unless `--temperature` is given. A number is the model
card's recommendation, set as `DEFAULT_TEMPERATURE` in the manifest and handed
to vLLM as `--override-generation-config`; the lifecycle records it as
`default_temperature` in each `model_server` event. _checkpoint_ means the
manifest sets none, so the checkpoint's own `generation_config.json` decides.
`--temperature T` on `agent/lifecycle.py` or the phase agent overrides it for
every request of the run, and `--temperature 0` decodes greedily. top_p and
top_k always come from the checkpoint, since the harness never sends them.
`default_temperature` is what the server was configured with. What requests
actually got is recorded at each stop as `sampling` (see
[Where the model ran](#where-the-model-ran)), read from vLLM's request log.

The sections below give each manifest's reasons and caveats. Select one with
`MODEL_SERVER_MANIFEST=<path>` or `agent/lifecycle.py --model-server-manifest <path>`.

`agent/k8s/vllm-qwen38-27b.yml`, the default manifest, deploys Qwen3.8 27B
(`Qwen/Qwen3.8-27B-FP8`) at FP8 on the same vLLM image, with the `qwen3_coder`
tool and `qwen3` reasoning parsers and a 202752-token context. Its ~27 GB of
weights need an H200 or a B200. The model thinks by default. Its model card
recommends temperature 1.0, top_p 0.95 and top_k 20 in thinking mode, and
evaluated its coding-agent benchmarks at temperature 1.0 and top_p 0.95; the
manifest sets 1.0 as the server's default, and the checkpoint's generation
config supplies top_p 0.95 and top_k 20. The card gives the non-thinking mode
0.7, top_p 0.8 and presence_penalty 1.5 instead, and suggests a
presence_penalty between 0 and 2 against endless repetition, at some risk of
language mixing; the harness sets neither.

`agent/k8s/vllm-glm45-air-int4.yml` is an alternative manifest that deploys
GLM-4.5-Air at INT4 instead of Qwen3.8, using
`QuantTrio/GLM-4.5-Air-GPTQ-Int4-Int8Mix`. The INT4 requantizations of the
smaller REAP-82B-pruned checkpoint (MidnightPhreaker's GPTQ-INT4-gs32 and
AWQ-4bit repos) return 401 Unauthorized both from outside the cluster and from
this pod's own download step -- gated or private, and unreachable without a
Hugging Face account this deployment does not have -- so this manifest quantizes
the full, un-pruned GLM-4.5-Air instead (106B total / 12B active parameters,
~67GB of weights), and accepts only the H200 and B200 nodes, not the H100,
since 67GB leaves too little of an 80GB H100 for useful KV cache. Select it with
`MODEL_SERVER_MANIFEST=agent/k8s/vllm-glm45-air-int4.yml`, or per run with
`agent/lifecycle.py --model-server-manifest agent/k8s/vllm-glm45-air-int4.yml`;
either overrides the script's own default. See the comments at the top of that
file before relying on it.

`agent/k8s/vllm-llama33-70b-int4.yml` is a third alternative, deploying
Llama-3.3-70B at INT4 (`shuyuej/Llama-3.3-70B-Instruct-GPTQ`) instead of
Qwen3.8. Meta's own `meta-llama/Llama-3.3-70B-Instruct` repo is gated behind a
license acceptance this deployment cannot complete without a Hugging Face
account, the same friction the GLM manifest above hit; this community
requantization is confirmed public. At 42GB of weights it fits any of the
H100, H200 and B200 nodes with headroom to spare, unlike the GLM manifest. One capability gap
drove a harness change: vLLM's `llama3_json` chat template for the Llama 3
family can only represent a message with exactly one tool call once that turn
is replayed as history, and the model does sometimes return several in one
completion regardless of the parser's own documentation, so
`ChatModel.reply` in `agent/harness/model_client.py` now keeps at most one
tool call per reply unconditionally, for every backend, not just Llama's. A
model that really can batch several calls in one turn loses that ability;
this shows up as more turns per phase at most, not a failure. Select it with
`MODEL_SERVER_MANIFEST=agent/k8s/vllm-llama33-70b-int4.yml`, or per run with
`agent/lifecycle.py --model-server-manifest agent/k8s/vllm-llama33-70b-int4.yml`.

`agent/k8s/vllm-muse-glimmer-30b.yml` deploys Meta's Muse Glimmer 30B
(`meta-models/Muse-Glimmer-30B`) on Meta's own vLLM image, with the
`muse_glimmer` tool and reasoning parsers and the model's native 131072-token
context, on either the H200 or the B200. Select it with
`MODEL_SERVER_MANIFEST=agent/k8s/vllm-muse-glimmer-30b.yml`, or per run with
`agent/lifecycle.py --model-server-manifest agent/k8s/vllm-muse-glimmer-30b.yml`.
Its first start downloads roughly 60GB and loads it from Ceph, which took
45 minutes on 2026-09-21; the startup probe allows 66.

`agent/k8s/vllm-gemma4-31b.yml` deploys Google's Gemma 4 31B
(`google/gemma-4-31B-it`) on the released vLLM v0.29.0 image, with the `gemma4`
tool and reasoning parsers, vLLM's own Gemma 4 tool chat template, image and
audio inputs switched off, and a 131072-token context. It prefers the H200,
leaving the benchmark's B200 free. Select it with
`MODEL_SERVER_MANIFEST=agent/k8s/vllm-gemma4-31b.yml`, or per run with
`agent/lifecycle.py --model-server-manifest agent/k8s/vllm-gemma4-31b.yml`.
This manifest has not yet been served.

`agent/k8s/vllm-nex-n25-mini.yml` deploys Nex-N2.5-mini
(`nex-agi/Nex-N2.5-mini`), a mixture-of-experts model with 35B parameters and
about 3B active per token, on the same vLLM image, with the `qwen3_coder` tool
and `qwen3` reasoning parsers and a 131072-token context. Its ~70 GB of BF16
weights need an H200 or a B200; it prefers the H200. OpenRouter lists no
provider for it, so this manifest is the only way to run it. Run it at the
temperature its model card recommends, 0.7, which the manifest sets as the
server's default: at temperature 0 it fell into repetition loops that ran to
the token limit on 2026-09-28. Select it
with `MODEL_SERVER_MANIFEST=agent/k8s/vllm-nex-n25-mini.yml`, or per run with
`agent/lifecycle.py --model-server-manifest agent/k8s/vllm-nex-n25-mini.yml`.

`agent/k8s/vllm-ornith-15-35b-a3b.yml` deploys Ornith-1.5-35B-A3B
(`ornith-ai/Ornith-1.5-35B-A3B`), a mixture-of-experts reasoning model with
36B parameters and about 3B active per token, unquantized on the same vLLM
image, with the `qwen3_xml` tool and `qwen3` reasoning parsers and a
202752-token context, the same as Qwen3.8 and GLM-4.7-Flash. Like Nex, its
~72 GB of BF16 weights need an H200 or a B200, it prefers the H200, and it is
not on OpenRouter. Its weights keep a 100Gi volume of their own, as GLM's and
Llama's do. The model card recommends
temperature 0.6, which the manifest sets as the server's default; top_p and
top_k come from the checkpoint's own generation config.
Select it with `MODEL_SERVER_MANIFEST=agent/k8s/vllm-ornith-15-35b-a3b.yml`, or
per run with
`agent/lifecycle.py --model-server-manifest agent/k8s/vllm-ornith-15-35b-a3b.yml`.

`agent/k8s/vllm-glm47-flash-30b.yml` deploys GLM-4.7-Flash
(`zai-org/GLM-4.7-Flash`), Zhipu's mixture-of-experts reasoning model with
about 30B parameters and about 3B active per token, unquantized on the same
vLLM image, with the `glm47` tool and `glm45` reasoning parsers and its full
native 202752-token context, the same as Qwen3.8 and Ornith. Its architecture
(`glm4_moe_lite`, latent attention in every layer), tokenizer and tool-call
format are unrelated to the Qwen lineage of Qwen3.8 and Ornith. Its ~62.5 GB of
BF16 weights need an H200 or a B200; it prefers the H200 and keeps a 100Gi
volume of its own. The weights are tagged MIT on Hugging Face, with no LICENSE
file in the repository. The model thinks by default. The card evaluated its
agentic benchmarks at temperature 0.7 and top_p 1.0: the manifest sets 0.7 as
the server's default, over the checkpoint's 1.0; top_p stays at 1.0, since the
checkpoint's generation config sets none. Select it with
`MODEL_SERVER_MANIFEST=agent/k8s/vllm-glm47-flash-30b.yml`, or per run with
`agent/lifecycle.py --model-server-manifest agent/k8s/vllm-glm47-flash-30b.yml`.
This manifest has not yet been served.

### Starting a run by hand

Bring the server up with the manifest you want, then start the investigation.
The server publishes its model under the repository name plus the downloaded
revision, but a self-hosted endpoint serves exactly one model, so the harness
adopts whatever it finds and the `--model` you pass only has to be readable:

```sh
export MODEL_SERVER_NAMESPACE="<writable namespace>"
MODEL_SERVER_MANIFEST=agent/k8s/vllm-muse-glimmer-30b.yml agent/model_server.sh up
python agent/lifecycle.py \
  --model-server-manifest agent/k8s/vllm-muse-glimmer-30b.yml \
  --model meta-models/Muse-Glimmer-30B \
  --task "<the question to investigate>"
```

The wrapper starts and stops the server itself, so the `up` above is optional;
run it first when you want the weights loaded before the clock starts. Swap
both manifest paths and the model name for `agent/k8s/vllm-gemma4-31b.yml` and
`google/gemma-4-31B-it` to run Gemma instead. `--followups N` allows follow-up
experiments, and `--baseline` also answers the question with the bare model
for comparison (off by default).

Either model also runs without any manifest or GPU through OpenRouter; see
[Using OpenRouter](#using-openrouter).

All eight manifests use the same Job and service names, so only one can be up
at a time, and their weights stay on persistent volumes -- a shared one, or
their own for GLM-4.5-Air, Llama, Ornith and GLM-4.7-Flash -- so switching between them never
re-downloads any of their weights and none needs deleting. Kubernetes cannot
change a Job's pod template in place, though, so switching which manifest is
deployed needs the server brought down first:

```sh
agent/model_server.sh down   # or agent/model_server.ps1 down
MODEL_SERVER_MANIFEST=agent/k8s/vllm-glm45-air-int4.yml agent/model_server.sh up
```

The switch does carry a safety net: it replaces a live Job automatically when
its `bexhoma.local/model-server-generation` annotation does not match the one
in the manifest being applied (or `MODEL_SERVER_GENERATION`, when set), so `up`
with a different manifest swaps the model by itself. With
`AGENT_MODEL_SERVER=shared` it refuses instead, since another lifecycle may be
using the running model, and the wrapper retries until that Job is gone.

**Context and namespace** are environment variables, and the manifest itself
pins neither, so these decide where the server objects are created.

```sh
export MODEL_SERVER_CONTEXT="<kubeconfig context>"
export MODEL_SERVER_NAMESPACE="<writable namespace>"
```

The context defaults to the one on this development machine. The namespace has
no default and `agent/model_server.sh` refuses to run without it, because the
switch writes it into the kube context as well, where every later
namespace-less `kubectl` call inherits it; a default would quietly place both
the model server and the benchmark in whichever account that default named.
Export it for a direct call, or put `MODEL_SERVER_NAMESPACE` in `.env` when
`agent/lifecycle.py` is driving the switch. The in-cluster lifecycle Job
needs neither: it reads its own namespace and passes that down.

Bexhoma must use the same namespace: set
`credentials.k8s.context.<kubeconfig context>.namespace` in `cluster.config` to
the same value. See the repository's main quick start and the configuration
guide for creating that cluster entry.

**Login** defaults to an OIDC helper script that exists on this machine only.
On a cluster reached through an ordinary kubeconfig there is nothing to refresh,
so point it at a no-op:

```sh
export KUBE_LOGIN_SCRIPT=/bin/true
```

**Storage class and GPU labels** are edited in the manifest, because no default
can be right for both clusters. Set `storageClassName` to one your account can
claim 150Gi from, and change the node affinity to match how your cluster labels
its GPU nodes. Both are commented in the file.

Getting the GPU labels wrong fails quietly rather than loudly: the pod stays
unschedulable, and startup waits for capacity by design instead of reporting an
error. When first bringing this up on a new cluster, pass
`--server-start-attempts 3` so a misconfiguration surfaces as a failure, and
check `kubectl describe job/bexhoma-agent-model` if it does.

## One-command local lifecycle

For this cluster's local testing, the wrapper starts vLLM for model phases,
stops it while benchmarks run, waits for the exact report, repeats the cycle for
a follow-up, and leaves the server down after the final answer:

```sh
AGENT_MODEL=qwen3.8-27b \
.venv/bin/python -m agent.lifecycle \
  --task "<benchmark question>" \
  --followups 1
```

With `AGENT_MODEL_SERVER=external` in `.env` the same command drives Mistral,
OpenAI, or a local Ollama end to end: design, benchmark, interpretation, and an
approved follow-up run without anyone starting a phase by hand, and no server is
started or stopped along the way.

```sh
.venv/bin/python -m agent.lifecycle --task "<benchmark question>"
```

The ablation's other arm is the same command with the handbook switched off,
either by leaving `AGENT_METHOD` empty in `.env` or for one run:

```sh
AGENT_METHOD= .venv/bin/python -m agent.lifecycle --task "<benchmark question>"
```

With `--baseline` (or `AGENT_BASELINE=1`), before the design phase the wrapper also answers the question with the bare
model — no catalog, handbook, or tools — as its own investigation, so the full
pipeline's answer can be read against what the model alone would have said. Its
`answer.md` path is printed and referenced from the design trajectory. It is
off by default. The same phase is available on
its own with `python -m agent.harness.agent --phase baseline --task "..."`.

Results land wherever `cluster.config` declares its `resultfolder`, which is the
same setting bexhoma itself reads, so the two cannot disagree. A relative value
there resolves against the repository. Override it for one run with `--results`,
or for a shell with `AGENT_RESULTS`.

The model pod accepts any node its manifest's `gpu` selector lists (H200 or B200
for most manifests), whichever schedules first. Startup retries indefinitely
when none has a free GPU. To fail
after a bounded number of attempts, add for example
`--server-start-attempts 3`. A zero benchmark timeout waits indefinitely; use
`--benchmark-timeout-seconds <seconds>` when unattended work needs a deadline.
While it waits, `up` prints once a minute what it is waiting for: the
scheduler's latest refusal while the pod pends, then the server's latest log
line while it loads. `MODEL_SERVER_START_TIMEOUT_SECONDS` (2400) counts from
when the pod is scheduled; the wait for a GPU before that is unbounded unless
`MODEL_SERVER_SCHEDULE_TIMEOUT_SECONDS` is set. The pod reads its weights into
the page cache before vLLM starts, because sequential reads from the Ceph
volume are several times faster than vLLM's own mmap loading.
Pods the scheduler refuses are logged but may pend indefinitely by default;
`--unschedulable-timeout-seconds <seconds>` gives such a benchmark up and cleans
it up once they have been refused that long.
If the submitted benchmark process is definitively failed or has exited without
a report, the wrapper invokes Bexhoma's experiment-scoped cleanup for that exact
code. It does not remove shared monitoring, dashboard, or message-queue objects.

After a terminal disconnect, resume an investigation that already submitted an
experiment without resubmitting it:

```sh
AGENT_MODEL=qwen3.8-27b \
.venv/bin/python -m agent.lifecycle \
  --resume <result-folder>/agent/<run-id>
```

`agent/lifecycle.py` and `agent/model_server.sh` remain usable as local
operator commands. The autonomous Job described below packages the same tested
phase loop and server switch behind in-cluster credentials; neither path changes
the model-facing agent interface.

If you run phases by hand instead of through the wrapper, nothing shuts the
model server down at the end. The pod covers that case itself: it releases the
GPU once twenty minutes pass without a request (checked once a minute). Set
`MODEL_SERVER_IDLE_SECONDS` (e.g. `600` in `.env`) to change that window, or to
`0` to keep the server up until something deletes it. It replaces
`IDLE_SHUTDOWN_SECONDS` in the manifest that is applied, and it is part of the
server's generation (`bexhoma.local/model-server-generation` gets `-idle<seconds>`),
so `up` replaces a running server with another window instead of reusing it; a
shared server is left alone and `up` fails. Running `agent/model_server.sh down`
is still the quickest way to hand the GPU back.

The server runs as a Kubernetes Job, so what the watchdog leaves behind cleans
itself up too: ten minutes after the pod ends as `Completed`, Kubernetes deletes
the Job and the pod (`ttlSecondsAfterFinished` in the manifest). Read why it
stopped before then with `kubectl logs job/bexhoma-agent-model`. An `up` in the
meantime replaces the finished Job itself. Container restarts count against the
Job's `backoffLimit`, so a server that keeps crashing ends the Job and frees
the GPU rather than restarting forever. A bare `bexhoma-agent-model` pod left
over from before the server ran as a Job is deleted by the next `up` or `down`.

## Running two investigations at once

An agent-started run takes an exclusive lock on the result folder, so a second
run refuses to submit while the first is still benchmarking. That is a
measurement policy, not a filesystem constraint: BeXhoma already gives every
experiment its own directory, named by the experiment code. Serial execution is
the default because two benchmarks sharing a cluster measure each other.

Pass `--allow-parallel-runs` to the agent CLI to submit anyway. The run then
starts alongside the one already in flight and records that it did so in its
trajectory, so a later reader knows the timings were not taken on a quiet
cluster. Pin the two investigations to different nodes with `placement:` before
doing this, or the numbers will describe the interference rather than the
systems.

Both runs can share one inbox. A draft name that another run already holds is
saved under the next free counter, `name_01.yml`, `name_02.yml` and so on,
instead of overwriting the other run's draft.

To run several complete investigations at once, start one lifecycle per shell
with a shared model server and parallel runs allowed:

```sh
AGENT_MODEL_SERVER=shared python agent/lifecycle.py --allow-parallel-runs --task "<question 1>"
AGENT_MODEL_SERVER=shared python agent/lifecycle.py --allow-parallel-runs --task "<question 2>"
AGENT_MODEL_SERVER=shared python agent/lifecycle.py --allow-parallel-runs --task "<question 3>"
```

`AGENT_ALLOW_PARALLEL_RUNS=1` in `.env` does the same as the flag. All shells
must use the same manifest. The first lifecycle to need the model starts it,
the others reuse it, and nobody stops it: the pod's idle watchdog releases the
GPU once no lifecycle has sent a request for a while, typically during the
benchmarks, and the next lifecycle that needs the model starts it again. When
the lifecycles run in step, that restart is paid once for all of them.

To ask one question several times, let one process keep the lifecycles in
step:

```sh
python agent/lifecycle.py --replicas 3 --allow-parallel-runs --task "<question>"
```

The replicas share one server, which starts once when every replica needs it
and stops once when none does. The designs share one start, the server is down
while the benchmarks run, and the interpretations share the next start. The
design of a follow-up is part of the interpretation phase, so it uses the same
start. A replica that reaches its final verdict, or fails, leaves the cohort,
and a follow-up round runs with the replicas that proposed one. Each experiment
starts as soon as its own design has submitted it. Each replica's phases write
to `<trajectories>/cohorts/<timestamp>/replica-<i>.log`. `--resume` continues
one investigation, so it does not combine with `--replicas`.

Each step can also run on its own, on investigations that already exist,
named by folder name, unique prefix or path:

```sh
python agent/lifecycle.py --replicas 3 --allow-parallel-runs --dry-run --task "<question>"
python -m agent.harness.compare design <cohort timestamp> --diff-only
python agent/lifecycle.py --execute <id1>,<id2> --allow-parallel-runs --no-interpret
python agent/lifecycle.py --interpret <id1> --replicas 10
```

`--execute` validates the design of each investigation's latest phase again
and submits it, then continues like `--resume`, or stops at the report with
`--no-interpret`. `--interpret` interprets the latest result once, as a dry
run, so a follow-up is only validated and `--execute` runs it. With
`--replicas N` it copies each investigation to `<id>-1` … `<id>-N` first; the
copies keep their `agent_summary.yml` in their own `summaries/` folder, not
beside the shared result. See `docs/AgentHarness.md`, "Running one step".

## Autonomous Kubernetes lifecycle

For an unattended investigation, use the Kubernetes Job in
`agent/k8s/lifecycle-controller.yml`. A Job is used instead of a bare Pod so
Kubernetes restarts the controller after a node or process failure. Its
persistent volume stores trajectories, status, and results. On restart, the
controller resumes the newest durable submission instead of designing and
submitting it again. If Kubernetes replaced the Pod during a benchmark, the
controller reacquires the shared run lock and resumes BeXhoma orchestration with
the same experiment code and immutable submitted specification.

Build and publish the controller image from the repository root:

```sh
docker build -f agent/Dockerfile.lifecycle \
  -t <registry>/bexhoma-agent:<tag> .
docker push <registry>/bexhoma-agent:<tag>
```

Put the question alone in `task.txt`. Create the two input files as a ConfigMap
in the writable namespace:

```sh
kubectl -n <namespace> create configmap agent-lifecycle-input \
  --from-file=cluster.config=cluster.config \
  --from-file=task.txt=task.txt
```

The supplied `cluster.config` remains the source of cluster-specific service,
port, storage-class, and monitoring settings. At startup, the controller writes
a private runtime copy with the Pod's namespace, service-account context, and
persistent result directory. If the source file contains more than one context,
set `AGENT_SOURCE_CONTEXT` in the Job to the entry whose cluster-specific
settings should be copied.

Before applying the manifest, edit these explicit portability values:

1. Replace the controller image placeholder.
2. Give the Job and `AGENT_LIFECYCLE_ID` the same new investigation name.
3. Set the ClusterRoleBinding subject namespace from `replace-me` to the target
   namespace. This read-only cluster permission lets the environment refresh
   list nodes, storage classes, and priority classes.
4. Set the lifecycle-state PVC's storage class if the cluster has no suitable
   default. Also apply the model-server storage and GPU-label choices described
   above.

Then apply and follow the controller log:

```sh
kubectl -n <namespace> apply -f agent/k8s/lifecycle-controller.yml
kubectl -n <namespace> logs -f job/<job-name>
```

The controller uses its service account directly, so it does not depend on a
workstation's expiring Keycloak or OIDC login. Its write authority is limited
to the selected namespace. The language model still receives only the catalog,
environment, result contract, and phase tools; it never receives Kubernetes or
terminal access.

The catalog's `max_sut_experiment` field defaults to one, so an agent-submitted
experiment loads and benchmarks its system configurations sequentially unless the
design says otherwise. This prevents comparison systems from sharing benchmark
resources and prevents two cold-cache generators from writing the same raw TPC-H
directory. Query streams within one active system remain concurrent according
to `rounds`. The cluster-wide `max_sut` has no default, so an experiment waits
for other experiments' SUTs only when its design sets it.

## Portable phase-by-phase operation

Design and submit:

```sh
.venv/bin/python -m agent.harness.agent \
  --phase design \
  --task "<benchmark question>" \
  --model "<served model>" \
  --base-url "<OpenAI-compatible endpoint>" \
  --followups 1
```

After the emitted experiment code has a finished `report/index.md`, continue
the same investigation:

```sh
.venv/bin/python -m agent.harness.agent \
  --phase interpret \
  --run <result-folder>/agent/<investigation-id> \
  --model "<served model>" \
  --base-url "<OpenAI-compatible endpoint>" \
  --followups 1
```

To interpret a result independently of local trajectory, status, or cluster
configuration files, point at its exact entry point. This is the portable form
of the supervisor's one-result workflow:

```sh
.venv/bin/python -m agent.harness.agent \
  --phase interpret \
  --report /path/to/results/<experiment-code>/report/index.md \
  --task "<question this experiment tests>" \
  --model "<served model>" \
  --base-url "<OpenAI-compatible endpoint>" \
  --followups 1
```

When `--task` is omitted, the harness uses the archived experiment's hypothesis
or title. Interpretation starts from that one report and follows only its local
links. When the archived `experiment.yml` sets `follow_up_of`, the reports of
that chain are readable as well, and the harness writes their deployment
differences (Bexhoma version, catalog hash, nodes, CPU models, kernels, images)
to `lineage.yml` in the phase directory. The result contract's `lineage` step
says when levels of two experiments may be joined into one answer. No other
experiment is readable merely because it shares the same result root, and the
design phase reads no result folder at all.

Design and `--run` continuation take the result root from `cluster.config`
unless `--results` or `AGENT_RESULTS` overrides it. Standalone `--report`
interpretation derives the root from the selected result path when none is
configured.

If interpretation submits a follow-up, wait for that report and invoke the same
command with the same investigation path. Otherwise the investigation's
top-level `answer.md` contains the interpretation of the current result, which
may join it with the earlier results of its chain. Earlier interpretations
remain separate phase reports. Follow-up authoring receives each ancestor's
compact `agent_summary.yml` in its prompt and may read the reports of the
chain, the just-interpreted result included. Use `--dry-run` to design and
validate without submission.

To validate a specification you already have, without running the design model
at all, call the validator directly:

```sh
.venv/bin/python -m agent.harness.validate experiment.yml \
  --environment environment.yml \
  --catalog contracts/contract_catalog.yml --indent 2
```

It prints the same structured verdict the design agent's `validate` tool
receives — the `valid` flag, a list of `{stage, message}` errors, whether the
environment was checked, the run, timeout and worst-case memory estimate, and
the settings that differ between the compared systems with their source — and
exits 0 when the
specification is valid and 1 otherwise. It touches no cluster, no model server,
and no GPU: `agent/harness/validation.py` only reads the experiment, catalog,
and environment files and never imports the model client, so no `agent` extra,
served model, or network access is needed to run it. `--environment`
is required; pass an empty string to skip the placement and resource-ceiling
checks, which the verdict then records in its `environment_checked` field.

This is a stricter superset of the repository's plain
[`validate_experiment.py`](../validate_experiment.py): both resolve the
experiment against the catalog and check placement/resources against
`environment.yml`, but this one also enforces the experiment design
handbook's decidable principles (falsifiable claim, fixed envelope, factor
attribution, repetitions) and reports a run-count and declared-timeout-budget
estimate. Use the plain validator for a quick catalog/placement check with no
extra install; use this one when the result needs to pass the same gate the
design agent's own `validate` tool enforces.

Validation reports both the expanded benchmark-phase count and a conservative
declared-timeout budget. The latter assumes every active query reaches its
per-query deadline, so it is a cost ceiling for comparing designs rather than a
prediction of elapsed time. When only particular queries remain unresolved, the
follow-up decision records those query numbers and authoring is required to use
the same `active_queries` subset. A full-workload follow-up remains possible,
but its decision must state why the broader cost is scientifically necessary.

Interpretation runs a deterministic quality and result assessment before
accepting the model's conclusion. Where query-level data exists, it separates
completion of the planned query set from speed on the common successful
queries, marks whole-workload throughput non-comparable when a planned query
errored, and surfaces unusually different repetitions as warnings. Independently
of workload name, it uses the archived `discriminates` factors to compute
ordered concurrency, CPU, and memory shapes and categorical system and
storage-class rankings.
The harness files those computed claims beside the model's verdict. The model
can dispute a claim with a reason; it does not have to copy the computed values
back. Evidence checks establish that the cited files were read from this result,
not that their contents support the conclusion. Failed monitoring checks also
carry exact affected phases and whether performance metrics remain usable.

## Outputs

Investigations are written under the `agent/` subdirectory of the result folder
`cluster.config` declares, beside the benchmark results themselves, so a
checkout keeps no run artifacts of its own. Override the location with
`--trajectories`. Two more directories live there as siblings of the
investigation directories: `inbox/`, where the design and follow-up-authoring
agents draft specifications before they validate, and `status/`, the registry
of `<experiment-code>.json` files behind `list_results` and the operator
wrappers' resume logic. Override them with `--inbox` and `--status`.
A status file says `running` from submission until the lifecycle sees the
report, when it becomes `finished`, or sees the benchmark's process exit
without one, when it becomes `failed`. A benchmark the lifecycle gives up on
or stops waiting for keeps `running`, because its bexhoma process may still
be using the cluster.

The design invocation creates the investigation directory there, named by
its start time only, e.g. `<result-folder>/agent/20260827T111847490995/`
(`-NN` is appended when two start in the same microsecond). The name never
changes and is the study ID. Every interpretation and follow-up appends to the
same directory:

- `study.yml`: the study record, written only by the harness: the design
  model, the status (`running`, `answered`, `incomplete`, `no_experiment`
  with its reason `refused`, `design_failed` or `budget_exhausted`, `failed`
  with a `failure` text when an interpretation ended without a record,
  `followup_failed` when an interpretation recorded its verdict and chose a
  follow-up but no follow-up specification validated, `no_closing_answer` when
  an interpretation recorded its verdict but the model wrote no closing answer
  (the phase stays incomplete), or `designed` when a dry run validated a design
  that `--execute` has not run yet; interpreting again reopens a `failed`,
  `followup_failed` or `no_closing_answer` study), and each
  experiment the study ran with its role (`initial`, `follow_up`, `repeat`),
  parent, scale factor and standing (`sound`, `qualified` or `failed`, derived
  from the result folder, or `stopped` when its benchmark ended without a
  report); a phase executed again after that lists both experiments, linked
  by `superseded_by` and `supersedes`;
- `trajectory.jsonl`: the append-only record of all phases, prompts, reasoning,
  tool calls, stages, hashes, budgets, and outcomes;
- `task.txt`: the original question;
- `phases/<number>-<phase>/`: the validated specification of that phase, and
  per submission a folder `<code>/` with the immutable submitted
  specification, validation inputs and Bexhoma log;
- `reports/<number>-<phase>.md`: each phase's own account, then, when the
  phase validated a specification comparing several systems, a harness-written
  table of the settings that differ between them and where each value comes
  from, ending with the model of that phase (see
  [Which model answered](#which-model-answered));
- `reports/<number>-<phase>-reasoning.md`: that phase's model-authored
  turn-by-turn reasoning trace, rendered verbatim from the trajectory;
- `reports/<number>-<phase>-answer.md`: the `answer.md` that phase wrote, kept
  when executing a design or follow-up later removes `answer.md`;
- `answer.md`: created when the study ends. It lists the study's experiments,
  built by the harness from each one's `agent_summary.yml` with the table of
  its differing settings from its archived `experiment.yml`, followed by the
  final interpretation's answer according to the archived result contract,
  unchanged. A study without an experiment states its reason and the design
  phase's account. A dry run's design says that nothing ran, then gives the
  design phase's report.

`bexhoma agent study list [--model TEXT] [--status STATUS]` prints one line per
study: ID, model, scale factors, status, number of experiments, and whether a
baseline exists. `bexhoma agent compare design ID|PATH [...]` puts the
validated designs of several studies side by side, setting by setting, with how
each came about and, from the rule file in `<trajectories>/groups/` written
for their question (or `--groups FILE|NAME`), sorted into groups. `bexhoma agent compare interpretation ID|PATH [...] [--experiment CODE]
[--csv DIR]` puts the interpretations of several studies of the same results
side by side: verdicts, the observations each quoted (lined up on the cell),
and the claims each made (lined up on kind, factor and metrics), and says where
they agree. It also checks each verdict against the study's own claims, grouped
by question, and marks a verdict stronger or weaker than its claims, or
contradicting them; `--csv` writes the same as long tables.

### Which model answered

The agent works with any model behind an OpenAI-compatible endpoint. Each phase
records which one it used, in the `meta` record of the trajectory
(`model_provenance`), at the end of its report and of `answer.md`, and in the
`model` field of `agent_summary.yml`:

- A model served by a manifest in `agent/k8s/` is published as
  `<Hugging Face repository>@<commit>`, so the record names the repository and
  the revision of the weights, e.g. _Model: Qwen/Qwen3.8-27B-FP8, weights
  revision 1a2b3c4d5e6f from https://huggingface.co/Qwen/Qwen3.8-27B-FP8._
  The same weights can be downloaded again to repeat a run.
- Any other name is the provider's, e.g. on OpenRouter: _Model:
  google/gemma-4-31b-it via openrouter.ai. The weights are not pinned: the
  provider may serve other weights under this name._ Only the host of a public
  endpoint is named; local and cluster endpoints are not.

### Where the model ran

`agent/lifecycle.py` appends a `model_server` event to the trajectory each
time it starts or stops a server it owns (`AGENT_MODEL_SERVER` `bundled` or
`shared`, not `external`). The first start comes before the design phase has
created the investigation, so it is written once the design phase has.

- `action: up`: `requested_at`, `answered_at` and `startup_seconds` (waiting
  for a GPU and loading the model), `attempts`, and the server's facts.
- `action: down`: `requested_at` and the facts read just before the stop.
  `stopped: true` adds `stopped_at` and `online_seconds`, the time from
  `pod_ready_at` to the stop. A shared server is left to its idle watchdog
  (`stopped: false`).
- `sampling` (on `down`): the sampling parameters the server applied, read
  from its request log before the stop (the manifests start vLLM with
  `--enable-log-requests`, which logs each request's resolved
  `SamplingParams`). `since` is when the start answered, `requests` how many
  requests the log holds from then on, and `settings` one entry per distinct
  combination of `temperature`, `top_p`, `top_k`, `min_p`,
  `repetition_penalty`, `presence_penalty`, `frequency_penalty` and `seed`,
  with its `requests`. A server shared by a cohort counts every replica's
  requests. A count below the phase's model calls means the log was cut
  (kubelet rotates large logs). `sampling: {error: ...}` says why the log
  could not be read; no `sampling` means no pod was found.
- The facts: `pod`, `container` (the server's), `node`, `pod_scheduled_at`,
  `pod_ready_at`, `gpus_requested`, `image` and `image_id` of the server
  container, `idle_shutdown_seconds` (the watchdog window it was started
  with), `gpu`
  from the node's GPU feature discovery labels (`product`, `memory_mib`,
  `family`, `count_on_node`, `driver`, `cuda`), and `vllm_version` from the
  server's `GET /version` (on `up` only). `pod: null` means no server pod was
  running. When Kubernetes could not be read, `facts_error` says what was
  missing; the run goes on.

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

Each submitted result folder archives the exact experiment, input catalog,
result contract, and environment descriptor used for validation, and the
`handbook.md` and `handbook_appendix.md` the design was written under (none
when it ran without a handbook). The interpretation reads the current handbook;
the archived copy records what the design followed.
After successful interpretation, it also contains `agent_summary.yml`: the
experiment code, `follow_up_of`, hypothesis, scientific verdict, technical
validity, unresolved next question, and the observations: every report value
the verdict quotes, as one table cell the harness looked up and checked (or
the mean over the repetitions of one phase, computed from its cells), and
the claims the verdict rests on, each with the observations or assessor claims
behind it. Its evidence paths are relative to that
result folder, a file of an earlier experiment of the chain as
`../<code>/<path>`, so the lineage remains portable to another machine. An
interpretation the harness accepted incomplete, after repeated refusals of its
record, also carries `incomplete_record`, naming the parts that were left out.
A result whose summed throughput the harness could not vouch for also carries
`measurement_restriction`, the qualification it appended to the answer.
If Bexhoma takes longer than the startup wait to create that folder, the design
phase still returns its assigned code and records `starting`; the staged inputs
are copied into the folder when it becomes observable.

## Replay on another cluster

The example runs pin `sut`, `loading`, and `benchmarking` to the local node
`cl-worker36`. For another cluster, generate its environment and either replace
those three values with valid target nodes or omit the `placement` block before
revalidation. Do not ship this working tree's local hard-coded Kubernetes
`nodeSelector` overrides; portable templates must remain unpinned.

## Reference: flags and environment

A flag overrides the environment, and the environment overrides `.env`. Flags
with no environment form are marked with a dash.

| Flag | Environment | Meaning |
|---|---|---|
| `--interpret-model` | `AGENT_INTERPRET_MODEL` | model for the interpretation phase; defaults to `--model`, so the verdict can run on a stronger model than the design |
| `--attempts` | `AGENT_ATTEMPTS` | validation calls allowed per authoring phase (default 3: one first attempt plus two repairs) |
| `--followups` | `AGENT_FOLLOWUPS` | follow-up budget; the Job defaults to 1 |
| `--temperature` | — | sampling temperature for every request; by default none is sent and the model server's default applies (see [Self-hosted model server](#self-hosted-model-server)); `0` decodes greedily |
| `--poll-seconds` | — | how often the lifecycle polls a running benchmark (default 30) |
| `--server-retry-seconds` | — | wait between model-server start retries (default 60) |
| `--server-start-attempts` | — | model-server start attempts; 0 retries until capacity returns |
| `--run-record` | — | file a phase writes its investigation directory into; set by the lifecycle wrapper so concurrent agents find their own directory |

`agent/model_server.sh` reads these variables, all optional except the
namespace:

| Variable | Default | Meaning |
|---|---|---|
| `MODEL_SERVER_MANIFEST` | `k8s/vllm-qwen38-27b.yml` | manifest to deploy |
| `MODEL_SERVER_JOB`, `MODEL_SERVER_SERVICE` | `bexhoma-agent-model` | Job and Service names |
| `MODEL_SERVER_PORT` | `8001` | local port for the port forward |
| `MODEL_SERVER_BASE_URL` | `http://localhost:$PORT/v1` | endpoint the agent is pointed at |
| `MODEL_SERVER_IN_CLUSTER` | `0` | `1` when running inside the cluster |
| `MODEL_SERVER_SHARED` | `0` | `1` never stops the server; set by `AGENT_MODEL_SERVER=shared` |
| `MODEL_SERVER_STOP_TIMEOUT_SECONDS` | `300` | wait for the Job to disappear on stop |

`AGENT_CLUSTER_LOGIN` names a command the harness runs to refresh the cluster
credential just before an experiment is submitted, because a design phase can run
for hours and outlast a login that was valid at launch. A command that hangs is
stopped after 120 seconds.

The in-cluster controller Job also reads `AGENT_ROOT` (default `/opt/bexhoma`),
`AGENT_STATE_ROOT` (`/state`), `AGENT_INPUT_DIRECTORY` (`/input`) and
`AGENT_TASK_FILE` (`<input>/task.txt`). Change them only when mounting the
volumes elsewhere.

## Verification

```sh
.venv/bin/python -m pytest \
  tests/test_agent_harness.py \
  tests/test_agent_lifecycle.py \
  tests/test_agent_query_evidence.py -q
```
