# Evaluator for DBMSBenchmarker experiments

The image is based on [DBMSBenchmarker](https://github.com/Beuth-Erdelt/DBMS-Benchmarker).

This folder contains the Dockerfile template for an evaluator that serves the
DBMSBenchmarker results dashboard and a Jupyter Notebook server for post-experiment
analysis.

## Directory layout

```
images/evaluator_dbmsbenchmarker/
├── Dockerfile_template    — image template; {version} replaced by create_Dockerfiles.py
├── create_Dockerfiles.py  — stages the build context, generates the versioned Dockerfile and builds it
├── notebooks/             — staged, git-ignored: the collector notebooks of notebooks/ in the repository
├── wheels/                — staged, git-ignored: a bexhoma wheel of the working tree
└── README.md              — this file
```

`Dockerfile_template` is the canonical source. Do not edit generated `Dockerfile` files
directly. It contains the placeholder `{version}` which `create_Dockerfiles.py` replaces
with the target DBMSBenchmarker Git tag (e.g. `v0.19.1`). The placeholder appears in the
pip install step and the `git clone` step. DBMSBenchmarker is installed with its extra
`dashboard` (Dash and Plotly), which it needs for the dashboard since 0.19.0.

## Services

* **Dashboard** — DBMSBenchmarker result dashboard at port `8050` (reads from `/results`).
* **Jupyter Notebook** — interactive evaluation environment at port `8888`; password: `admin`.

### Execution flow

The image runs a single command at startup:

```
python ./dashboard.py -r /results --host 0.0.0.0
```

This starts the DBMSBenchmarker dashboard server on port `8050`, reading all experiment
results from the `/results` volume mount. `--host 0.0.0.0` makes it reachable from outside
the container; since DBMSBenchmarker 0.19.0 it listens on 127.0.0.1 otherwise. The Jupyter Notebook server must be started
separately (e.g. via `docker exec` or a sidecar pod command).

## Environment variables

This image has no configurable runtime environment variables. The result folder is
hard-coded to `/results`; mount the experiment results volume at that path.

## Notebooks

The image ships the collector notebooks of the repository (`notebooks/Collector-*.ipynb`
and `notebookutils.py`), into `/usr/src/app/DBMS-Benchmarker/notebooks/`, the folder the
Jupyter container of the dashboard opens. They use the collectors and evaluators of
Bexhoma, which is installed in the image, and read `/results` when it exists.
`create_Dockerfiles.py` stages them into `./notebooks/` before every build, and builds a
wheel of the working tree into `./wheels/` (`pip wheel --no-deps`); the build context is
this folder, which holds neither. So the notebooks and the code in the image belong to
the version built. DBMS-Benchmarker's own `Evaluation-Demo.ipynb` is at the root of the
cloned repository.

## Build stage

The build stage (`python:3.12.8`) installs DBMSBenchmarker with the extras `dashboard` and
`notebooks` (matplotlib, for the plots in the notebooks) and Jupyter into the venv
`/opt/venv` and clones the repository once to `/usr/src/app/DBMS-Benchmarker/`, the
`WORKDIR` where `dashboard.py` runs and where bexhoma runs `merge.py`,
`metrics.evaluation.py` and `benchmark.py read`. It removes pip, wheel and the test
suites of pandas, numpy, matplotlib and pyarrow from the venv; setuptools stays,
`jupyter_contrib_core` imports `pkg_resources`. The final stage (`python:3.12.8-slim`)
copies both and adds `git` and `curl` (bexhoma queries Prometheus from the dashboard
container). There is no Java runtime: the evaluator reads result folders and never opens
a JDBC connection, and JPype imports without a JVM. Bexhoma is installed into the same
venv from the staged wheel, after DBMSBenchmarker, so its requirement on
`dbmsbenchmarker` is met by the version given.

## Key design decisions

| Decision | Reason |
|---|---|
| Base image `python:3.12.8(-slim)` instead of `3.14.2` | `python:3.14.2` is incompatible with Flask: `pkgutil` has no `get_loader` attribute |
| Python virtualenv at `/opt/venv`, built in a build stage | Isolates the DBMSBenchmarker + Jupyter environment from the system Python; compilers and headers of the full Python image stay out of the final image |
| Notebooks copied at build time | They do not require a runtime volume mount |
| Notebooks and Bexhoma staged from the working tree | One set of notebooks (`notebooks/`) for local use and the image; no git tag of the Bexhoma version needs to exist when `scripts/build.sh` builds the image |

## Style conventions

- **Dockerfile_template**: section headers for every operation; `{version}` placeholder
  clearly commented; base-image choice explained inline.
- **This README**: describes the services, port numbers, and any non-obvious structural
  decisions (build stage, virtualenv, base image constraint).

See [DBMSBenchmarker docs](https://github.com/Beuth-Erdelt/DBMS-Benchmarker) for
details on the dashboard and notebook API.
