# scripts/

Helper and maintenance scripts for the bexhoma project.
Scripts connect to a Kubernetes cluster and invoke the Python bexhoma CLI (`bexhoma <subcommand>`).

---

## Directory structure

```
scripts/
├── test-docs-*.sh / *.ps1   # paired experiment-runner scripts (one per topic)
├── docs-stream-1..3.sh / .ps1  # all test-docs-* scripts in three parallel streams
├── test-reference-experiments.sh / .ps1  # release gate of minor releases: 10 runs copied from test-docs-*, BEXHOMA_PARALLEL at a time
├── testfunctions.sh / .ps1  # shared helper functions (sourced at script start)
├── build.sh / build.ps1     # Docker image build and push helpers
├── run_collector_validations.sh / .ps1
│                            # run all validate_collector_*.py scripts
├── validate_collector_*.py  # unit-level validators for collector output (zips in tests/validations/)
├── compare-commands.py      # cross-check flags between .sh, .ps1, and docs
├── scan-docs.py             # report experiment metadata for every doc log reference
├── demo-runs.py             # summary of all recorded demo runs: logs_tests/SUMMARY.md and the README badge; --release-gate X.Y.Z checks the reference logs, --performance-table prints their key metrics
├── replace-docs.py          # patch docs with fresh summary content from logs_tests/
├── result_baseline.py       # record/compare what bexhoma makes of finished runs (guards a refactoring)
├── convert-to-lf.ps1        # normalize line endings to LF + UTF-8 no-BOM (Windows)
├── _reorder_flags.py        # reorder bexhoma flags to canonical order in test scripts
├── _sync_docs.py            # sync example commands in docs/ from test-docs-*.sh
├── _sync_ps.py              # sync test-docs-*.ps1 to match their .sh counterparts
└── _sync_cases_sh.py        # regenerate test-docs-cases.sh from test-docs-cases.ps1
```

---

## Bash and PowerShell variants

Every test script exists in two platform variants that run the same experiments:

| Variant | Platform | Invocation |
|---|---|---|
| `.sh` | Ubuntu / Linux | `bash scripts/test-docs-collector.sh` |
| `.ps1` | Windows | `.\scripts\test-docs-collector.ps1` |

Both variants connect to the same Kubernetes cluster.
The PowerShell scripts set `$PYTHON` at the top of the file — adjust this path to match your local Python environment.

Shared helper functions live in `testfunctions.sh` and `testfunctions.ps1` and are sourced at the start of every test script.
They provide:

- `wait_process` / `Wait-BexhomaProcess` — polls until no `python <name>.py` process remains; called after every `bexhoma` invocation.
- `report_result $? "<label>"` / `Write-ExperimentResult $LASTEXITCODE "<label>"` — the status line after a `bexhoma` call: `[DONE] <label>` if it returned 0, `[FAIL] <label>  (exit N)` otherwise. bexhoma returns 1 if a test of the summary failed or the run crashed; skipped tests and warnings do not fail. In PowerShell `$?` is not the exit code (Windows PowerShell sets it to `$false` for `2>&1` on a native command), `$LASTEXITCODE` is, also behind `| Out-File`.
- `report_total` / `Write-ExperimentTotal` — `[SUMMARY] N of M experiments failed`, called before `clean_logs` / `Invoke-CleanLogs` at the end of a script.
- `clean_logs` / `Invoke-CleanLogs` — strips kubectl token warnings and extracts `## Show Summary` sections from each `.log` file into `<basename>_summary.md` files. Both leave logs and summaries as UTF-8 without BOM with LF line endings; `Invoke-CleanLogs` does not touch a file that needs no change.
  Off by default: the call at the end of a script only cleans with `BEXHOMA_CLEAN_LOGS=1` (bash) or `$env:BEXHOMA_CLEAN_LOGS = '1'` (PowerShell). By hand: `source scripts/testfunctions.sh; clean_logs --force` or `. .\scripts\testfunctions.ps1; Invoke-CleanLogs -Force`.
  Logs that another process has open for writing (runs of other scripts that are still going) are skipped: rewriting them in place mixed them up with other logs. On Linux the check needs `lsof`.

---

## test-docs-* scripts — producing documentation examples

The `test-docs-*` scripts are the primary source of example output shown in the documentation pages.

Each script runs a fixed sequence of bexhoma benchmark experiments for one topic (a DBMS, a benchmark type, or a feature set) and writes log files to `logs_tests/`.
`clean_logs`/`Invoke-CleanLogs` (enabled with `BEXHOMA_CLEAN_LOGS=1`, or called by hand with `--force`/`-Force`) extracts the `## Show Summary` section of each log into a matching `_summary.md` file in the same directory.

The summary files are the content embedded inside ` ```markdown ``` ` blocks in the `docs/` pages.

`test-docs-reset` is a check: it runs every reset script of `-ar` (one run per DBMS and benchmark, two rounds each, logs `docs_reset_*.log`), and its header lists what to check in the logs (see "Reset scripts" in `docs/DBMS.md`).
`test-docs-durability` is a check of the same kind for `-xld durable|relaxed|unsafe`: one run per DBMS, benchmark and level with durability scripts (and a few without, e.g. TiDB), logs `docs_durability_*.log`; its header lists what to check.
Their pages `docs/Test-Reset.md` and `docs/Test-Durability.md` show the commands and link the summaries on GitHub instead of embedding them.
`test-docs-clients` measures the clients (data generator, loader, benchmarker) of every benchmark for `docs/Example-Clients.md`. The clients must have the nodes to themselves, so it starts with `wait_cluster_idle` / `Wait-ClusterIdle`: it waits until no bexhoma experiment has had a pod in the namespace (SUT, workers, pools, loaders, benchmarkers) for 5 checks in a row, 60 s apart. When the other scripts run in parallel streams, queue it at the end of one of them; it starts once all of them are done.

`docs-stream-1`, `docs-stream-2` and `docs-stream-3` (`.sh` / `.ps1`) run all `test-docs-*` scripts in three parallel windows of about the same total run time, e.g. `.\scripts\docs-stream-1.ps1` in the first window.
`test-docs-clients` and then `test-docs-modes` close stream 1: `test-docs-modes` deletes all objects of a benchmark in the namespace (`kubectl delete all -l app=bexhoma,usecase=...`), so it must not run next to other streams. `test-docs-reset` and `test-docs-yugabytedb` share a stream, since both install the helm release `bexhoma`.
A new `test-docs-*` script has to be added to one of the streams (`tests/test_docs_streams.py`).

**Node variables** (set at the top of each script, or inherited from `testfunctions.sh/.ps1`);
these are also the defaults used by `test-docs-collector.ps1` / `test-docs-collector.sh`:

| Variable | Default | Role |
|---|---|---|
| `BEXHOMA_NODE_SUT` | `cl-worker38` | Kubernetes node for the DBMS pod |
| `BEXHOMA_NODE_LOAD` | `cl-worker19` | Kubernetes node for loader pods |
| `BEXHOMA_NODE_BENCHMARK` | `cl-worker19` | Kubernetes node for benchmarker pods |
| `BEXHOMA_MS` | `1` | Max simultaneous DBMS configurations (`-ms`) |

**Log file naming:** `logs_tests/doc_<benchmark>_<topic>[_N].log` — e.g. for
`test-docs-collector.ps1` / `.sh`, which additionally produce multi-tenant
variants: `docs_<benchmark>_postgresql_collector[_tenants_<isolation>][_N].log`.

**Comment style in `.sh`:** a heading comment block immediately before each `bexhoma` call
lists every parameter of that call, one `# -flag value   description` line per flag, in the
same order as the flags in the call (including flags that share a command line — each gets
its own comment line). The description starts at column 32 (0-indexed); use 1 space minimum
when the flag+value is longer.

**Comment style in `.ps1`:** inline `<# ... #>` block comments on the same line as each
parameter (the only syntax compatible with PowerShell backtick line continuation — `#` line
comments cannot follow a `` ` ``).

**Comment alignment (both variants):** descriptions aligned to column 32. The one exception is
`-ne "$BEXHOMA_NUM_TENANTS,$BEXHOMA_NUM_TENANTS"` (49 chars) which lands at column 50.

**Flag ordering** inside every `bexhoma` call follows the canonical group order below
(target → identity → timing → sweep → parallelism → topology → resources → node pinning).
Flags not used by a particular benchmark are simply omitted. Within each group the flags
are listed alphabetically except where noted:

| Group | Flags | Notes |
|---|---|---|
| A — Target | `-dbms`, `-sf` | what to test and at what scale |
| B — Benchmark identity | `-xbt`, `-xwl` | suite type, workload letter |
| C — Benchmark timing | `-xqr`, `-xrt`, `-xsd` | query repeats, ramp-up, duration |
| D — Throughput targets | `-xtb`, `-xnbf`, `-xnlf` | base target, then multiplier factors |
| E — Sweep dimensions | `-nc`, `-ne` | repetitions, parallel client counts |
| F — Loading parallelism | `-nlp`, `-nlt` | pods then threads |
| G — Benchmarking parallelism | `-nbp`, `-nbt` | pods then threads |
| H — SUT topology | `-xnsr`, `-nw`, `-xnpd`, `-nwr`, `-nws` | SUT replicas, worker nodes, PD nodes (TiDB only), worker replicas/shards |
| I — Connection pooling | `-xnpp`, `-xnpi`, `-xnpo` | pod count, inbound, outbound |
| J — Post-load init | `-xii`, `-xic`, `-xis`, `-xcol` | **logical order** (indexes → constraints → statistics → columnar) |
| K — Query/load modifiers | `-xld`, `-xlit`, `-xnls`, `-xrcp`, `-xshq` | alphabetical |
| L — Extra features | `-xbatch`, `-xconn`, `-xdt`, `-xio`, `-xkey`, `-xlat`, `-xli`, `-xmet`, `-xop`, `-xsbs` | alphabetical |
| M — Monitoring | `-m`, `-ma`, `-mc` | alphabetical |
| N — Experiment control | `-ms`, `-sl`, `-ss`, `-t` | alphabetical |
| O — SUT resources | `-lc`, `-lr`, `-rc`, `-rr` / `-rct`, `-rg`, `-rgt` / `-rsr`, `-rsrp`, `-rss`, `-rst` | three sub-groups: RAM+CPU, node labels, storage — alphabetical within each |
| P — Multi-tenancy | `-mtb`, `-mtn`, `-mtv` | alphabetical |
| Q — Node pinning | `-rnn`, `-rnl`, `-rnp`, `-rnb` | **flow order** (SUT → loaders → pooling → benchmarkers); always on one line in `.sh` |

### Conventions for new test scripts

**Shared setup (both `.sh` and `.ps1`)**
- Source `testfunctions.sh` / dot-source `testfunctions.ps1` at the very top; this sets default node/path variables and waits for any pre-existing jobs.
- Override `BEXHOMA_MS` after sourcing when the script intentionally uses a value other than 1 (e.g., `BEXHOMA_MS=2` for DatabaseService which compares two DBMS simultaneously).
- Pass `-ms $BEXHOMA_MS` to every `bexhoma` call. If the DBMS of one call must run one after another, add `-mse 1`. Do not use `-ms 1` for that: `-ms` counts the DBMS of the whole cluster, so the run would wait for the other streams. Only `test-docs-clients` uses `-ms 1`, since it must be alone in the cluster.
- Call `wait_process "<name>"` / `Wait-BexhomaProcess "<name>"` after every `bexhoma` invocation.
- Follow every `bexhoma` call directly with `report_result $? "<label>"` / `Write-ExperimentResult $LASTEXITCODE "<label>"`, and end the script with `report_total` / `Write-ExperimentTotal` before `clean_logs` / `Invoke-CleanLogs`.

**Bash-specific**
- The `bexhoma <name>` command line carries no inline flags — all flags appear on their own continuation lines (each ending with `\`).
- Two exceptions to one-flag-per-line: post-load init flags (`-xii`, `-xic`, `-xis`, and/or `-xcol`) may share one line; node-pinning flags (`-rnn`, `-rnl`, `-rnb`) always share one line.
- Precede every `bexhoma` call with a heading comment block: one `# -flag [value]   description` line per flag, **in the same order** as the flags in the call (including flags that share a command line — each gets its own comment line).
- Redirect both stdout and stderr with `&>$LOG_DIR/<logfile>`.

**PowerShell-specific**
- The `bexhoma <name>` command line carries no inline flags — all flags appear on their own lines (each followed by `` ` ``).
- One CLI parameter per line, each followed by a `<# description #>` comment.
- All `<#` comments aligned to column 32 (pad with spaces; use `1` space minimum for overlong prefixes).
- Use backtick `` ` `` for line continuation; it must be the absolute last character on the line.
- Redirect both stdout and stderr with `2>&1 | Out-File <log> -Encoding utf8`.

---

## Python utility scripts

### `demo-runs.py`

Counts the recorded demo runs (every log referenced from `docs/`, once) as passed, failed, warn or unchecked, and writes
`logs_tests/SUMMARY.md` (one row per run, failed first) and `logs_tests/demo-runs-badge.json` (the README badge).
A run failed if a test failed or its evaluation crashed, and warns if only warnings are left.
Nothing is run: the numbers describe the logs as committed. Run it after `Invoke-CleanLogs` and commit both files.
`--check` exits with 1 if they are stale; the workflow `demo-runs.yml` does that on every pull request.

```
python scripts/demo-runs.py
python scripts/demo-runs.py --check
```

### `scan-docs.py`

Scans `docs/*.md` for log-file references and reports experiment metadata for each one.

```
python scripts/scan-docs.py
```

Output columns: doc file, log file, experiment code, duration, bexhoma version, passed/failed test counts, and whether the `.log` / `_summary.md` files exist locally.
Also reports missing log files and log files in `logs_tests/` that no doc references.

### `replace-docs.py`

Patches `docs/*.md` in-place by replacing the content of every ` ```markdown ``` ` block (identified by the preceding log-file name) with the matching `_summary.md` from `logs_tests/`.

```
python scripts/replace-docs.py
```

Run this after executing test-docs scripts to refresh the embedded example output in the docs.

### `compare-commands.py`

Cross-checks `bexhoma` flag sets across all three sources — `.sh` scripts, `.ps1` scripts, and `docs/*.md` bash blocks — and reports any disagreements per log file.

```
python scripts/compare-commands.py
```

Useful for catching drift when a command is updated in one place but not the others.

### `convert-to-lf.ps1`

Rewrites `.md`, `.txt`, `.sh`, and `.py` files under `docs/`, `logs_tests/`, `images/`, and `scripts/` as UTF-8 without BOM with LF line endings.
`.ps1` files are intentionally left untouched (CRLF is fine for PowerShell).

```powershell
.\scripts\convert-to-lf.ps1
```

The Python sync scripts (`_reorder_flags.py`, `_sync_docs.py`, `_sync_ps.py`, `_sync_cases_sh.py`, `replace-docs.py`) and `Invoke-CleanLogs` all write with explicit LF and do not need this script as a follow-up.
`convert-to-lf.ps1` is useful for one-off corrections or after editing files directly in a Windows text editor.

### `validate_collector_*.py`

Unit-level validators for the collector evaluation notebooks.
Each script reads the experiment codes from the collector logs of `test-docs-collector` in `logs_tests/`, runs the corresponding collector class on their results, and checks that all expected DataFrames are non-empty and contain the required columns.
The logs per script, the shared setup and the checks are in `validate_collector_common.py`.

The results are kept as one zip per code in `tests/validations/`:

- By default (locally), the results are read from the result folder of `cluster.config`. A result without zip is archived to `tests/validations/`, a zip without result folder is extracted there. After a new run of `test-docs-collector`, commit the new zips and delete the old ones.
- With `--zips`, neither `cluster.config` nor the result folder is used: the zips are extracted into a temporary folder, and a code without zip fails. This is how CI runs them (`tests/test_collector_validations.py`), which also checks that every code in the logs has a zip and every zip belongs to a log.
- `--preview` shows `head()` of every DataFrame.

Run individually or via `run_collector_validations.sh` / `run_collector_validations.ps1`; both pass their options to every script, e.g. `run_collector_validations.sh --zips`.
`PYTHON` sets the interpreter of the runners (default `python`), e.g. `PYTHON=/path/to/env/python.exe scripts/run_collector_validations.sh`.

A script starts with `scripts/` on its import path, so it imports the bexhoma that is installed in the environment. That is the working copy only after `pip install -e .`; otherwise set `PYTHONPATH` to the repository root, as `tests/test_collector_validations.py` does.

---

## Sync/convert scripts

These scripts (`_` prefix) keep the three representations of each `bexhoma` command — bash test scripts, PowerShell test scripts, and doc examples — consistent with each other.
Run them from the repository root whenever commands are added or changed.

### `_reorder_flags.py`

Reorders the flags in every `bexhoma` call in `test-docs-*.sh` and `test-docs-*.ps1` to match the canonical group order defined above under "Flag ordering".
Also reconstructs the preceding comment block in `.sh` files and the inline `<# … #>` comments in `.ps1` files to match the new order.

```
python scripts/_reorder_flags.py
python scripts/_reorder_flags.py --check   # list the files it would change, write nothing
```

Run this first whenever flags are added, removed, or reordered.
It never changes what a call does: every value of a flag is kept (`-dbms PostgreSQL PgDuckDB`), a repeated flag
(`--set`) is kept every time with its own comment, a flag missing from the table stays right after the flag it
followed, and a one-line call or a call without mode (`bexhoma experiment <yaml>`) is left as it is
(`tests/test_script_sync_tools.py`).
All scripts follow the table since 2026-11-23, so `--check` lists only files with new or moved flags.

### `_sync_docs.py`

Propagates the canonical `bexhoma` commands from `test-docs-*.sh` into the matching bash blocks inside `docs/*.md`.
Only the command lines are written to docs; the heading comment block from the `.sh` file is omitted.

```
python scripts/_sync_docs.py
```

### `_sync_ps.py`

Regenerates the `bexhoma` command blocks in `test-docs-*.ps1` from the corresponding `.sh` commands, converting bash syntax to PowerShell syntax (backtick continuation, inline `<# … #>` comments, double-quoting of comma-separated values).
Descriptions are taken from the `.sh` header comment block.

```
python scripts/_sync_ps.py
python scripts/_sync_ps.py --check   # list the files it would change, write nothing
```

A call is compared as subcommand, positional arguments, flags with all their values in order, and mode,
so `-dbms A B`, a repeated `--set`, `load`/`start` and a one-line `bexhoma experiment <yaml>` call are carried over
unchanged (`tests/test_script_sync_tools.py`).

### `_sync_cases_sh.py`

`test-docs-cases` is the exception to the rule: its PowerShell file is the canonical source.
This script regenerates `test-docs-cases.sh` from `test-docs-cases.ps1`, converting PS syntax back to bash and translating `Write-Host`, `Write-ExperimentResult $LASTEXITCODE`, `Write-ExperimentTotal`, `Start-Sleep`, and `Invoke-CleanLogs` calls to their bash equivalents.

```
python scripts/_sync_cases_sh.py
```

---

## Typical workflow after changing a test command

1. Edit the `.sh` file (or `.ps1` for the cases script).
2. `python scripts/_reorder_flags.py` — enforce canonical flag order.
3. `python scripts/_sync_ps.py` — mirror changes to `.ps1` files.
4. `python scripts/_sync_docs.py` — mirror changes to `docs/` examples.
5. Run the relevant `test-docs-*.sh` script to produce fresh logs.
6. `python scripts/replace-docs.py` — embed the new summary output in docs.
7. `python scripts/compare-commands.py` — verify no drift remains.
