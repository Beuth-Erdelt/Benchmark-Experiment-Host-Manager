# Bexhoma Tool

`bexhoma` is the CLI for managing running experiments in a Kubernetes cluster: stopping
components, checking status, inspecting results, and connecting to dashboards or a
running DBMS.
It also dispatches to root-level benchmark scripts, e.g. `bexhoma tpch run`, and to `bexhoma experiment` ([Agent](Agent.md)), `bexhoma environment` ([Environment](Environment.md)) and `bexhoma agent` ([Agent Harness](AgentHarness.md)).

```
usage: bexhoma [-h] [-db] [-fe] [-rp] [-ex EXPORT] [-e EXPERIMENT]
               [-c CONNECTION] [-y] [-v] [-cx CONTEXT] [-o OUTPUT] [-rd REDACT]
               [-ow]
               {stop,status,dashboard,messagequeue,localdashboard,localresults,jupyter,master,data,summary,run,publish}
               [{start,shutdown}]

options:
  -h, --help            show this help message and exit
  -db, --debug          dump debug information
  -fe, --force-evaluate force a re-evaluation of the results (used with summary)
  -rp, --report         write the Markdown report to the result folder; short form of -ex report
  -ex, --export         also write the summary in these formats, comma-separated: report, rocrate
  -e, --experiment      code of experiment
  -c, --connection      name of DBMS
  -y, --yes             stop all experiments without asking (used with stop, without -e and -c)
  -v, --verbose         show more details about Kubernetes objects (used with status)
  -cx, --context        Kubernetes context to use (default: current context)
  -o, --output          folder of the cleaned copy (used with publish; default: publish)
  -rd, --redact         a further term to replace by <redacted>, can be repeated (used with publish)
  -ow, --overwrite      replace an existing cleaned copy (used with publish)
```

| Command | Purpose |
|---|---|
| `stop [-e CODE] [-c DBMS] [-y]` | Remove an experiment's components (SUT, loader, monitoring, ...) from the cluster. `-c` without `-e` stops a DBMS in all experiments. Without both, stops everything after a confirmation (`-y`: without asking). Does not touch persistent storage. |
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
| `publish -e CODE [-o FOLDER] [-rd TERM]` | Write a cleaned copy of a result folder, ready to be published: without credentials, node names, addresses and local paths. |

## stop

`bexhoma stop -e 12345678` removes all components of experiment `12345678`. If a driving
Python script for that experiment is still running, stop it too — otherwise it keeps
creating new components after they've been removed.

`bexhoma stop` without `-e` and `-c` stops all experiments of the namespace, also those of
other people who share it. It lists them and asks first. In a script there is nobody to
ask: it stops nothing and exits with 1, unless `-y` is given. All components of a DBMS are
stopped, also those with names of their own (e.g. `pd` and `tikv` of TiDB). The dashboard,
the message queue, the object store and all volumes are kept.
`bexhoma stop -c PostgreSQL-1` does the same for one DBMS only.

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
| bexhoma-storage-pg-shared-tpch-10      | pg-shared     | tpch-10    | PostgreSQL | Bound    | 17G    |
+---------------------------------------+---------------+------------+------------+----------+--------+
| bexhoma-storage-mo-shared-tpch-100     | mo-shared     | tpch-100   | MonetDB    | Bound    | 210G   |
+---------------------------------------+---------------+------------+------------+----------+--------+
```

The real table also includes `loaded`, `timeLoading`, `storage_class_name`, `storage` and
`size` per volume; `-v` additionally lists Deployments, StatefulSets, Services and Jobs.

If the cluster context declares [object stores](Config.md#object-stores), two more tables follow:

* `Buckets`: the bucket claims (source `claim`).
* `Prefixes`: what bexhoma keeps in the stores with the source `static`, read from the marker objects. This needs the dashboard. The status of a prefix is one of:

| Status | Meaning |
|---|---|
| `In use` | a SUT that is running uses it |
| `Kept` | it is kept with a volume (`-rst`), see [Lifetime of the Data](Storage.md#lifetime-of-the-data) |
| `No volume` | neither a SUT nor a volume of this namespace belongs to it |

A prefix without a volume is usually left over: `bexhoma stop -e <experiment>` removes that of an experiment.
If the bucket is shared with another namespace or cluster, the prefix may belong to a volume there, so check before you delete it.

## dashboard / localdashboard / jupyter

`bexhoma dashboard` forwards the in-cluster dashboard to `http://localhost:8050` and a
Jupyter notebook to `http://localhost:8888` (password `admin`) — use it to inspect
results stored in the cluster. The Jupyter server opens the collector notebooks of
`notebooks/` (see [Collectors](Collectors.md)), which read the results in `/results`.

`bexhoma dashboard start` deploys the dashboard component if it isn't already running,
without forwarding any ports. `bexhoma dashboard shutdown` removes it.

`bexhoma localdashboard` opens the same dashboard at `http://localhost:8050`, but reading
results from the orchestrator's local disk instead.

`bexhoma jupyter` starts a local Jupyter notebook (`http://localhost:8888`, password
`admin`) on the same collector notebooks in `notebooks/`; set `path` in a notebook to the
local result folder. It is only reachable from this computer.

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
so it's reachable at `localhost:9091`, from this computer only.

`-e` and `-c` are optional filters, not required selectors: omitting either widens the
Kubernetes label selector, and the first matching SUT Service found is the one forwarded.
If exactly one SUT is running cluster-wide, leaving both out "just works" — but if several
are running, you get whichever one the Kubernetes API happens to return first, with no
warning about the ambiguity. Pass `-e`/`-c` explicitly whenever more than one SUT may be
running.

## summary

`bexhoma summary -e 12345678` prints the results summary of an experiment. Add `-fe` to
force re-evaluation of stored results before printing.

`-ex` writes the summary in more formats, comma-separated, after the per-connection files of
the result folder are cleaned up (this cannot be undone):

- `report`: the Markdown report for agents (`report/index.md` and detail files), also `-rp`;
- `rocrate`: `ro-crate-metadata.json`, RO-Crate 1.1 metadata of the folder following the
  Process Run Crate profile 0.5: every file with size, format and SHA-256; the run with
  Bexhoma and its version, `bexhoma-call.json` and the YAML copies as its input, the other
  files as its result, start and end, a status from the tests, and the container images of
  the manifests. With `-ex report,rocrate` the crate lists the report too. It is an internal
  description of the folder, e.g. to check an archived copy against its checksums: the folder
  still names namespace, nodes and IPs of the cluster, so the crate names no open licence for
  the data. For a copy to publish use [publish](#publish), which writes a crate of its own.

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

What to consider before a rerun, since the rerun repeats the call, not the cluster:

- **Nodes:** `-rnn`, `-rnl`, `-rnb`, `-rnp` and `-rnw` pin the components to the nodes of the
  original. A node may be gone, cordoned or busy, so pods stay pending; or it may have other
  hardware. The host information of both summaries (CPU, cores, RAM, node) shows whether they ran
  on the same hardware. With `-cx` the recorded node names usually do not exist.
- **Volumes:** a persistent volume is found by its name (DBMS, storage class, benchmark and its
  data parameters such as the scaling factor), not by experiment. Besides the volume the original loaded (removed by the rerun,
  see above), the rerun finds any volume of that name loaded by another experiment in the
  meantime. The storage class of `-rst` must exist in the `cluster.config` used for the rerun.
- **Raw data:** generated raw data is shared by all experiments on the data volume. Data the
  original found is used again only if it is still there; otherwise the rerun generates it and
  its loading times include the generation.
- **Versions:** the Bexhoma images are tagged with the version of the Bexhoma that runs the
  rerun, and the DBMS images come from the templates of the working directory. Compare the
  `image:` fields of the manifests of both result folders; a moving tag such as `latest` can
  point to another version.
- **Cluster configuration:** `cluster.config` of the working directory decides DBMS templates,
  resources of the components, monitoring and storage classes. Its changes since the original
  are not recorded.
- **Load on the cluster:** experiments that run in parallel, `-ms`, and other users of shared
  storage (e.g. Ceph) influence the result, as in the original.
- **Monitoring:** `-m`, `-mc` and `-ma` need the cluster-wide monitoring and the exporters of the
  DBMS, as in the original.
- **Timeouts:** `-et`, `-spt`, `-lt` and `-lit` are repeated as recorded; a slower cluster may reach them.
- **Results:** a rerun is a new measurement. Compare it with the original as two experiments,
  e.g. with a collector; one rerun says little about variance, repetitions (`-nc`) say more.
  Restrictions on publishing the results of a DBMS apply to the rerun as well.

## publish

`bexhoma publish -e 12345678` writes a copy of the result folder of experiment `12345678`
that can be published, e.g. on Zenodo. The result folder itself is not changed. It needs
no cluster connection, only `cluster.config` and the result folder.

- **Refused:** an experiment with a DBMS whose results are kept internal
  (`'publish_results': False` in its entry of `dockers`, see
  [Publishing Results](Publishing-Results.md)) is not copied; the call ends with exit code 1.
- **Left out:** pod describes (`*.describe.log`: node addresses, labels and events),
  pickles and `*.df.parquet` (caches the evaluation rebuilds from the logs).
- **Replaced** in every text file and file name:

  | What | Found in | Replaced by |
  |---|---|---|
  | Node names | `connections.config`, `environment.yml`, `Node:`/`nodeName:`/hostname labels in the logs, and other names of the same scheme (`cl-worker17` finds `cl-master1`) | `node-1`, `node-2`, ...: each node keeps its own pseudonym, so results of the same node stay comparable |
  | Namespaces | contexts of `cluster.config`, `environment.yml`, service names (`<service>.<namespace>.svc`) | `namespace` (or `namespace-1`, ... if there are several) |
  | Private addresses (10/8, 172.16/12, 192.168/16, 100.64/10) and addresses of pods and nodes | the logs and manifests | `ip-1`, `ip-2`, ... |
  | Passwords | `auth` of the connections, `*PASSWORD*` variables, `password=` in URLs | `<password>` |
  | Paths of the result folder and the home folder | everywhere | `<resultfolder>`, `<home>` |
  | Names of contexts, clusters, users and API servers of the kubeconfig, and the terms of `-rd` | everywhere | `<redacted>` |

  Names and addresses inside URL-encoded queries (`%22cl-worker17%22` in the metrics logs)
  are replaced as well. Hardware facts (CPU, cores, memory, kernel), images and versions are
  kept: they are results.
- **Checked:** the copy is scanned for every identifier found (long names also inside
  longer words), private keys, private addresses and passwords. A find aborts the call, and
  nothing is written. Other numbers that look like public addresses are listed under
  "Checked by hand" in `PUBLISHING.md` and printed; they may also be version numbers.
- **Described:** the copy gets its own `ro-crate-metadata.json`, built like the crate of
  [`-ex rocrate`](#summary) but from the cleaned files: sizes, hashes and names are those of
  the copy, `PUBLISHING.md` is listed, and the result data is under CC BY 4.0. It states no
  status of the run, since `publish` builds no summary. A crate the result folder already has
  is not copied, as it describes the folder before cleaning.

The output folder (`-o`, default `publish` in the working directory, git-ignored) then holds

| File | Content |
|---|---|
| `12345678/` | The cleaned copy, with `PUBLISHING.md` (what was left out and replaced, and how often) and `ro-crate-metadata.json` |
| `12345678.zip` | The cleaned copy as a zip, to upload |
| `12345678.mapping.json` | Pseudonym → real name, for the author: keep it private, do not publish it |

Read `PUBLISHING.md` and look through the copy before publishing it: the scan finds what
Bexhoma knows, not names it was never told (use `-rd` for those, e.g. a project or host name).
