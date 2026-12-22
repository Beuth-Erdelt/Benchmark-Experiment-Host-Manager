# Plan: summary and export of results

Status: **E1–E5 done** (2026-12-08). Tracked in #1041.
Related: #1015 step 3 (`SummaryReporter` of `ExperimentBase`; this plan is that step for the summary),
#976 (open formats for the result folder), [plan-publish-bundle](plan-publish-bundle.md) (redacted
export for publication), [plan-quality-audit](plan-quality-audit.md) section 3, step 14.

## Goal

The summary of an experiment can produce:

| Output | Result folder | Today |
|---|---|---|
| a) summary text on stdout | complete | default |
| b) Markdown report for agents (`report/index.md` + detail files) | cleaned | `-rp` |
| c) RO-Crate metadata file (`ro-crate-metadata.json`) | cleaned | new |

a) is always produced: it is the run log, and `logs_tests/*_summary.md` and `demo-runs.py` depend on it.
b) and c) are optional, alone or together.

## Today

Everything happens in the template method `Benchmark.show_summary()` (`bexhoma/benchmarks/base.py`),
which does four things at once:

1. **Content:** the hooks of the benchmark build `Section` trees (`_show_loading_sections`,
   `_build_benchmarking_section`, `_show_extra_sections`, `_build_key_metrics_section`).
2. **Text:** `render_stdout(document)`. The header (`ExperimentBase.show_summary_header()`), the
   monitoring part (`show_summary_monitoring()`) and the application metrics are printed directly and are
   not `Section`s. That is why `report_writer.py` builds monitoring a second time
   (`_build_monitoring_sections`).
3. **Tests:** `evaluator.record_tests()`, `record_results_complete_test()`, the benchmarker pod checks
   and the reset test. They decide the exit code.
4. **`if write_report:`** cleans the folder (`transform_monitoring_results()` per component,
   `cleanup_connection_subfolders()`) and calls `write_markdown_report()`.

A third format in this structure would be another `if` branch with its own data gathering.

There are two paths for experiments with several benchmarks:
- `MixedExperiment.show_summary()` calls `Benchmark.show_summary()` once per benchmark, with
  `write_report` each time;
- `DbmsBenchmarkerExperiment.show_summary()` calls only the primary benchmark, which adds the others via
  `show_summary_section()`.

## Design

Three independent things, not one class per output:

- **Content** depends on the benchmark (what TPC-H or YCSB shows). It stays in the hooks, unchanged.
- **Format** depends on the output (text, Markdown, RO-Crate). It goes into exporters. If an exporter
  replaced the hooks, every benchmark would need its own version for every format.
- **Cleaning** the result folder is a step of its own, and it can't be undone. Tests run before it (see
  the comment at `report_writer.py:1172`); the report and the crate run after it, because they list only
  the files that remain.

The sequence is: build, test, clean, export.

```python
# bexhoma/export/summary.py
@dataclass
class Summary:                      # built once, read by every exporter
    header: list[Section]           # Sections instead of direct prints
    document: list[Section]         # workflow, loading, benchmarking, extra (hooks unchanged)
    monitoring: list[Section]       # built once; report_writer stops building it again
    application_metrics: list[Section]
    key_metrics: Section | None
    explain: Section | None
    tests: list[tuple]
    context: dict                   # df_connections, connections_sorted, extra_context

class Exporter(ABC):
    name: ClassVar[str]
    needs_clean_folder: ClassVar[bool] = False
    @abstractmethod
    def export(self, summary: Summary, result_dir: Path) -> None: ...

class TextExporter(Exporter):      name = "text"                                  # always
class ReportExporter(Exporter):    name = "report";  needs_clean_folder = True    # today's -rp
class RoCrateExporter(Exporter):   name = "rocrate"; needs_clean_folder = True    # new

def summarize(experiment, exporters: list[Exporter]) -> None:
    summary = build_summary(experiment)        # benchmark hooks, unchanged
    record_tests(experiment, summary)          # before anything is deleted
    TextExporter().export(summary, ...)
    if any(e.needs_clean_folder for e in exporters):
        clean_result_folder(experiment)        # once, also with report + rocrate
    for exporter in exporters:
        exporter.export(summary, result_dir)
    experiment._print_test_summary()
```

Package `bexhoma/export/`:
- `summary.py`: `Summary`, `build_summary()`, `summarize()`;
- `text.py`: `TextExporter` (today's `render_stdout` and the direct prints);
- `report.py`: `ReportExporter` (today's `report_writer.py`, moved);
- `rocrate.py`: `RoCrateExporter`;
- `cleanup.py`: `clean_result_folder()`.

No benchmark or DBMS names in the package; the layering tests cover it.

The summary runs once per experiment, not once per benchmark. Secondary benchmarks contribute their
sections to the one `Summary` (as `show_summary_section()` does today), so both multi-benchmark paths
become one.

CLI: `-ex/--export report,rocrate` in the run parser and in `bexhoma summary`. `-rp` is dropped or kept as
a short form of `-ex report` (v0.x allows dropping it).

## RO-Crate

`ro-crate-metadata.json` (JSON-LD) in the root of the cleaned result folder, following the Process Run
Crate profile (a run of software with inputs and outputs):
- root `Dataset`: experiment code, a description built from the workload, licence;
- one `File` per remaining file: `encodingFormat`, `contentSize`, `sha256`;
- one `CreateAction` for the run:
  - `instrument`: Bexhoma and DBMS-Benchmarker as `SoftwareApplication`, with the versions of the run
    (`bexhoma_version` in the report, DBMS-Benchmarker's version per connection in `protocol.json`);
  - `object`: the experiment configuration (`experiment.yml`, `connections.config`);
  - `result`: the files;
  - `startTime`, `endTime`; `actionStatus` from the test outcome;
- with `-ex report,rocrate`, `report/index.md` is part of the crate.

Limits:
- The pickles of DBMS-Benchmarker are not an open format; the crate names them as Python pickles. #976
  makes c) better.
- The crate describes the local result folder. It is **not** ready for publication: it still contains
  namespace, node names, IPs and possibly internal DBMS. Redaction and the refusal of internal DBMS stay
  in the publication bundle, which writes a crate of the cleaned copy with `rocrate.py` (decision D4,
  `bexhoma publish`, #1131). The crate of the folder therefore names no open licence.

## Steps

| Step | What | Note |
|---|---|---|
| E1 | Header, monitoring and application metrics become `Section`s; `report_writer.py` uses the same monitoring sections instead of building its own. stdout byte-identical | refactoring; check against the `logs_tests/*_summary.md` files and a golden test of the stdout |
| E2 | `Summary` and `build_summary()`; tests recorded from the `Summary`; one summary per experiment for both multi-benchmark paths | refactoring; the tests and the exit code stay the same |
| E3 | `Exporter`, `TextExporter`, `ReportExporter` (move of `report_writer.py`), `clean_result_folder()`, `summarize()`; `-ex`; `-rp` per D5 | report byte-identical for the same run |
| E4a | The result folder records the call of the run (`bexhoma-call.json`, `experiments/call.py`); `bexhoma summary` restores `-m`/`-mc`/`-ma` from it; `bexhoma run -e <code>` runs the experiment again from it (`scripts/rerun.py`) | done; tested offline (unit tests, `bexhoma summary` on copies of local folders), not yet in a cluster run |
| E4 | `RoCrateExporter`, with `bexhoma-call.json` as the input of the run | done: RO-Crate 1.1 + Process Run Crate 0.5, CC BY 4.0 (since #1131 only in the crate of `bexhoma publish`; the folder's crate says internal use), container images of the manifests as `containerImage`; `tests/test_rocrate.py` (files and hashes; ro-crate-py and roc-validator in CI, required checks pass); `agent`/`author`/`publisher` (recommended) left out, the folder names no person or organisation |
| E5 | Docs: `docs/AgentReport.md`, a section about `-ex` and the crate; `docs/FAIR4RS.md` (I1, R1) | done; the result contract does not describe the crate: agents are not meant to read it yet |

E1 and E2 are #1015 step 3 for the summary; do them as part of it, not twice. E4 can come before #976,
which changes only the formats of the files the crate lists.

Verification: unit tests with the fake objects of the report tests; summaries of existing result folders
(`bexhoma summary`) without a cluster run.

## Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Clean in place (as now) or into a separate export folder? In place, the complete folder is gone, so a) can't be rebuilt after b) or c) | in place, as `-rp` does |
| D2 | Plain RO-Crate or Process Run Crate profile? | Process Run Crate |
| D3 | JSON by hand or `ro-crate-py` as a dependency? | by hand; `ro-crate-py` and the RO-Crate validator only in a test |
| D4 | Should the publication bundle use RO-Crate instead of `MANIFEST.yml`? | decided 2026-12-22 (#1131, PR #1132): yes. `bexhoma publish` writes `ro-crate-metadata.json` of the cleaned copy (`build_crate(..., published=True)`: CC BY 4.0, no status of the run) next to `PUBLISHING.md`, and does not copy a crate of the folder. The crate of `-ex rocrate` stays as an internal description (checksums for an archive) and names no open licence (`#internal-use`) |
| D5 | Drop `-rp` or keep it as a short form of `-ex report`? | keep as short form; it is used in 19 docs pages, `scripts/result_baseline.py` and `scripts/test-reference-experiments.sh` |
