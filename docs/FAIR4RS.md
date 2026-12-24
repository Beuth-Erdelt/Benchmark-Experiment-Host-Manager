# FAIR4RS Self-Assessment

This page assesses Bexhoma against the [FAIR Principles for Research Software (FAIR4RS)](https://doi.org/10.15497/RDA00068) (Barker et al., *Scientific Data* 9, 622, 2022, [doi:10.1038/s41597-022-01710-x](https://doi.org/10.1038/s41597-022-01710-x)).

Assessed on 2026-11-19 for version 0.11.18; F1, F1.2, F2, F3, F4, A1, A2 and R1.1 updated on 2026-12-24 for version 0.14.3, the first release archived on Zenodo.
Each principle is rated **met**, **partly met** or **not met**, with the evidence in the repository or in public services.
Open points are listed at the end.

## Findable

| Principle | Status | Evidence |
|---|---|---|
| F1. Software is assigned a globally unique and persistent identifier. | met | Concept DOI [10.5281/zenodo.25602222](https://doi.org/10.5281/zenodo.25602222), which always resolves to the latest release. |
| F1.1. Components of the software representing levels of granularity are assigned distinct identifiers. | partly met | The catalog contract and the result contract (`contracts/`) carry version numbers of their own (`catalog_contract_version`, `result_contract_version`), independent of the Bexhoma version, and a licence of their own (CC BY 4.0). Neither they nor other components (images, collectors, evaluators) have identifiers of their own. |
| F1.2. Different versions of the software are assigned distinct identifiers. | met | From v0.14.3 on, every [GitHub release](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/releases) (tag `vX.Y.Z`) is archived by Zenodo with its own version DOI, listed under the concept DOI. Versions on [PyPI](https://pypi.org/project/bexhoma/) carry the same version number. Earlier releases have no DOI. |
| F2. Software is described with rich metadata. | met | [`CITATION.cff`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/CITATION.cff), [`codemeta.json`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/codemeta.json), [`.zenodo.json`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/.zenodo.json) and `pyproject.toml`: description, author with ORCID and affiliation, contributor, licence, keywords, related publications, repository, documentation, issue tracker, runtime requirements. |
| F3. Metadata clearly and explicitly include the identifier of the software they describe. | met | The concept DOI is in `CITATION.cff`, `codemeta.json` and the README badge; each Zenodo record states its version DOI. |
| F4. Metadata are FAIR, searchable and indexable. | met | Zenodo registers the metadata with DataCite; PyPI and GitHub index the package and the repository. |

## Accessible

| Principle | Status | Evidence |
|---|---|---|
| A1. Software is retrievable by its identifier using a standardised communications protocol. | met | DOIs resolve over HTTPS to Zenodo, which offers the source archive of each archived release. The package installs with `pip install bexhoma`. |
| A1.1. The protocol is open, free, and universally implementable. | met | HTTPS. |
| A1.2. The protocol allows for an authentication and authorization procedure, where necessary. | met | Not necessary: software and metadata are public without authentication. |
| A2. Metadata are accessible, even when the software is no longer available. | met | Zenodo keeps the metadata and the archived source of each archived version independently of GitHub and PyPI. |

## Interoperable

| Principle | Status | Evidence |
|---|---|---|
| I1. Software reads, writes and exchanges data in a way that meets domain-relevant community standards. | met | Experiments run on Kubernetes and are described by Kubernetes manifests (`k8s/`); hardware metrics are collected with Prometheus and cAdvisor; DBMS are reached through JDBC and SQL or the drivers of the benchmark tools (HammerDB, Benchbase, YCSB). The catalog contract and the result contract (`contracts/`) are published, versioned YAML specifications ([catalog contract](AgentCatalogContract.md), [result contract](AgentResultContract.md)); reports carry their contract version. A result folder can be described as an [RO-Crate](https://www.researchobject.org/ro-crate/) following the Process Run Crate profile (`-ex rocrate`): every file with format, size and SHA-256, and the run with its software, inputs, results and container images. The result folder holds open formats only: logs and reports as text, metrics as CSV, the configuration files (`connections.config`, `queries.config`) and `protocol.json` as JSON, result sets of DBMS-Benchmarker and the DataFrames parsed from the logs as Apache Parquet. |
| I2. Software includes qualified references to other objects. | met | `CITATION.cff` names the article to cite and the other describing publications by DOI, `codemeta.json` lists them as reference publications; both refer to DBMS-Benchmarker, which Bexhoma requires. |

## Reusable

| Principle | Status | Evidence |
|---|---|---|
| R1. Software is described with a plurality of accurate and relevant attributes. | met | README, [documentation](https://bexhoma.readthedocs.io) of concepts, configuration, monitoring, evaluators and collectors; an example page per benchmark and per DBMS; logs of the documented example runs in `logs_tests/`. Results are described by an agent report and an RO-Crate of the result folder (`-ex report,rocrate`, [Agent Report](AgentReport.md#exports-and-the-cleaned-folder)); a copy cleaned for publication carries its own RO-Crate (`bexhoma publish`, [Tool](Tool.md#publish)). |
| R1.1. Software is given a clear and accessible license. | met | AGPL-3.0-or-later in `LICENSE`, stated as SPDX identifier in `pyproject.toml`, `CITATION.cff` and `codemeta.json`; the logo under CC BY 4.0 (`docs/logo/`). The contract specifications (`contracts/` and their documentation) and the experiment design handbook (`agent/handbook/`, quotations excepted) are under CC BY 4.0 (`LICENSES/CC-BY-4.0.txt`), marked by SPDX headers, so that other tools can adopt them. The ClickBench queries and table definitions (`experiments/clickbench/`) are under CC BY-NC-SA 4.0 as upstream (`LICENSES/CC-BY-NC-SA-4.0.txt`), marked by SPDX headers and not part of the PyPI package. The YCSB workload files and the Benchbase config templates (`images/`) are under Apache-2.0 as upstream, with the licence text next to them. `codemeta.json` and the Zenodo record list all four licences, `CITATION.cff` and `.zenodo.json` only AGPL-3.0-or-later, as Zenodo reads a single licence from them; a workflow adds the others to the record of each release. Material from others and its licences are listed in [`THIRD_PARTY.md`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/THIRD_PARTY.md); the Docker images carry the licence texts of their components in `/licenses/`. The RO-Crate of a copy cleaned for publication (`bexhoma publish`, [Tool](Tool.md#publish)) states CC BY 4.0 for the result data; the crate of a result folder itself (`-ex rocrate`) is for internal use and names no open licence. |
| R1.2. Software is associated with detailed provenance. | met | Software: git history, release notes per [release](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/releases), authors and contributors in [`AUTHORS.md`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/AUTHORS.md) with a written authorship rule in [CONTRIBUTING](CONTRIBUTING.md#authorship). Results: the workload description records the Bexhoma version, agent reports record it with the contract versions, the result folder records the configuration and the versions of DBMS and JDBC driver, and from DBMS-Benchmarker 0.16.0 on also its version per connection. The result folder records the call of every entry script that ran into it (`bexhoma-call.json`: arguments as given, parsed options, Bexhoma version, start time), from which `bexhoma run -e <code>` runs the experiment again ([Tool](Tool.md#run)); the RO-Crate names it as the input of the run. |
| R2. Software includes qualified references to other software. | met | Dependencies with version constraints in `requirements.txt`; the tools, drivers and generators built into the images with their sources and licences in `THIRD_PARTY.md`; the DBMS images in the manifests in `k8s/`. |
| R3. Software meets domain-relevant community standards. | met | Packaged with `pyproject.toml` and published on PyPI; a written code style (PEP 8, PEP 257), pull request workflow, versioning policy and release checklist in [CONTRIBUTING](CONTRIBUTING.md); unit tests in CI on every pull request, together with the collector validations on archived results (`tests/validations/`), with the test coverage measured (about 70 %) and a minimum enforced; documented test cases run on a Kubernetes cluster ([TestCases](TestCases.md)), and a core set of ten reference experiments must pass on a cluster before every minor release, which the publish workflow checks before it uploads to PyPI; results derived from TPC workloads are marked as not comparable with official TPC results. CI runs the unit tests on every supported Python version, 3.10 (the oldest that `requires-python` allows) to 3.14, listed as classifiers in `pyproject.toml`. |

## Open points

* **F1.1:** release the contract specifications and the validator separately, with identifiers of their own.
