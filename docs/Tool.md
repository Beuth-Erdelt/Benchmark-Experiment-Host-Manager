# Bexhoma Tool

`bexhoma` is the CLI for managing running experiments in a Kubernetes cluster: stopping
components, checking status, inspecting results, and connecting to dashboards or a
running DBMS.
It also dispatches to root-level benchmark scripts, e.g. `bexhoma tpch run`.

```
usage: bexhoma [-h] [-db] [-fe] [-e EXPERIMENT] [-c CONNECTION] [-v] [-cx CONTEXT]
               {stop,status,dashboard,messagequeue,localdashboard,localresults,jupyter,master,data,summary,run}
               [{start,shutdown}]

options:
  -h, --help            show this help message and exit
  -db, --debug          dump debug information
  -fe, --force-evaluate force a re-evaluation of the results (used with summary)
  -e, --experiment      code of experiment
  -c, --connection      name of DBMS
  -v, --verbose         show more details about Kubernetes objects (used with status)
  -cx, --context        Kubernetes context to use (default: current context)
```

| Command | Purpose |
|---|---|
| `stop [-e CODE]` | Remove an experiment's components (SUT, loader, monitoring, ...) from the cluster. Without `-e`, stops everything. Does not touch persistent storage. |
| `status [-v]` | Show cluster health and per-experiment/per-component status. `-v` adds full Kubernetes object detail. |
| `dashboard` | Port-forward the in-cluster dashboard and Jupyter notebook for inspecting results stored in the cluster. |
| `dashboard start` | Start the dashboard component if it isn't already running. |
| `dashboard shutdown` | Stop the dashboard component. |
| `messagequeue` / `messagequeue start` | Start the message-queue component if it isn't already running. |
| `messagequeue shutdown` | Stop the message-queue component. |
| `localdashboard` | Same dashboard UI, backed by results on the orchestrator's local disk. |
| `jupyter` | Start a local Jupyter notebook over local-disk results. |
| `localresults` | Print a preview table of local results. |
| `data` | Print disk usage of the cluster's data directory. |
| `master -e CODE -c DBMS` | Port-forward a running SUT so it's reachable locally. |
| `summary -e CODE [-fe]` | Print an experiment's results summary; `-fe` forces re-evaluation first. |
| `run -e CODE [-cx CONTEXT]` | Run an experiment again, as a new experiment, from the call recorded in its result folder. |

## stop

`bexhoma stop -e 12345678` removes all components of experiment `12345678`. If a driving
Python script for that experiment is still running, stop it too — otherwise it keeps
creating new components after they've been removed.

## status

`bexhoma status` reports cluster-level health, then a table of storage volumes, then one
table per running experiment showing each component's state:

```
Dashboard: Running
Message Queue: Running
Data directory: Running
Result directory: Running
Cluster Prometheus: Running
+---------------------------------------+---------------+------------+------------+----------+--------+
| Volumes                               | configuration | experiment | dbms       | status   | used   |
+========================================+===============+============+============+==========+========+
| bexhoma-storage-postgresql-tpch-10     | postgresql    | tpch-10    | PostgreSQL | Bound    | 17G    |
+---------------------------------------+---------------+------------+------------+----------+--------+
| bexhoma-storage-monetdb-tpch-100       | monetdb       | tpch-100   | MonetDB    | Bound    | 210G   |
+---------------------------------------+---------------+------------+------------+----------+--------+
```

The real table also includes `loaded`, `timeLoading`, `storage_class_name`, `storage` and
`size` per volume; `-v` additionally lists Deployments, StatefulSets, Services and Jobs.

## dashboard / localdashboard / jupyter

`bexhoma dashboard` forwards the in-cluster dashboard to `http://localhost:8050` and a
Jupyter notebook to `http://localhost:8888` (password `admin`) — use it to inspect
results stored in the cluster.

`bexhoma dashboard start` deploys the dashboard component if it isn't already running,
without forwarding any ports. `bexhoma dashboard shutdown` removes it.

`bexhoma localdashboard` opens the same dashboard at `http://localhost:8050`, but reading
results from the orchestrator's local disk instead.

`bexhoma jupyter` starts a local Jupyter notebook (`http://localhost:8888`, password
`admin`) over the same local-disk results.

## messagequeue

`bexhoma messagequeue` (equivalently `bexhoma messagequeue start`) deploys the message
queue used to coordinate loader/benchmarker pods, if it isn't already running.
`bexhoma messagequeue shutdown` removes it.

## localresults

`bexhoma localresults` prints a preview table of local results (name, description, query
count, connection count, timestamp):

```
+------------+----------------------+-------------------------------------------------+---------+-------------+---------------------+
|   index    |         name         |                       info                       | queries | connections |         time        |
+------------+----------------------+-------------------------------------------------+---------+-------------+---------------------+
| 1708411664 | TPC-H Queries SF=100 | Compares run time and resource use across DBMS.  |    22   |      28     | 2024-02-20 11:37:30 |
+------------+----------------------+-------------------------------------------------+---------+-------------+---------------------+
```

## data

`bexhoma data` prints `du -h` of the cluster's data directory, e.g. a TPC-H SF=100 data
set generated by 8 parallel generators, split into 8 parts of ~14G each:

```bash
14G     /bexhoma-data/tpch/SF100/8/1
...
106G    /bexhoma-data/tpch/SF100/8
106G    /bexhoma-data/tpch/SF100
```

## master

`bexhoma master -e 12345678 -c PostgreSQL` port-forwards the named SUT of an experiment
so it's reachable at `localhost:9091`.

`-e` and `-c` are optional filters, not required selectors: omitting either widens the
Kubernetes label selector, and the first matching SUT Service found is the one forwarded.
If exactly one SUT is running cluster-wide, leaving both out "just works" — but if several
are running, you get whichever one the Kubernetes API happens to return first, with no
warning about the ambiguity. Pass `-e`/`-c` explicitly whenever more than one SUT may be
running.

## summary

`bexhoma summary -e 12345678` prints the results summary of an experiment. Add `-fe` to
force re-evaluation of stored results before printing.

Options that the result folder records only in the call of the run (`bexhoma-call.json`,
see [run](#run)) are taken from there: a run without `-m` or `-mc` shows no monitoring in
`bexhoma summary` either. A result folder without that file is summarized as if monitoring
had been active.

## run

`bexhoma run -e 12345678` runs experiment `12345678` again. It needs nothing but the
result folder: every entry script (`bexhoma tpch run ...`, `python ycsb.py ...`,
`bexhoma experiment experiment.yml`) writes its call to `bexhoma-call.json` there:
the entry script, the arguments as given, the parsed options, the mode, the Bexhoma
version and the start time. A call that continues the experiment (`-e 12345678`) adds
its own entry; `summary` adds none.

The rerun is a new experiment with a code of its own. It repeats the recorded calls in
their order, each with `-e <new code>` instead of the old code, so `load` followed by
`run -e` is repeated as both. A call that ends with an exit code other than 0 (e.g. a
failed test) ends the rerun. The new result folder records `rerun_of: 12345678` in its
`bexhoma-call.json`.

- Data the original run created would be found by the rerun: a volume it loaded would be
  reused, and raw data it generated would not be generated again. So the first call of the
  rerun removes the volume (`-rsr`) if the original loaded its own (no configuration in
  `connections.config` has `storage_reused`), and generates the raw data again (`-xrd`, if the
  entry script has it) if a generator log of the original shows that it generated the data.
  Data the original found already there is left as it is. When the result folder does not
  say, or only some configurations reused a volume, the rerun prints a note and adds nothing.
  YAML-driven runs get a note only.
- A YAML-driven run is repeated from the copies of `experiment.yml` (and
  `contract_catalog.yml`) or `experiment.yaml` in the result folder.
- `-cx CONTEXT` runs it in another Kubernetes context instead of the recorded one
  (not for a YAML-driven run).
- It uses the `cluster.config` and the Bexhoma of the working directory, which may differ
  from those of the original run. `bexhoma-call.json` names the Bexhoma version of each
  call; the images and DBMS versions are in the manifests and `connections.config` of the
  result folder.
- A result folder without `bexhoma-call.json` cannot be run again this way.
