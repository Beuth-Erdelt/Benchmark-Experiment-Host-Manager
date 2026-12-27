# Concept: Environment

## Overview

Before an experiment runs, it's useful to know what the target Kubernetes cluster actually looks like: which nodes exist, how much CPU/memory/storage each one has, how much of that other workloads have already reserved, which storage classes are available, what namespace-level resource quotas apply, and which hardware metrics can be monitored.

`bexhoma environment create` inspects the live cluster and writes this as `environment.yml` — a curated, read-only snapshot. It deliberately does not dump the raw Kubernetes API response, only the subset that matters for placing and sizing a benchmarking experiment:

* **`nodes`** — name, curated labels, capacity and allocatable resources, plus the current occupancy, cluster-wide (not just bexhoma's own pods):
  * `free` — allocatable minus the requests of all Pending and Running pods on the node.
  * `requested` — those requests summed.
  * `limits_pct` — their limits as a percentage of allocatable. Above 100 the node is overcommitted: a pod can be squeezed even when `free` leaves room.
  * `current_load` — only with `--current-load` (see below): what the node is actually doing.
* **`occupancy_source`** — where the occupancy came from: `prometheus`, `kubernetes_api` or `unavailable` (see below).
* **`excluded_nodes`** — nodes carrying a taint. Bexhoma's node placement (`-rnn`/`-rnl`/`-rnb`/`-rnp`, `-rct`/`-rgt`) is `nodeSelector`-only with no toleration mechanism, so a tainted node can't be scheduled onto anyway; it's still listed here so its absence from `nodes` is visible rather than silent.
* **`storage_classes`** — every Kubernetes `StorageClass` the cluster has. `usable` is true for the classes declared in the cluster config's `storage_classes` (see [Config](Config.md)), the only ones bexhoma accepts for `-rst`; an experiment's `resources.storage_class` must name one of them. The cluster may list others — legacy provisioners, classes meant for other workloads — which stay visible but are refused. A Ceph CSI class carries `ceph: {pool, kind}` (`kind` is `rbd` or `cephfs`) and, when Prometheus could be asked, `pool_metrics` and `volume_metrics`: whether the Ceph storage metrics (see [Monitoring](Monitoring.md#ceph-storage-metrics)) can be collected for a SUT volume on it.
* **`resource_limits`** — the largest node by CPU/memory (both static allocatable and free-right-now), plus any namespace `ResourceQuota`/`LimitRange` objects.
* **`monitoring`** — the cluster-wide hardware metrics from `cluster.config`'s `monitor.metrics` (see [Monitoring](Monitoring.md)), one entry per metric with its `title`, `kind` (`gauge`, `counter` or `ratio`), default `active` flag, and `required` (true for the four CPU/RAM metrics bexhoma's own summary and result checks read). `needs` (`ceph_pool` or `ceph_volume`) marks the Ceph storage metrics, which only a matching storage class can serve; `needs: ceph_rgw` marks those of the Ceph object gateways, which need a system with object storage and cannot be listed in an `experiment.yml` yet. `available` says whether the cluster's Prometheus holds every series the metric's query reads; it is left out, and `availability_checked` is `false`, when Prometheus could not be reached. `collector` says who serves these metrics when an experiment runs: `cluster_prometheus` (the Prometheus at `service_monitoring` answered, bexhoma uses it), `bexhoma_cadvisor` (it did not answer or none is configured, so bexhoma installs its own cAdvisor) or `unknown` (no dashboard pod to ask from). bexhoma's own cAdvisor reports container CPU, memory and filesystem I/O, but not network traffic, and it is not a node-exporter, DCGM or Ceph exporter; with `bexhoma_cadvisor`, every metric it cannot serve is `available: false`, and `unavailable_reason` names what is missing. `source_sha256` fingerprints the metric definitions: validation refuses a file whose fingerprint differs from the `cluster.config` it can see (see [Validation](#validation-against-clusterconfig)). Application metrics are not listed: they depend on a system's exporter, not on the cluster. These keys are what an experiment can switch individually: on or off with `-mm` on the command line, and on (as a list of the metrics the hypothesis relies on) with `observe.metrics` in an agent's `experiment.yml` (see [Monitoring](Monitoring.md)).

The values are a snapshot. `collected_at` records per section when it was taken (`nodes`, `occupancy`, `storage_classes`, `limits`, `monitoring`, `current_load`, and per part for `baseline`); `cluster.collected_at` is when the file was last written.

## Occupancy: Prometheus first, then the pod listing

Occupancy is read in this order:

1. **Prometheus** (kube-state-metrics), at `cluster.config`'s `service_monitoring` URL. Prometheus usually lives inside the cluster, so the queries run through `curl` in the bexhoma dashboard pod; the URL must be reachable from there (e.g. `http://prometheus.monitor.svc.cluster.local:9090/api/v1/`, not an external hostname). This needs no permission to list pods cluster-wide, and each pod is counted once even with redundant Prometheus or kube-state-metrics instances.
2. **Kubernetes API** — listing every pod cluster-wide. Used when no Prometheus is configured, no dashboard pod is running, Prometheus has no kube-state-metrics, or a query fails.
3. **Unavailable** — when the pod listing is forbidden too, which is common on a shared cluster. `environment.yml` is still written; every node's `free`, `requested` and `limits_pct` stay empty, with a warning printed.

The same Prometheus route checks metric availability for the `monitoring` section.

## Current load (optional)

`free` comes from requests: a node whose pods request little can still be busy. `--current-load` adds each node's `current_load` from node-exporter in the cluster's Prometheus, by the same route as the occupancy queries:

* `cpu_busy_pct` — CPU time not idle, averaged over all cores and the last `window` (5 minutes).
* `memory_used` — total minus available memory, in bytes.
* `collected_at`, `source` (`prometheus`), `window`.

It is a snapshot and changes between collection and a run; refresh it on its own right before deciding where to place an experiment (`--refresh current_load`). A node node-exporter does not report gets no entry, with a warning. Without Prometheus or a dashboard pod it is not collected.

## Refreshing selected sections

`--refresh` reads the existing file (the output path, or `-i`) and collects only the named sections again: `nodes`, `occupancy`, `storage_classes`, `limits`, `monitoring`, `current_load`, `baseline`, or `all`. Every other section is carried over unchanged, with its original `collected_at`. `nodes` and `occupancy` also refresh `limits`, which is derived from them. Per-node values of sections that are kept (occupancy, current load, hardware baseline) stay with their node by name; a new node has none.

`--refresh baseline` reruns the hardware baseline sweep with the `-xhw*` options; `--baseline-parts` limits it to some of its parts, and only those are replaced:

* `cpu_mem` — sysbench on every node.
* `fio` — fio on every node's ephemeral storage.
* `network` — the node-to-node test (needs `-xhwnet star` or `full`).
* `storage_fio` — fio on the classes named by `-xhwsc`; other classes keep their result.

A part that is rerun and yields no result for an entry loses the old one; it is listed in `hardware_baseline_status.missing`, while missing entries of parts not rerun stay listed.

A refresh is refused when the file shares no node with the cluster, or describes another namespace without `limits` being refreshed. The in-cluster agent refreshes `nodes,occupancy,storage_classes,limits,monitoring` of its `environment.yml` on every start (on the first start, of an `environment.yml` given with its inputs, if any), so a hardware baseline in it survives.

## Validation against cluster.config

`validate_experiment.py` (with `-cc`, default `cluster.config` when it exists) and the agent's validation compare `monitoring.source_sha256` with the metric definitions of `cluster.config`. When they differ, or the file has no fingerprint, the experiment is refused: `environment.yml is stale`. Refresh the `monitoring` section (`--refresh monitoring`) after changing `monitor.metrics`.

## Progress output

`bexhoma environment create` prints one line per step: the context and namespace, how many nodes are schedulable or excluded, which occupancy source was used (and the Prometheus URL and pod), the storage classes found, how many monitoring metrics have data, the collector, the current load when requested, the sections refreshed and kept, the hardware baseline sweep when requested, and the path written.

## Hardware baseline (optional)

Static specs don't tell you how fast a node's disk or network actually is. Passing `-xhw` additionally runs a short, cluster-mutating sweep — sysbench CPU/RAM, fio against each node's own container-local scratch space, and an optional sockperf (TCP) network test between nodes — and merges the results into `environment.yml` under each node's `hardware_baseline` key (network results go into a top-level `network_matrix`). It's off by default because, unlike the collectors above, it deploys and tears down real pods.

`-xhwsc` additionally sweeps fio against one or more extra StorageClasses, alongside the always-present ephemeral-storage fio round — useful for comparing e.g. `cephcsi` or `local-hdd` against a node's local scratch disk. Each named class gets a single throwaway PVC on one node, not one per node — a network-backed class isn't assumed to be node-local, so one measurement per class is enough. The result describes the class, so it lands under that class's `storage_classes` entry as `hardware_baseline: {measured_from: <node>, fio: {...}}`; `measured_from` names the node whose pod mounted the PVC, since its NIC and kernel still affect the numbers.

The sweep stops at its wall-clock cap (`-xhwt`, in minutes) and keeps whatever finished by then. `hardware_baseline_status` records whether that is everything: `complete` is `false` when any scheduled result is missing, and `missing` lists each one as a path into the file (`nodes.<node>.fio`, `storage_classes.<class>.fio`, `network_matrix.<origin>-><target>`). A warning is printed as well. A sweep over many nodes takes much longer than its round durations suggest, as bexhoma polls every node's configuration in turn; if the status is incomplete, rerun with a larger `-xhwt` or `-xhwnet none`.

## Usage

```
bexhoma environment create [-h] [-cx CONTEXT] [-o OUTPUT] [-xhw]
                            [-xhwd HARDWARE_BASELINE_DURATION]
                            [-xhwnet {none,star,full}]
                            [-xhwt HARDWARE_BASELINE_TIMEOUT]
                            [-xhwsc HARDWARE_BASELINE_STORAGE_CLASSES]
                            [--baseline-parts BASELINE_PARTS]
                            [--current-load] [--refresh REFRESH] [-i INPUT]
```

Write `environment.yml` for the current kubectl context, to the default path (`environment.yml` in the current directory):

```powershell
bexhoma environment create
```

Target a specific context and output path:

```powershell
bexhoma environment create -cx my-context -o config/my-cluster.yml
```

Include the hardware baseline sweep (30s per round instead of the default 15s):

```powershell
bexhoma environment create -xhw -xhwd 30
```

Skip the inter-node network test (sysbench/fio only, no sockperf):

```powershell
bexhoma environment create -xhw -xhwnet none
```

Also sweep fio against extra StorageClasses (each via its own throwaway PVC), alongside the always-present ephemeral-storage round:

```powershell
bexhoma environment create -xhw -xhwsc cephcsi,local-hdd
```

Recommended hardware baseline settings — skip the network test, 10s per round, capped at 40 minutes wall-clock:

```powershell
bexhoma environment create -xhw -xhwnet none -xhwd 10 -xhwt 40
```

Also record the current load of every node:

```powershell
bexhoma environment create --current-load
```

### Refresh examples

Refresh only the monitoring section after changing `monitor.metrics` in `cluster.config`, keeping everything else:

```powershell
bexhoma environment create --refresh monitoring
```

Refresh only the current load of an existing file right before deciding where to place an experiment:

```powershell
bexhoma environment create --refresh current_load
```

Refresh the occupancy (which also refreshes `limits`) of a file kept somewhere else:

```powershell
bexhoma environment create -o config/my-cluster.yml --refresh occupancy
```

Read one file and write the refreshed result to another, leaving the original untouched:

```powershell
bexhoma environment create -i config/my-cluster.yml -o config/my-cluster-now.yml --refresh nodes,occupancy
```

Refresh everything that does not deploy pods, keeping an existing hardware baseline:

```powershell
bexhoma environment create --refresh nodes,occupancy,storage_classes,limits,monitoring
```

Refresh every section, including a full hardware baseline sweep:

```powershell
bexhoma environment create --refresh all -xhwnet none -xhwd 10 -xhwt 40
```

Refresh nodes and occupancy, and rerun only the network part of the baseline:

```powershell
bexhoma environment create --refresh nodes,occupancy,baseline --baseline-parts network -xhwnet star
```

Rerun only sysbench and the ephemeral-storage fio on every node, keeping network and storage-class results:

```powershell
bexhoma environment create --refresh baseline --baseline-parts cpu_mem,fio -xhwd 10
```

After adding a StorageClass to `cluster.config`: refresh the class list and measure only the new class:

```powershell
bexhoma environment create --refresh storage_classes,baseline --baseline-parts storage_fio -xhwsc local-hdd
```

After a refresh of `monitoring` and `current_load`, `collected_at` shows which sections are new and which were kept (timestamps for illustration):

```yaml
collected_at:
  nodes: '2026-01-10T08:12:31.418204+00:00'
  occupancy: '2026-01-10T08:12:31.418204+00:00'
  storage_classes: '2026-01-10T08:12:31.418204+00:00'
  limits: '2026-01-10T08:12:31.418204+00:00'
  monitoring: '2026-01-12T14:03:05.902117+00:00'
  current_load: '2026-01-12T14:03:05.902117+00:00'
  baseline:
    cpu_mem: '2026-01-10T08:30:47.066531+00:00'
    fio: '2026-01-10T08:30:47.066531+00:00'
```

### Validation examples

Validate an experiment against the catalog, an `environment.yml` and the `cluster.config` in the current directory (the default when it exists):

```powershell
python validate_experiment.py experiment.yml -e environment.yml
```

Name the `cluster.config` explicitly:

```powershell
python validate_experiment.py experiment.yml -e environment.yml -cc config/cluster.config
```

Skip the staleness check, e.g. for an example `environment.yml` that was not generated from this `cluster.config`:

```powershell
python validate_experiment.py dev/catalog/experiment-ycsb.yml -e example-environment.yml -cc ""
```

A stale file is refused with a hint how to fix it:

```
environment.yml is stale: it was generated from other metric definitions than cluster.config has now; regenerate it with 'bexhoma environment create --refresh monitoring'
```

Full option reference:

```powershell
bexhoma environment create --help
```
