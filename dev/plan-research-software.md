# Plan: research software (FAIR4RS, citability, release gate)

Status: **done, except step 18 (deferred).** Planned 2026-11-12, consolidated 2026-11-18, written down here 2026-11-25.
DBMS-Benchmarker is complete (v0.16.0, Zenodo 10.5281/zenodo.24354090). Bexhoma: steps 1, 3-17, 19 done (released
in v0.12.0 and v0.12.1); Zenodo since v0.14.3 (2026-12-24, concept DOI 10.5281/zenodo.25602222). All issues of
milestone "Research software: Zenodo and FAIR4RS" (label `research-software`) are closed: #972 (2a), #973 (2),
#974 (20), #975 (R3 Python versions, done in #999), #976 (I1 result formats, done in #1081). **18** stays deferred: everything touching the contract is
for later. The self-assessment with its open points is [docs/FAIR4RS.md](../docs/FAIR4RS.md).

Goal: the "Research software" section of the DFG proposal is true for Bexhoma and DBMS-Benchmarker: CI and
coverage, Zenodo DOIs, CITATION.cff, a release gate, contract, validator and result format released separately,
third-party licences documented, written authorship rules.

## Decisions (user)

- Licence: AGPL-3.0 for both tools, including the validator. The specifications (contract schemas, result
  format, their docs, the handbook except quotations) are CC BY 4.0, so other tools can adopt them. Consent of
  contributor Leonhard Liu obtained 2026-11-21; he is co-author of the handbook and a contributor of Bexhoma.
- Release gate, two levels. Performance numbers vary strongly: reported, never a gate.
  - Every PR and release: unit tests and the collector validations on the zipped results in `tests/validations/`
    (no exceptions, non-empty DataFrames, important columns present).
  - Minor releases (x.y.0) only: the reference set (about 10 runs, `scripts/test-reference-experiments.sh`) is
    rerun on the cluster, every log `passed` and recorded with that version. Patch releases skip it.
- No value-level comparison of evaluation output as a gate: the output changes often and on purpose, an
  unplanned change cannot be told apart. How to detect unplanned value changes stays open; the proposal does
  not promise it.
- No Zenodo archive of raw results for the gate. Publishing results is optional and follows
  [docs/Publishing-Results.md](../docs/Publishing-Results.md) (systems whose licence forbids it get the
  specification only).
- No CHANGELOG: plain GitHub generated release notes. A PR that changes numbers (units, aggregation, formulas,
  rounding, timers, renamed metrics) names the metrics in its description.
- Versioning: minor = what an experiment executes changes (contracts, result format, collectors, images);
  patch = everything else, including evaluation bug fixes (docs/CONTRIBUTING.md).
- Models: the software accepts every model and records its provenance; the project itself uses open-weight
  models only (a sentence in the proposal, not a check in the code).

## Steps

| # | Step | State |
|---|---|---|
| 1 | `CITATION.cff` (ORCID, preferred citation TPCTC 2021) | done |
| 2 | Zenodo: `.zenodo.json`, GitHub integration, concept DOI badge in README | done (#973): v0.14.3 archived, DOI in the repository (#1136) |
| 2a | `.gitattributes`: `export-ignore` for `dev/` and `TPCTC23/` (release zip 182 MB -> 25 MB; `notebooks/`, images/ and logs_tests/ stay; `notebooks/` was left out until #1080 had checked the collector notebooks); Zenodo's zip of v0.14.3 honours it | done (#972) |
| 2b | `dev/validations/` -> `tests/validations/` (before 2a, else the archive loses the test inputs) | done |
| 3 | `codemeta.json`, SPDX `AGPL-3.0-or-later` and docs URL in `pyproject.toml` | done |
| 4 | release notes instead of a CHANGELOG (decision above) | done |
| 5 | versioning policy | done |
| 6 | protect `master` (PR + green tests), PR template, CODEOWNERS | done |
| 7 | CONTRIBUTING, AUTHORS, authorship and rights policy | done |
| 8 | `THIRD_PARTY.md`; images carry `/licenses/` and the TPC EULA legend; SQL Server tools installed at start, not redistributed | done |
| 9 | coverage in CI with a floor (`fail_under` in `pyproject.toml`) | done |
| 10 | DBMS-Benchmarker test suite and workflow | done |
| 11 | FAIR4RS self-assessment, [docs/FAIR4RS.md](../docs/FAIR4RS.md) | done |
| 12 | reference set of about 10 runs (publishable DBMS only) | done |
| 13 | collector validations as pytest in CI, from `tests/validations/` (TPC-DS, SSB, hardware added in #900) | done |
| 14 | publish workflow depends on the tests | done |
| 15 | release gate job: tag equals `v<__version__>`; for x.y.0 `demo-runs.py --release-gate` | done |
| 16 | release checklist in docs | done |
| 17 | performance table of the reference set for release notes (`demo-runs.py --performance-table`), no thresholds | done |
| 18 | contract specifications, validator, result format as separately versioned packages with their own DOIs | **deferred** |
| 19 | model provenance in trajectories, reports and `agent_summary.yml` | done |
| 20 | experiment specifications in a Zenodo community; rules in Publishing-Results.md | done (#974): https://zenodo.org/communities/bexhoma |

## Open

### Zenodo (2, 2a, 20): done 2026-12-24

First archived release: v0.14.3, https://zenodo.org/records/25602223, with all four licences; its zip has the files
of the tag without `dev/` and `TPCTC23/`. `ZENODO_CONCEPT_RECID` is 25602222, so the licence workflow starts with
every published release. The community accepts results too, but only together with a specification (user,
2026-12-24). The notes below stay as background.

Done last, by the user's choice. Order: 2a first (it shrinks every later archive), then `.zenodo.json`
(creators, contributors, licence, keywords; DBMS-Benchmarker's file is the template), the GitHub integration,
the first archived release, the DOI badge, then the DOI in `CITATION.cff` and `codemeta.json`. Closes FAIR4RS
F1, F1.2, F3 and A2. Step 20: a Zenodo community for experiment specifications, after the first DOI.

**Licences (checked 2026-12-02 in the source of zenodo/zenodo-rdm).** Bexhoma has three licences: AGPL-3.0-or-later
(code), CC-BY-4.0 (contracts, handbook, logo) and CC-BY-NC-SA-4.0 (ClickBench SQL in `experiments/clickbench/`).
`codemeta.json` lists all three; the README's licence section and `THIRD_PARTY.md` describe them. The GitHub
integration takes only one licence:
- It reads `.zenodo.json` if it exists, else `CITATION.cff`, never both: with a `.zenodo.json`, everything
  `CITATION.cff` gives (authors, title, abstract) must be in `.zenodo.json` too.
- `license` in `.zenodo.json` must be a string or one object with `id`
  (`legacy/deserializers/metadata.py`, `load_rights`); there is no key for more licences.
- `license` in `CITATION.cff` is read as a single string (`vcs/schemas.py`, `CitationMetadataSchema`).
- A list in either file fails the metadata load ("Extra metadata load failed." / "Citation metadata load
  failed."), and the release is not archived. So both files keep `AGPL-3.0-or-later` only.

After each archived release, add the other licences to the record (metadata can be edited any time
without a new version; a record holds several licences). **Decided 2026-12-21:** every release is archived (version
DOIs for patch releases too), and the licences are added through the REST API: workflow `zenodo-licences.yml`
runs `scripts/zenodo-licences.py` on `release: published`. It waits until the latest version of the concept
record is the tag (`GET /api/records/{concept}/versions/latest`, checked on DBMS-Benchmarker's record), opens an
edit draft (`POST /api/records/{id}/draft`), extends `metadata.rights` (ids `agpl-3.0-or-later`, `cc-by-4.0`,
`cc-by-nc-sa-4.0`, `apache-2.0` from zenodo-rdm's `licenses.csv`; Apache-2.0 for the YCSB workloads and the
Benchbase config templates in `images/`, added after the archive review of 2026-12-22), `PUT`s it and publishes it; on failure it discards the draft.
Needs the secret `ZENODO_TOKEN` (deposit:write, deposit:actions) and the variable `ZENODO_CONCEPT_RECID`; without
the variable the job is skipped, so for the first archived release it is run by hand with the record id.
Published records cannot be deleted by the owner, only their metadata edited; the files of the archive are correct either way (`LICENSE`, `LICENSES/`, SPDX headers).

### Step 18: separate specifications (deferred)

Recommended earlier, not decided: **option B**, a Zenodo upload per contract version from the release
workflow, plus JSON Schemas for `experiment.yaml` and the result folder (closes FAIR4RS I1 on the Bexhoma side)
and one `bexhoma validate` command.

There are three validators today:
1. `validate_experiment.py` (root): thin CLI over `bexhoma/spec.py`, contract level.
2. `agent/harness/validation.py`: a superset that adds handbook principles and a JSON verdict, already
   `bexhoma validate`.
3. `bexhoma/benchmarks/tpch/loader.validate_experiment_yaml`: an older partial check, not catalog-based.

Proposal: `bexhoma validate --contract-only` and full; fold (3) into the contract level; the method level
belongs with the handbook.

Decisions needed:
- option A, B or C;
- split the generic specification (concepts, experiment schema, result structure and validity) from Bexhoma's
  catalog instance (workloads, systems), or not;
- one DOI or two;
- how the proposal describes the validator.

### FAIR4RS points without a step

None left: R3 (CI on Python 3.10 to 3.14, #999) and I1 (no pickle in the result folder, #1081) are done.
