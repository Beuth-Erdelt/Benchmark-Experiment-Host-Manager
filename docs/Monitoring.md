# Concept: Monitoring

Bexhoma automatically observes resource consumption of every cluster component during each benchmark phase and stores the metrics alongside the experiment results.
Metrics are fetched from Prometheus after each phase completes and are included in the experiment summary and in the result files consumed by evaluators and collectors.

---

## Monitoring Modes

Three CLI flags control how deeply bexhoma monitors an experiment:

| Flag | Scope | What is collected |
|---|---|---|
| (none) | No monitoring | No metrics are collected |
| `-m` | SUT only | System metrics of the SUT and its workers |
| `-mc` | All components | System metrics of the SUT, its workers, the loader, the data generator and the benchmarker |
| `-ma` | Application metrics | DBMS-internal metrics from an exporter sidecar (e.g., pgexporter) in the SUT pod |

`-m` and `-mc` cover hardware metrics (CPU, memory, network, disk) and use the same cluster-wide source (see [Prometheus and cAdvisor Provisioning](#prometheus-and-cadvisor-provisioning)); they differ only in which components' metrics are fetched.
Network and disk metrics need a preinstalled Prometheus whose exporters report them: the cAdvisor bexhoma installs itself runs with `--disable_metrics disk,network,...` (see below).
`-ma` adds DBMS-internal statistics (buffer pool hits, query rates, replication lag, etc.) scraped from an exporter sidecar.
Sidecar containers in the SUT pod are only used for application metrics, never for system metrics.
`-ma` is experimental.

Which hardware metrics are collected is decided by each metric's `active` flag in `cluster.config` (see [Config](Config.md)).
`-mm` overrides that flag for a single experiment, e.g. `-mm total_gpu_util=on,total_network_rx=off`, and needs `-m` or `-mc`.
Unknown keys stop the experiment before anything is deployed, and the four CPU/RAM metrics the summary reads (`total_cpu_util_s`, `total_cpu_util`, `total_cpu_memory`, `total_cpu_memory_cached`) cannot be switched off.
`bexhoma environment create` lists the available keys under `monitoring.hardware` in `environment.yml` (see [Environment](Environment.md)); in an agent's `experiment.yml`, `observe.metrics` is a list of the keys the hypothesis relies on, which are switched on (it cannot switch metrics off) and must be given whenever hardware monitoring is on.

---

## Prometheus and cAdvisor Provisioning

Bexhoma uses Prometheus as the metrics store and cAdvisor as the container metrics exporter.
At the start of each experiment, bexhoma tests whether the configured Prometheus URL is reachable by sending a `query_range` request from inside the dashboard pod.
Based on the result, it takes one of two paths:

### Preinstalled Prometheus

If your cluster already has a Prometheus server (common in production and managed clusters), set `service_monitoring` in `cluster.config` to its URL and bexhoma will use it directly.
No additional components are installed.

### Auto-Installed Prometheus

If no preinstalled Prometheus is reachable, bexhoma installs the required components automatically, for `-m` and `-mc` alike:

| Component | Scope | Template file |
|---|---|---|
| cAdvisor DaemonSet | One pod on every cluster node, shared by all experiments | `k8s/daemonsettemplate-monitoring.yml` |
| Prometheus server | One per experiment, removed during the cleanup phase | `k8s/deploymenttemplate-bexhoma-prometheus.yml` |

The per-experiment Prometheus is configured at startup to scrape the cAdvisor pods of the DaemonSet.
cAdvisor runs in a container named `cadvisor` behind the headless service `bexhoma-service-monitoring-default` on port 9300.
Prometheus runs with a service port named `port-prometheus` on port 9090.

With a preinstalled Prometheus, the per-experiment Prometheus is only started for `-ma`, to scrape the exporter sidecars.

---

## Hardware Metrics

Hardware metrics come from cAdvisor (per container), node-exporter (per node) and DCGM (per GPU) via Prometheus. The default definitions in `cluster.config` (key, kind and unit) are:

| Category | Metrics (key: kind) | Source |
|---|---|---|
| CPU | `total_cpu_util` CPUs in use (`gauge`), `total_cpu_util_s` CPU seconds (`counter`), `total_cpu_util_user_s` / `total_cpu_util_sys_s` user and system seconds (`counter`) | container |
| CPU throttling | `total_cpu_throttled` throttled seconds per second (`gauge`), `total_cpu_throttled_s` throttled seconds (`counter`); both `sparse` | container |
| CPU of other containers in the pod | `total_cpu_util_others` (`gauge`), `total_cpu_util_others_s` (`counter`) — disabled by default | container |
| Memory | `total_cpu_memory` working set in MiB (`gauge`), `total_cpu_memory_cached` usage including page cache in MiB (`gauge`) | container |
| Network | `total_network_rx` / `total_network_tx` MiB received / sent (`counter`) | pod |
| Filesystem | `total_fs_read` / `total_fs_write` MiB read / written (`counter`), largest device per pod | container |
| Per-core utilisation | `max_core_util` busiest core in % (`ratio`), `core_variance` variance of the per-core busy share in %² (`ratio`) | node |
| I/O wait | `io_wait_pct` share of busy CPU time spent in I/O wait in % (`ratio`), `io_wait_total` I/O wait CPU seconds (`counter`) | node |
| GPU (DCGM) | `total_gpu_util` %, `total_gpu_power` W, `total_gpu_memory` MiB, each summed over the pod's GPUs (`gauge`) — disabled by default | GPU |
| Ceph pool | `ceph_pool_write` / `ceph_pool_read` MiB, `ceph_pool_write_ops` / `ceph_pool_read_ops` operations (`counter`), all clients of the pool | Ceph pool |
| Ceph volume | `ceph_volume_write` / `ceph_volume_read` MiB, `ceph_volume_write_ops` / `ceph_volume_read_ops` operations (`counter`), `ceph_volume_write_latency` / `ceph_volume_read_latency` ms as Ceph sees it (`gauge`) | the SUT's own RBD volume(s) |
| Ceph other volumes | `ceph_others_write_rate` MiB/s, `ceph_others_write_ops_rate` / `ceph_others_read_ops_rate` operations/s (`gauge`), every other volume in the same pool | Ceph pool |
| Ceph object gateways | `ceph_rgw_put` / `ceph_rgw_get` MiB, `ceph_rgw_put_ops` / `ceph_rgw_get_ops` operations (`counter`), `ceph_rgw_put_latency` / `ceph_rgw_get_latency` ms (`gauge`) | all gateways (S3), all clients |

Node-level metrics describe the whole node the SUT runs on, including other workloads on it, not only the SUT container.
The node metrics of workers spread over several nodes (`-rnw`) cover all of these nodes in one series: cores are told apart `by (instance, exported_cpu)`, so `max_core_util` is the busiest core and `core_variance` the variance over all cores of all nodes; `io_wait_pct` is the I/O wait of all nodes over their busy time, `io_wait_total` the sum.
The Ceph metrics are explained in [Ceph storage metrics](#ceph-storage-metrics) and [Object storage metrics](#object-storage-metrics) below.
The filesystem metrics take the largest device per pod because cAdvisor reports a RAID device and each of its member disks; summing over devices would count every read and write several times.
They count block-device I/O: a volume on a network filesystem (e.g. CephFS, NFS) does its I/O over the network, so it shows in the network metrics instead, and filesystem metrics compare storage backends fairly only when all of them are block devices.

Metrics marked as disabled (`active: False` in `cluster.config`) are present in the configuration but skipped during collection.
To enable them, set `active: True` on the relevant entries, or switch them per experiment with `-mm`.
`bexhoma environment create` records under `monitoring.hardware` whether the cluster's Prometheus actually has data for each metric (`available`).

### Metric kinds

A metric's `metric` field says how its time series is reduced to one value per phase:

| Kind | Reduced to | Use for |
|---|---|---|
| `counter` | the increase during the phase: the sum of its rises (a drop, e.g. a pod leaving the sum, is not subtracted); for a job selected by its own pods also its first value, else maximum − minimum (see [Pods of a phase](#pods-of-a-phase)) | queries returning an ever-growing total, e.g. CPU seconds |
| `gauge` | mean | current values, and queries that already apply `rate()` (a value per second) |
| `ratio` | maximum | ratios and per-node peaks |

A title names the unit in brackets, and says "since Start" or "since Stats Reset" when the value is an average over the server's lifetime rather than over the phase.

See [Config.md](Config.md) for the full metric schema and how to add or modify metric definitions.

---

## PromQL Queries and Placeholders

Every metric definition contains a PromQL query string.
Bexhoma substitutes the following placeholders at runtime before sending the query:

| Placeholder | Substituted value |
|---|---|
| `{configuration}` | The name of the current DBMS configuration, lower-case (e.g., `postgresql-1`) |
| `{experiment}` | The numeric experiment code (e.g., `1775855486`) |
| `{pods}` | A regex of the pods the query is about, per query set (see [Pods of a phase](#pods-of-a-phase)) |
| `{namespace}` | The namespace of the cluster context |
| `{host}` | The Kubernetes node hosting the SUT; in `metrics_<statefulset>` the nodes of the workers, as a regex alternation (`(n1\|n2)`) when there are several, so match it with `instance=~"{host}"` |
| `{gpuid}` | Pipe-separated list of GPU UUIDs present in the SUT pod; in `metrics_<statefulset>` those of all worker nodes |
| `{database}` | The database name (the tenant's database in database-per-tenant mode) |
| `{schema}` | The schema name (the tenant's schema in schema-per-tenant mode) |
| `{storage_class}` | The StorageClass of the configuration's PVC (the cluster default resolved when `-rst ''`) |
| `{pool}` | The Ceph pool behind that StorageClass (`parameters.pool` of a Ceph CSI class) |
| `{rbd_images}` | The RBD images behind the configuration's PVCs, as a regex alternation (`csi-vol-a\|csi-vol-b`) |

The three storage placeholders are filled once per configuration after the SUT is deployed, and only when some query uses them.
When one cannot be filled, every metric that uses it is switched off for that configuration (see below), so it is neither fetched with an empty label nor reported as missing.

Because bexhoma uses Python's `str.format()` for substitution, literal PromQL label selector braces `{}` must be written as `{{}}` in the config:

```python
# PromQL:  container_cpu_usage_seconds_total{container="dbms"}
# In config:
'query': 'sum(container_cpu_usage_seconds_total{{container="dbms"}})'
```

### Container label substitution

The container label `"dbms"` in queries targets the SUT container.
Bexhoma automatically produces parallel queries for other container roles by substituting this label:

| Container role | Label value |
|---|---|
| SUT (DBMS) | `dbms` |
| Data generator | `datagenerator` |
| Sensor / sidecar | `sensor` |
| Benchmarker driver | `dbmsbenchmarker` |

This means a single metric definition covers all components without requiring separate query entries for each.

### Pods of a phase

A stopped pod's cAdvisor series does not end when the pod stops: Prometheus keeps returning its last value for about five minutes.
A query by name pattern then still sums the previous repetition's SUT or the previous round's benchmarker into the next phase (its Max RAM, its CPU total).
The cAdvisor queries in `k8s-cluster.config` handle this in two ways:

- **`{pods}`**: each connection file holds one query set per scope, each with its own pod regex:

  | Query set | `{pods}` | Used for |
  |---|---|---|
  | `metrics` | `(<deployment>\|...)-.*`, e.g. `(bexhoma-pool-pg-1-<experiment>\|bexhoma-sut-pg-1-<experiment>)-.*` | the SUT and the other Deployments of the configuration (e.g. a pool), not its loading and benchmarker jobs. Without Deployments of bexhoma: `bexhoma-[a-z0-9]+-<configuration>-<experiment>-.*` |
  | `metrics_benchmarker` | `<benchmarker job name>-[a-z0-9]{5}` | the benchmarker job of exactly this connection |
  | `metrics_loading` | `bexhoma-loading-<configuration>-<experiment>-<run>-.+` | all loading jobs of this repetition (loader, data generator) |
  | `metrics_<statefulset>` | `(.*)<worker name>-(.*)` | workers; left out when the DBMS runs without workers |

  The job names are those of the job manifests, so a job's queries see only its own pods, whatever the gap to the previous round.
  The SUT's network and "CPU Others" queries have no `container="dbms"` filter; they select the pods of the configuration's Deployments, not its loading and benchmarker pods.
  A pool (e.g. PGBouncer) belongs to the SUT: every request passes through it. It has no `dbms` container, so it adds only to network and "CPU Others", and traffic between pool and DBMS counts on both sides.
  Several benchmarker jobs in one round each get their own row instead of the sum of all of them.
- **Stale series filter**: every instant selector `X` is written `(X and (time() - timestamp(X)) < 90)`, which drops a series whose newest sample is older than 90 s.
  This keeps the previous SUT pod out of the next repetition, which starts minutes later.
  The `irate(...)` queries need no filter: a stale series has rate 0.
  The threshold assumes a scrape interval of about 30 s; with a longer `scrape_interval`, raise the `90` in the queries to about three intervals.

`{namespace}` keeps pods of other namespaces out: worker pod names carry no experiment code.

A scoped job's counter starts at 0 before its first scrape, so its first value counts as growth: a loader with a single scrape gets its CPU total instead of 0.
What a job pod does after its last scrape is lost: its counter totals are too low by up to one scrape interval of work per pod (see [Malfunctions](Malfunctions.md#not-noticed)).
Whether a connection is scoped is read from its stored queries (its job query set differs from `metrics`); with a literal pod pattern in `cluster.config`, the job query sets equal `metrics` and the rule is `max - min`, without a message.
The scoped queries are the cAdvisor metric definitions of `k8s-cluster.config`.

---

## Ceph Storage Metrics

When the SUT's volume lives on Ceph, the Ceph manager's Prometheus exporter tells what happened on the storage side during each phase: the SUT's own volume, every other volume in the same pool, and the pool as a whole.
The cluster and its Ceph pools are normally shared and busy, so load from other volumes is the usual operating condition, not a fault.
It matters for an interpretation when it differs between the configurations or phases being compared.
In a sweep that compares a Ceph class with node-local or in-memory storage, exposure to the shared pool is part of what distinguishes the storage backends, not a confounder between them.

### Where they apply

The metrics need Ceph CSI storage. On other storage they are switched off per configuration, and the configuration's `storage_monitoring` record in `connections.config` says why:

| Storage (`-rst`) | Pool metrics | Volume and other-volume metrics |
|---|---|---|
| none (ephemeral), `ramdisk` | off, no Kubernetes call | off |
| Ceph RBD class (e.g. `cephcsi`, `nvme`), also as the cluster default `''` | on | on |
| CephFS class (e.g. `shared`) | on | off: CephFS has no per-volume statistics |
| other provisioner, legacy Rook FlexVolume class | off | off |
| StorageClass unreadable, PVC without a bound RBD image | as far as resolved | off |
| Prometheus has no Ceph series for the pool, or could not be asked | off | off |

Bexhoma checks once per pool, through the dashboard pod, whether Prometheus reports the pool (`ceph_pool_metadata`) and keeps per-image statistics for it (`ceph_rbd_write_bytes`).
A metric that is off for one configuration still appears for the others: in a storage-class sweep over `nvme` and `ramdisk`, `monitoring.md` shows the `nvme` values and `n/a (ramdisk: no Ceph volume)` for the other configuration.

`environment.yml` records per storage class which Ceph metrics it supports (`ceph`), and per metric what it `needs` (`ceph_pool` or `ceph_volume`).
An experiment that lists such a metric in `observe.metrics` is refused when none of its storage classes can serve it.

### Reading them

* **This SUT** (`ceph_volume_*`) counts the SUT's own volume(s). A new image appears in the exporter after a short delay with its counter already including the earlier writes, and the query reports 0 until then, so a phase's increase is complete once the image is listed.
* **Other volumes** (`ceph_others_*`) are rates averaged over the phase, because volumes appear and disappear while a phase runs. Other pools on the same disks are not counted.
* **All clients** (`ceph_pool_*`) is the whole pool. It does not reconcile exactly with the sum of the volumes; compare volumes with volumes.
* The exporter's counters lag the I/O by about 1–2 minutes, which matters most for phases shorter than about 5 minutes.
* Across configurations of one experiment, pool and other-volume values take the maximum instead of the sum, because the configurations share the pool.

---

## Object Storage Metrics

A DBMS that keeps data in [object storage](DBMS.md#object-storage-of-a-dbms) (S3) reaches it over the network, so disk I/O shows at most its local cache; see [What Changes in a Measurement](Object-Storage.md#what-changes-in-a-measurement).
For connections whose SUT has a bucket, the summary and `monitoring.md` therefore show a table *Object Storage I/O* per component and phase, with network and disk side by side:

| Column | Source | What it counts |
|---|---|---|
| `Network Rx [MiB]`, `Network Tx [MiB]` | `total_network_rx`, `total_network_tx` (`-m`) | all traffic of the pods: object store, clients, loaders and other workers together |
| `Filesystem Read [MiB]`, `Filesystem Write [MiB]` | `total_fs_read`, `total_fs_write` (`-m`) | disk I/O of the pods, e.g. of a local cache |
| `S3 ...` | application metrics of the DBMS (`-ma`) | only the traffic with the object store, as the DBMS counts it |

Loader and benchmarker have such a table only when they use the bucket themselves (`'object_storage': {'jobs': True}`, e.g. the [S3 benchmark](Example-Hardware.md)).
As for CPU, a phase too short for a scrape shows `n/a` for the metrics of the pods (see [Short phases](#short-phases)), and network and disk metrics need a Prometheus that has them.
What a job pod transfers after its last scrape is lost: in a benchmarker or loader that runs for a minute, a large part of the traffic can be missing (see [Pods of a phase](#pods-of-a-phase)). The SUT is not affected, because its pod keeps running.

These DBMS have S3 metrics:

| DBMS | Metrics |
|---|---|
| ClickHouse | `clickhouse_s3_read`, `clickhouse_s3_write` MiB, `clickhouse_s3_read_requests`, `clickhouse_s3_write_requests`, `clickhouse_s3_cache_read` MiB read from the local cache of the S3 disk |
| StarRocks with its tables in the bucket (`StarRocksS3`, `StarRocksClusterS3`) | `starrocks_s3_read`, `starrocks_s3_write` MiB, `starrocks_s3_read_requests`, `starrocks_s3_objects_written` (the backend does not count its write requests), `starrocks_s3_cache_read` MiB read from the local cache |
| StarRocks that reads files in the bucket (ClickBench with `-xsrc parquet-s3`) | `starrocks_s3_files_read` MiB, `starrocks_s3_cache_read` MiB read from the local cache |

A metric says with `needs` in its definition that it is only of use with object storage, and is switched off for every other configuration:

| `needs` | Collected when |
|---|---|
| `object_storage` | the SUT has a bucket |
| `ceph_rgw` | the SUT has a bucket from a claim on Ceph, and Prometheus has the counters of the object gateways (names as of Ceph 19) |

The gateway metrics (`ceph_rgw_*`, table *Ceph Object Gateways* in `monitoring.md`) show the store side.
Ceph counts per gateway, not per bucket or user, so they are the load of all clients of all object stores of that Ceph cluster, **not the traffic of the SUT**.
They tell how busy the gateways were during a phase, and like the pool metrics they take the maximum across configurations, not the sum.

---

## Application Metrics

Application metrics are DBMS-internal statistics exposed by an exporter sidecar container running next to the DBMS.
They are enabled with `-ma` and require a compatible exporter image to be configured in the DBMS's `dockers` entry (see [DBMS.md](DBMS.md)).

Application metrics are scraped from the per-experiment Prometheus via the `service_monitoring_application` URL template, which points to the application Prometheus port (9090) of the exporter sidecar inside the cluster.
They are only collected for the SUT's loading and benchmarking phases, not for loader, benchmarker or data generator pods.

Bexhoma supports two collection patterns, chosen per DBMS in its `dockers` entry:

### Blackbox collection

The exporter is probed once per database, with the target passed as a query parameter.
This allows per-database metric breakdowns within a single DBMS instance (e.g. one database per tenant).
The DBMS sets `blackbox: True` and a `blackbox_target` template, in which `{database}` is replaced by each database name:

Used by: **PostgreSQL**, **PgDuckDB**

```python
'monitor': {
    'sut': {
        'metrics': 'postgresql',
        'blackbox': True,
        'blackbox_target': 'postgres@localhost:5432/{database}?sslmode=disable',
    },
},
```

### Standard collection

The exporter automatically exposes metrics for all databases in the instance via its default metrics endpoint.
No per-database probing is needed; `blackbox` is `False` or left out.

Used by: **MySQL**, **PGBouncer**, **TiDB**, **TiKV**, **Placement Driver**, **YugabyteDB**, **CockroachDB**, **Dragonfly**, **Redis**, **Cassandra**, **Aerospike**, **ClickHouse** (its own endpoint on port 9363, no exporter sidecar), **ScyllaDB** (its own endpoint on port 9180, no exporter sidecar), **Trino** (its own endpoint on port 8080, no exporter sidecar)

### Which pods are scraped

Every configuration has its own Prometheus for application metrics.
A DBMS with a `discovery_config` finds its pods by their labels.
The `discovery_config` in `cluster.config` selects them by `app`, `component` and `dbms`; bexhoma adds a rule for the labels `experiment` and `configuration` to every scrape job for its own pods, so SUTs of the same DBMS that run at the same time in one namespace are not mixed.

This needs the labels bexhoma gives to the pods it deploys.
A scrape job that does not ask for bexhoma's `app` label selects pods that something else deployed, for example the Helm chart of YugabyteDB.
It is left as it is, and the log says `scrape job ... selects pods not deployed by bexhoma, it is not limited to this experiment`.
Do not run experiments in parallel on such an installation.

### Named application metric sets

The `monitor` block in `cluster.config` defines named metric sets, one per DBMS family.
Each DBMS configuration in `dockers` references the relevant set by component (`monitor.sut.metrics`, `monitor.worker.metrics`, and so on).
`metrics` is the name of a set, or a list of names when a DBMS needs a common set and one of its own, for example `['starrocks', 'starrocks_shared_data']`:

| Metric set | Used by |
|---|---|
| `postgresql` | PostgreSQL, PgDuckDB, PGBouncer (SUT component) |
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
| `clickhouse` | ClickHouse and ClickHouseS3 (SUT), ClickHouseCluster and ClickHouseKeeper (coordinator and shards, summed) |
| `trino` | Trino (coordinator and workers, summed) |
| `starrocks` | StarRocks and StarRocksS3 (SUT), StarRocksCluster and StarRocksClusterS3 (frontend and workers, summed) |
| `doris` | Doris (SUT), DorisCluster (frontend and workers, summed) |
| `starrocks_shared_data` | StarRocksS3 and StarRocksClusterS3, in addition to `starrocks`: traffic with the bucket that holds the tables |
| `starrocks_external_files` | StarRocks, in addition to `starrocks`: traffic with a bucket whose files are only read |

Each named set follows the same metric schema as the hardware metrics (`type`, `active`, `metric`, `query`, `title`, optional `sparse`).
The `type` field must be `application` so bexhoma routes queries to `service_monitoring_application` rather than `service_monitoring`.

---

## Missing Metrics

Each value of a metric file is stored at its own second of the fetch window; a second for which Prometheus has no point is empty (NaN), e.g. while a container restarts.
When Prometheus returns no data at all for a query, dbmsbenchmarker does not fail: it logs `Metrics missing for <title> (<query>)` and stores an empty value for every second.
When the request itself fails (Prometheus unreachable, an HTTP error), it logs `Caught an error fetching <title> (<query>): <error>` and writes no file, so the test `All expected metrics present` reports it as well; such a gap is always unexpected, none of the reasons below excuses it, and the summary marks it `request failed`.
A metric marked `sparse` (see below) has a series only while its value is not 0, so Bexhoma reads its empty values as 0.
Bexhoma scans the metric-fetch logs (`bexhoma-metrics-*.log`) and the benchmarker pod logs for these lines and reports each gap once, even when both processes logged it.

Some gaps are expected, and no data is correct:

| Reason | When |
|---|---|
| `data pre-existing` | An optional component, the data generator, had nothing to do and exited before the first scrape |
| `series exists only while non-zero` | The metric is marked `sparse: True` in `cluster.config`: its series only exists while the value is non-zero (e.g. backends waiting on locks, or CPU throttling of a container without a CPU limit) |
| `phase shorter than scrape interval` | The fetch's window was too short for the scrapes the component needs (see [Short phases](#short-phases)), so no scrape may have landed inside it |

Some gaps need judgement, and no data is probably correct:

| Reason | When |
|---|---|
| `no activity seen, the pods were scraped` | The metric is marked `activity_dependent` in `cluster.config` (filesystem read and write: cAdvisor reports a device only after I/O on it), and the metric it names, CPU utilization, has data for the same connection and component. The pods were scraped, they just did no disk I/O. That is plausible for an in-memory DBMS on ephemeral storage (e.g. a short load into Dragonfly), and a reason to check the setup for a DBMS that stores its data on disk. When CPU utilization is missing too, the pods were not scraped and the gap stays unexpected |

The test `No monitoring metrics missing` fails only on unexpected gaps. When every remaining gap needs judgement it is a warning (`* TEST warning: Monitoring metrics missing (...)`, naming the metrics and components), and when every gap is expected it is recorded as skipped, with the reasons.
The report lists all gaps in `monitoring.md`'s Missing Metrics, with an `expected` and a `warning` column, and counts expected gaps, gaps that need judgement and unexpected gaps separately in `index.md`'s Health Summary (see [AgentReport](AgentReport.md)).

## Expected Metrics

A fetch that fails before it queries Prometheus (the dashboard pod is gone, the connection breaks, `metrics.py` ends with an exception) logs no `Metrics missing for` line, and a fetch that never runs logs nothing at all.
So every fetch writes down, when it is queued, the metric files it is going to produce: `bexhoma-metrics-expected.csv` in the result folder, one row per connection, component and metric, with the window and whether the files are fetched or copied from another connection (the loading metrics of a repetition are fetched once).
Metrics that are switched off (`active: False`, or a storage placeholder that cannot be resolved), application metrics of another component, and application metrics outside the loading and benchmarking phases of the SUT get no row, as DBMSBenchmarker writes no file for them.
The number of rows is stored in `queries.config` (`monitoring_expected_metrics`).

The test `All expected metrics present` checks each row against the result folder:

* A row is present when its file `query_<component>_metric_<metric>_<connection>.csv` exists, or, after `-rp` merged these files into `query_<component>_metric_<metric>.csv` and deleted them, when that file has a column for the connection.
* Only presence is checked, never values: a metric that is 0 or NaN over the whole window can be correct (e.g. the number of vacuums when none ran). Values are judged by `No monitoring metrics missing` (above) and the CPU test per component.
* A connection that loaded (not from a reused volume, not with loading switched off) must have rows for `loading` and `loader`, one with a benchmarker job that ran must have rows for `benchmarking` and `benchmarker`, when other connections of the same configuration have rows of that type. Otherwise it is listed as `not fetched`.

A failed test names the connection and component of each gap, and the summary prints the last lines of the fetch log (`bexhoma-metrics-<connection>-<component>.log`) when it is in the folder; with `-rp`, `report/metrics-check.csv` gives the status of every row.

The check reads only the result folder, never the dashboard pod (which may have deleted the results), so `bexhoma summary` gives the same tests on the folder of the run, on a folder cleaned by `-rp`, and on a published copy. It needs `queries.config`, `connections.config`, `bexhoma-metrics-expected.csv` and the metric files (at least the merged ones); the fetch logs are optional.
Results from before the list are skipped (`no expected-metrics list (older result)`). A folder whose `queries.config` records a list that is no longer there fails (`list missing`), so removing the list does not switch the test off.

---

## Timing Adjustments

Prometheus scrapes metrics at fixed intervals (typically every 15–60 seconds), so there is always some lag between when an event occurs and when the metric appears.
Two configuration keys in `cluster.config` adjust the interval; both default to 0:

| Key | Effect |
|---|---|
| `extend` | Widens each monitoring interval by this many seconds on both ends: `[t, t']` → `[t − extend, t' + extend]`. Only for clocks that are out of sync by a few seconds. Keep it well below the gap between phases (≤ 5 s): a wider window counts the neighbouring phase, e.g. its Max RAM. It does not make up for the scrape interval (see below). |
| `shift` | Shifts the entire interval forward: `[t, t']` → `[t + shift, t' + shift]`. Useful when container clocks are systematically ahead of the Prometheus clock. |

See [Config.md](Config.md) for how to set these values.

### Short phases

Prometheus scrapes the containers every `scrape_interval` seconds (`monitor.scrape_interval` in `cluster.config`, default 30, the cluster Prometheus' own interval; not `prometheus_interval`, which only sets bexhoma's own Prometheus).
A phase can only show what was scraped inside its window:

| Component | Shortest measurable window | Why |
|---|---|---|
| SUT, workers | 1.2 × scrape interval | their pod runs before the window, so one scrape inside it is enough |
| jobs: loader, data generator, benchmarker, selected by their own pods (`{pods}`) | 1.2 × scrape interval | their first value counts, so one scrape is enough |
| jobs with an old query (no `{pods}`) | 2 × scrape interval | a job pod starts inside the window, so its CPU total (`max - min`) needs two scrapes |

The window is the one each fetch queried, logged as `Interval length <N>s` in `bexhoma-metrics-<connection>-<component>.log`.
A connection whose window is shorter shows `n/a` instead of `CPU [CPUs]` in the summary and in the report, and is left out of the test `... contains no 0 or NaN in CPU [CPUs]`; the test is skipped when no connection of the component is measurable.
Gaps in such a fetch count as expected (`phase shorter than scrape interval`, see [Missing Metrics](#missing-metrics)).
`Max CPU` (a rate) and `Max RAM` (a gauge) keep their values; peaks between two scrapes are missed in any phase.

Even in a long phase a CPU total is only accurate to about one scrape interval: the counted span is shifted by up to one interval, and the CPU after a job pod's last scrape is never recorded.
Widening the window does not help (it counts the neighbouring phase), so `extend` stays a clock-skew knob.
Fetch logs without `Interval length` are evaluated without this rule.

---

## Monitoring Summary Tables

After each experiment, `show_summary()` prints one monitoring table per registered component (e.g. *Loading phase: SUT deployment*, *Execution phase: SUT deployment*).
Each row corresponds to one **benchmark job** and the `DBMS` column holds the job identifier:

```
<configuration>-<experiment_run>-<client>-<benchmark_run>
```

| Segment | Meaning | Example |
|---|---|---|
| `configuration` | Name of the SUT instance (`<docker>-<counter>`) | `PostgreSQL-1` |
| `experiment_run` | 1-based repetition index (set by `-ne`) | `1`, `2` |
| `client` | 1-based sequential client index within a run | `1`, `2` |
| `benchmark_run` | 1-based parallel benchmark job index within a client phase | `1` |

Example with two sequential clients and two experiment runs (`-ne 1,2`):

| DBMS | CPU [CPUs] | … |
|---|---|---|
| `PostgreSQL-1-1-1-1` | … | experiment_run=1, client=1, benchmark_run=1 |
| `PostgreSQL-1-1-2-1` | … | experiment_run=1, client=2, benchmark_run=1 |
| `PostgreSQL-1-2-1-1` | … | experiment_run=2, client=1, benchmark_run=1 |
| `PostgreSQL-1-2-2-1` | … | experiment_run=2, client=2, benchmark_run=1 |

### Loading phase tables

Loading phase metrics are fetched at the start of each benchmark job using the SUT's loading time window (`timeLoadingStart`–`timeLoadingEnd`).
This means:

- Every benchmark job produces one row in the loading phase table, even though the data was loaded only once.
- Rows that share the same loading window (e.g. all clients in the same experiment run) will show **identical values** — the SUT experienced the same load regardless of how many client sequences followed.
- The second experiment run re-deploys and re-loads the SUT, so its rows cover a different time window and may differ.

## Example Runs

[Example: Testing Collectors](Example-Collectors.md) runs Benchbase, TPC-H, YCSB and HammerDB with `-m`, `-ma` and `-mc` together and shows the monitoring tables, the missing-metric report and the application metrics of each run.
