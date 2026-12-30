# Concept: Cluster Configuration

Bexhoma reads all cluster and experiment settings from a file called `cluster.config` in the working directory.
The file is a Python dict literal (parsed with `ast.literal_eval`).
A fully-commented template is provided at [`k8s-cluster.config`](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s-cluster.config).

Copy it to `cluster.config` and adjust the sections below before running any experiment.

---

## Top-Level Structure

```python
{
    'benchmarker': { ... },   # local paths used by the orchestrator
    'credentials': { ... },   # Kubernetes cluster access and monitoring config
    'volumes':     { ... },   # benchmark data sources and init-script sets
    'instances':   { ... },   # legacy (unused in Kubernetes mode)
    'dockers':     { ... },   # DBMS configurations — see DBMS.md
}
```

---

## `benchmarker` — Local Orchestrator Paths

```python
'benchmarker': {
    'resultfolder': '/home/myself/benchmarks'
},
```

| Key | Description |
|---|---|
| `resultfolder` | Absolute path on the **local machine** where experiment results are written. Must exist and be writable. This directory is also mounted into the evaluator container so results are accessible from inside the cluster. |
---

## `credentials` — Kubernetes Access and Monitoring

### Cluster Contexts

```python
'credentials': {
    'k8s': {
        'appname': 'bexhoma',
        'context': {
            'my-context': {
                'namespace':       'my-namespace',
                'clustername':     'My Cluster',
                'service_sut':     '{service}.{namespace}.svc.cluster.local',
                'port':            9091,
                'storage_classes': ['local-hdd', 'shared', 'cephcsi'],
                'object_stores': {   # optional, see Object Stores
                    'ceph': {'source': 'claim', 'storage_class': 'rook-ceph-bucket'},
                },
            },
        },
        'monitor': { ... },   # see below
    }
}
```

| Key | Description |
|---|---|
| `appname` | Label applied to all Kubernetes objects created by bexhoma. Do not change — it is used for cleanup and status queries. |
| `context` | Dict of named Kubernetes contexts. The key must match a context name in your `kubeconfig`. You can define multiple clusters here and switch between them with the `-cx` CLI flag. |
| `context.<name>.namespace` | Kubernetes namespace in which bexhoma deploys all components. Ensure your kubeconfig user has `get`/`create`/`delete` rights on this namespace. |
| `context.<name>.clustername` | Human-readable label shown in experiment summaries and reports. |
| `context.<name>.service_sut` | DNS name template for reaching the SUT (System Under Test) service from within the cluster. The placeholders `{service}` and `{namespace}` are filled in automatically. The default follows the standard Kubernetes in-cluster DNS pattern. |
| `context.<name>.port` | Local base port for forwarding traffic to the SUT via `kubectl port-forward`. Defaults to `9091`. The remote port is always the SUT service's `port-dbms` (9091 inside the cluster). `bexperiments master` uses the first free local port from this one on, so several DBMS can be forwarded at the same time; give each context its own range (e.g. 9091 and 9191) to forward to several clusters at once. |
| `context.<name>.storage_classes` | Optional list of Kubernetes StorageClass names available in this cluster for the SUT persistent volume, e.g. `['local-hdd', 'shared', 'cephcsi']`. Each name must match an actual `StorageClass` object in the cluster. Passed via `-rst`/`--request-storage-type`. `''`/unset (ephemeral storage) and `'ramdisk'` (in-memory) are always valid and do not need to be listed here. |
| `context.<name>.object_stores` | Optional dict of named object stores (S3) for DBMS that keep data in one; see [Object Stores](#object-stores). Chosen with `-ros`/`--request-object-store`. |

To use a **second cluster** simply add another entry under `context`:

```python
'context': {
    'cluster-a': { 'namespace': 'benchmarks', ... },
    'cluster-b': { 'namespace': 'experiments', ... },
},
```

Pass `-cx cluster-b` on the command line to run an experiment on the second cluster.

### Object Stores

A DBMS that keeps data in object storage (`object_storage` in its [docker entry](DBMS.md)) gets a bucket the way it gets a volume; for an overview see [Object Storage (S3)](Object-Storage.md).
The stores are declared per context, each under a name of lower-case letters, digits and `-`:

```python
'object_stores': {
    'ceph': {
        'source': 'claim',
        'storage_class': 'rook-ceph-bucket',
    },
    'aws': {
        'source': 'static',
        'endpoint': 'https://s3.eu-central-1.amazonaws.com',
        'region': 'eu-central-1',
        'path_style': False,
        'bucket': 'my-bucket',
        'prefix': 'bexhoma',
        'secret': 'my-s3-credentials',
    },
    'garage': {
        'source': 'garage',
        'storage_class': 'shared',
        'storage_size': '100Gi',
    },
},
```

* `claim`: bexhoma creates an `ObjectBucketClaim`, and the cluster (e.g. Ceph through Rook) creates the bucket and its keys. Every SUT gets a bucket of its own, with its data below the fixed prefix `data`.
* `static`: any S3-compatible store with an existing bucket. Every SUT gets a prefix of its own below `prefix`. Bexhoma marks it with an object `.bexhoma.json`, and deletes objects only below a prefix that it marked itself. It never creates or deletes the bucket.
* `garage`: bexhoma starts a small S3 store, [Garage](https://garagehq.deuxfleurs.fr/), for the experiment and removes it at the end; see [Garage](#garage).

| Key | Source | Description |
|---|---|---|
| `source` | all | `claim`, `static` or `garage`, required |
| `storage_class` | `claim`, `garage` | StorageClass of the bucket claims, or of the volume of Garage; required |
| `storage_size` | `garage` | Size of the volume of Garage. It holds the data of all SUTs of the experiment that use the store. Default: `100Gi` |
| `endpoint` | `static` | `http(s)://host[:port]`, required; it must be reachable from the pods of the cluster |
| `bucket` | `static` | Name of an existing bucket, required |
| `secret` | `static` | Name of a Kubernetes Secret in the namespace that holds the keys, required |
| `secret_keys` | `static` | The two keys of that Secret: access key, secret key. Default: `['AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY']` |
| `prefix` | `static` | Where bexhoma puts its prefixes. Default: `bexhoma`; must not be empty |
| `region` | all | Default: `us-east-1` |
| `path_style` | all | `True` (default): `endpoint/bucket`; `False`: `bucket.endpoint` |
| `tls_verify` | `claim`, `static` | `False` accepts any certificate. Default: `True` |
| `ca_secret` | `claim`, `static` | Name of a Secret with the CA certificate of the endpoint as `ca.crt`; it is mounted at `/etc/bexhoma-s3-ca` |
| `delete_timeout` | all | Seconds to wait until a deleted bucket, or the objects of a prefix, are gone. Default: `600` |

The keys themselves never belong in `cluster.config`; an entry with a key pair is refused. Create the Secret of a `static` store once per namespace, for example:

```bash
kubectl create secret generic my-s3-credentials --from-env-file=s3.env
```

where `s3.env` has the lines `AWS_ACCESS_KEY_ID=...` and `AWS_SECRET_ACCESS_KEY=...`.

If one store is declared, it is used. With several, `-ros <name>` is required; there is no default source.
Declare a `claim` store where the cluster offers bucket claims: every SUT gets a bucket and keys of its own, and cleanup removes them in one step.
Use `static` everywhere else.

Bexhoma tests a store (put, get, list and delete one object) before the first SUT that uses it starts, and stops the experiment if that fails.
Its own S3 operations run in the dashboard pod, whose image must contain boto3 (`bexhoma/evaluator_dbmsbenchmarker`); an older dashboard has to be restarted with a current image.

#### Garage

A store with the source `garage` is for checks of compatibility: a second implementation of S3 shows whether a DBMS relies on the behaviour of another one.
Do not use it to compare performance. It is a single pod, and on a volume in Ceph it stacks S3 on block storage.

* The first SUT that uses the store starts it, all SUTs of the experiment share it, and it is removed when the experiment ends. The manifest is [deploymenttemplate-bexhoma-garage.yml](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/k8s/deploymenttemplate-bexhoma-garage.yml).
* Bexhoma generates the keys for each experiment and keeps them in a Kubernetes Secret, which is removed with the store.
* **The volumes of the SUTs that use it (`-rst`) are removed with it**, because their tables are in the store. They survive a restart of the SUT, so repetitions (`-nc`) reuse the loaded data, but the next experiment has to load again.
* With a SUT that is kept running (`-ks yes`, modes `load` and `start`), the store and the volumes are kept, too, until `bexhoma stop -e <code>`.
* With `'path_style': False`, the bucket has a host name of its own in the cluster (`bexhoma.<service>`).

Garage v2.5.0 ignores the conditions of conditional writes (`If-None-Match`, `If-Match`): it writes in any case and reports success.
Do not use it for a system that relies on them, for example to commit to a table format or to elect a leader. Bexhoma itself does not use them.
Checksums (CRC32, SHA-1, SHA-256), multipart uploads, paged lists, deletion of many objects in one request and both ways to address a bucket were tested and work.

---

### `monitor` — Hardware and Application Metrics

The `monitor` block sits inside `credentials.k8s` and controls how Prometheus metrics are collected during experiments.

```python
'monitor': {
    'service_monitoring':             'http://prometheus.monitor.svc.cluster.local:9090/api/v1/',
    'service_monitoring_application': 'http://{service}.{namespace}.svc.cluster.local:9090/api/v1/',
    'extend': 0,
    'shift':  0,
    'scrape_interval': 30,
    'metrics': {
        'total_cpu_memory':     { ... },
        'total_cpu_util':       { ... },
        'total_network_rx':     { ... },
        ...
    },
    'postgresql': { 'metrics': { ... } },
    'mysql':      { 'metrics': { ... } },
    'pgbouncer':  { 'metrics': { ... } },
    'tidb':       { 'metrics': { ... } },
    'tikv':       { 'metrics': { ... } },
    'pd':         { 'metrics': { ... } },
    'yb-master':  { 'metrics': { ... } },
    'yb-tserver': { 'metrics': { ... } },
    ...
}
```

Besides `metrics`, every set of metrics is one for the application metrics of a DBMS (`-ma`), which names one or several of them, see [Monitoring](Monitoring.md#named-application-metric-sets).

#### Prometheus endpoints

| Key | Description |
|---|---|
| `service_monitoring` | URL of the **cluster-level** Prometheus API (`/api/v1/` suffix required). The default points to the shared `prometheus` service in the `monitor` namespace. This is used for hardware metrics (CPU, memory, network, disk I/O). Replace it with your external or in-cluster URL when using another Prometheus installation. Bexhoma tests reachability at the start of each experiment. `bexhoma environment create` also uses it, from inside the dashboard pod, to read node occupancy (via kube-state-metrics) and to check which hardware metrics have data, so it must be reachable from within the cluster (see [Environment](Environment.md)). |
| `service_monitoring_application` | URL template for the **per-experiment** Prometheus that bexhoma installs itself (used for application-level metrics with `-ma`). The placeholders `{service}` and `{namespace}` are substituted automatically. Leave as-is unless you have a custom application exporter setup. |

#### Timing adjustments

| Key | Description |
|---|---|
| `extend` | Number of seconds added to both ends of each monitoring interval. An interval `[t, t']` becomes `[t − extend, t' + extend]`. Default 0. Only for clocks that are out of sync; keep it well below the gap between phases (≤ 5 s), otherwise peak values (Max RAM) of the next phase are counted. |
| `shift` | Number of seconds to shift the entire interval forward. An interval `[t, t']` becomes `[t + shift, t' + shift]`. Useful if container clocks are systematically ahead of the Prometheus clock. |
| `scrape_interval` | Seconds between two scrapes of the cluster Prometheus (default 30). Phases shorter than 1.2 intervals (SUT, workers, jobs selected by `{pods}`) or 2 intervals (jobs with an old query) are not measurable: their `CPU [CPUs]` is shown as `n/a` and left out of the CPU test (see [Monitoring.md](Monitoring.md#short-phases)). Not the same as `prometheus_interval`, which only sets bexhoma's own Prometheus. |

#### Hardware metric definitions (`metrics`)

The `metrics` dict defines which cluster-level (cAdvisor / node-exporter) metrics to collect for every experiment phase.
Each entry has:

```python
'total_cpu_util': {
    'type':   'cluster',    # 'cluster' = hardware metric; 'application' = DBMS-specific
    'active': True,         # False = skip this metric
    'metric': 'gauge',      # 'gauge' (mean), 'counter' (increase), or 'ratio' (max)
    'query':  '<promql>',   # PromQL; {configuration}, {experiment}, {pods}, {namespace}, {host}, {gpuid}, {database}, {schema} are substituted
    'title':  'CPU Utilization [CPUs]',   # unit in brackets: what the query's value is measured in
},
```

| Field | Values | Effect |
|---|---|---|
| `type` | `cluster` | Queried from `service_monitoring` (hardware metrics) |
| `type` | `application` | Queried from `service_monitoring_application` (DBMS-specific metrics) |
| `active` | `True` / `False` | Set to `False` to disable a metric without removing it |
| `metric` | `gauge` | Aggregated as mean over the interval |
| `metric` | `counter` | Aggregated as the increase over the interval (see [Monitoring.md](Monitoring.md#metric-kinds)) |
| `metric` | `ratio` | Aggregated as max over the interval |
| `query` | PromQL string | Placeholders: `{configuration}`, `{experiment}`, `{pods}` (pod regex of the query set, see [Monitoring.md](Monitoring.md#pods-of-a-phase)), `{namespace}`, `{host}`, `{gpuid}`, `{database}`, `{schema}`; literal PromQL braces are written `{{ }}` |
| `sparse` | `True` (optional) | The metric only has a Prometheus series while its value is non-zero (e.g. backends waiting on locks, or CPU throttling of a container without a CPU limit). No data then means 0, so the report lists the gap as expected instead of failing the "No monitoring metrics missing" test |
| `sparse_components` | list of component types (optional) | Like `sparse`, but only for these components, e.g. `['loader', 'benchmarker', ...]` for the filesystem I/O of client containers |
| `activity_dependent` | key of another metric (optional) | The metric only has a series once the component did something, e.g. disk I/O (`total_fs_read`, `total_fs_write`). A gap is then a warning, not a failure, when the named metric (`total_cpu_util`) has data for the same connection and component: the pods were scraped, they just did no I/O. See [Monitoring.md](Monitoring.md#missing-metrics) |
| `needs` | `'object_storage'` or `'ceph_rgw'` (optional) | The metric is only collected for a SUT with a bucket, or with a bucket on a Ceph whose object gateways are in Prometheus; it is switched off for other configurations. See [Monitoring.md](Monitoring.md#object-storage-metrics) |

The default set of hardware metrics covers CPU utilization, CPU throttle, memory (working set and including page cache), network RX/TX, filesystem read/write, and, for the whole node rather than the container, I/O wait and per-core utilization (maximum and variance).
Pick `metric` by what the query returns, not by the underlying series: a query that already applies `rate()` returns a value per second and is a `gauge`; only a query returning an ever-growing total is a `counter`.
A title names the unit in brackets, and says "since Start" or "since Stats Reset" when the value is an average over the server's lifetime rather than over the phase.
The filesystem metrics count the largest device per pod: cAdvisor reports a RAID device and each of its member disks, so summing over devices would count every read and write several times.
GPU metrics (DCGM) are present but disabled by default (`active: False`).

#### Named application metric sets

In addition to the `metrics` dict, named sub-dicts define **DBMS-specific** application metrics that are scraped when application monitoring (`-ma`) is enabled for a matching DBMS.
Each DBMS configuration (in `dockers`) references one of these sets by name via its `monitor.sut.metrics` or `monitor.worker.metrics` field.

| Name | Used by |
|---|---|
| `postgresql` | PostgreSQL, PgDuckDB, OrioleDB, PGBouncer (SUT component) |
| `pgbouncer` | PGBouncer (pool component) |
| `mysql` | MySQL |
| `tidb` | TiDB (SQL layer) |
| `tikv` | TiDB (TiKV storage) |
| `pd` | TiDB (Placement Driver) |
| `yb-master` | YugabyteDB (master nodes) |
| `yb-tserver` | YugabyteDB (tablet servers) |
| `cockroachdb` | CockroachDB (worker nodes) |
| `dragonfly` | Dragonfly, DragonflyCluster (worker nodes) |
| `redis` | Redis (worker nodes) |
| `cassandra` | Cassandra (SUT), CassandraCluster (worker nodes) |
| `scylladb` | ScyllaDB (SUT), ScyllaDBCluster (worker nodes) |
| `aerospike` | Aerospike (SUT), AerospikeCluster (worker nodes) |

Each named set follows the same structure as `metrics` above.
See [Monitoring](Monitoring.md) for details on enabling and interpreting application metrics.

---

## `volumes` — Data Sources and Init Scripts

The `volumes` section maps each benchmark type to a set of named init-script sequences.
Experiment scripts (`tpch.py`, `ycsb.py`, etc.) reference these by the volume key and script-set name.

```python
'volumes': {
    'tpch': {
        'id': '2',
        'initscripts': {
            'Schema': [
                'initschema-tpch.sql',
            ],
            'Index': [
                'initindexes-tpch.sql',
            ],
            'Constraints': [
                'initconstraints-tpch.sql',
            ],
            'Statistics': [
                'initstatistics-tpch.sql',
            ],
            'Index_and_Constraints': [
                'initindexes-tpch.sql',
                'initconstraints-tpch.sql',
            ],
            'Index_and_Statistics': [
                'initindexes-tpch.sql',
                'initstatistics-tpch.sql',
            ],
            'Constraints_and_Statistics': [
                'initconstraints-tpch.sql',
                'initstatistics-tpch.sql',
            ],
            'Index_and_Constraints_and_Statistics': [
                'initindexes-tpch.sql',
                'initconstraints-tpch.sql',
                'initstatistics-tpch.sql',
            ],
        }
    },
    'tpcds':    { 'id': '1', 'initscripts': { ... } },
    'tpcc':     { 'id': '1', 'initscripts': { ... } },
    'ycsb':     { 'id': '1', 'initscripts': { ... } },
    'benchbase': { 'id': '1', 'initscripts': { ... } },
    ...
}
```

### Volume keys and `id`

| Field | Description |
|---|---|
| key (`tpch`, `ycsb`, …) | Identifier referenced by experiment scripts to locate the correct init-script set |
| `id` | A numeric tag appended to the Kubernetes PVC name to allow multiple incompatible data formats for the same benchmark to coexist on the cluster (e.g., switching between columnar and row-store schemas without overwriting data). Changing `id` effectively creates a new storage volume. |

### `initscripts` — named script sequences

Each entry under `initscripts` is a named list of files.
Experiment CLI flags (`-xii`, `-xic`, `-xis`) are independent switches — any of the
8 combinations may be set — and together select which post-load script set is
executed (`bexhoma/spec.py::resolve_indexing_key()` is the single source of
truth for the flags-to-key mapping):

| `-xii` (indexes) | `-xic` (constraints) | `-xis` (statistics) | Script set |
|---|---|---|---|
| | | | (none — no post-load step) |
| ✓ | | | `Index` |
| | ✓ | | `Constraints` |
| | | ✓ | `Statistics` |
| ✓ | ✓ | | `Index_and_Constraints` |
| ✓ | | ✓ | `Index_and_Statistics` |
| | ✓ | ✓ | `Constraints_and_Statistics` |
| ✓ | ✓ | ✓ | `Index_and_Constraints_and_Statistics` |

All post-load steps run after data ingestion; `Schema` (no flag needed) runs
before it, to create the empty schema.

Scripts are executed in list order.
The file suffix determines how they are executed:

| Suffix | Execution |
|---|---|
| `.sql` | Piped to the DBMS command-line client via the `loadData` command from the `dockers` entry |
| `.sh` | Executed as a shell script inside the SUT container |

Script files must be present in the benchmark's experiment config folder, e.g., `experiments/tpch/<DBMS>/` for TPC-H.
See [DBMS](DBMS.md) for per-DBMS DDL script locations.

### Placeholders in init scripts

Init scripts may use these placeholders, which bexhoma substitutes at runtime:

| Placeholder | Value |
|---|---|
| `{BEXHOMA_DATABASE}` | Target database name (used in database-per-tenant mode) |
| `{BEXHOMA_SCHEMA}` | Target schema name (used in schema-per-tenant mode) |

### Volumes defined in the default config

| Key | Benchmark | Typical script sets |
|---|---|---|
| `tpch` | TPC-H | `Schema`, `Schema-Columnar`, `Schema_dummy`, `Index`, `Constraints`, `Statistics`, `Index_and_Constraints`, `Index_and_Statistics`, `Constraints_and_Statistics`, `Index_and_Constraints_and_Statistics`, `Schema_tenant`, `Index_and_Constraints_and_Statistics_tenant`, `SF1`, `SF10`, `SF30`, `SF100`, `SF300` (each with optional `-index` and `-index-constraints` variants) |
| `tpcds` | TPC-DS | `Schema`, `Schema_dummy`, `Index`, `Index_and_Constraints`, `Index_and_Constraints_and_Statistics`, `SF1`, `SF10`, `SF30`, `SF100` (each with optional `-index` and `-index-constraints` variants) |
| `tpcc` | HammerDB / Benchbase TPC-C | `Schema`, `Checks` |
| `ycsb` | YCSB | `Schema`, `Checks` |
| `benchbase` | Benchbase | `Empty`, `Schema`, `Checks`, `Schema_tenant`, `Checks_tenant` |

---

## `instances` — IaaS Settings

```python
'instances': {},
```

This section belongs to an IaaS (VM-based) deployment mode.
It is **not used** in Kubernetes mode and should be left empty.

---

## `dockers` — DBMS Configurations

The `dockers` section defines how each DBMS is started, connected to, and monitored.
It also says which benchmarks a DBMS can run (`benchmarks`), and what each benchmark needs of it: scripts, job templates, parameters, tenancy modes.
Nothing else is specific to a DBMS: the entry scripts read it from here, and a DBMS name, alias and SQL dialect are defined only here.
See [DBMS](DBMS.md) for the full reference, [Benchmarks of a DBMS](DBMS.md#benchmarks-of-a-dbms) for the keys of `benchmarks`, and per-DBMS configuration snippets.

---

## Minimal Working Configuration

The minimum set of changes required to run the first experiment on a new cluster:

1. Set `benchmarker.resultfolder` to a local directory that exists and is writable.
2. Under `credentials.k8s.context`, add an entry whose key matches a context in your `kubeconfig`, and set `namespace` to the Kubernetes namespace you have access to.
3. Set `credentials.k8s.monitor.service_monitoring` to the URL of a Prometheus instance in your cluster, or leave it as a placeholder if you have no preinstalled Prometheus (bexhoma will install one per experiment).
4. Ensure the storage classes referenced in `k8s/pvc-bexhoma-results.yml` and `k8s/pvc-bexhoma-data.yml` exist in your cluster and support `ReadWriteMany` access.

Everything else can be left at its default values for a first run.
