# Concept: Storage

A DBMS under test keeps its data on storage that lives as long as its pod, on a volume, or in a bucket of an object store.
This page explains how to choose between them, how long the data lives, when it is reused, and what the choice changes in a measurement.

## Where the Data Lives

| Storage | Request | The container restarts | Next repetition (`-nc`) | Next experiment |
|---|---|---|---|---|
| Ephemeral: the disk of the node | no `-rst` | lost | loads again | loads again |
| RAM disk: the memory of the node | `-rst ramdisk` | survives | loads again | loads again |
| Volume | `-rst <storage class>` | survives | reused | reused |
| Bucket, together with a volume | `-rst <storage class>` and a DBMS that uses object storage | survives | reused | reused |
| Bucket without a volume | no `-rst` and a DBMS that uses object storage | lost with the metadata, which is ephemeral | loads again | loads again |

* Ephemeral storage and the RAM disk belong to the pod: when the pod is replaced, the data is gone.
* `-rss` is the size. Without `-rst` it is requested as ephemeral storage and is its limit, too. For the RAM disk it is the upper limit, and the data counts against the memory limit of the container (`-lr`).
* A volume is a `PersistentVolumeClaim` (PVC) in Kubernetes.

## Volumes

### Requesting a Volume

```bash
bexhoma tpch -dbms PostgreSQL -sf 10 -rst shared -rss 50Gi run
```

* `-rst` names a storage class. It must be listed in `storage_classes` of the cluster context, see [Config](Config.md). `-rst ''` uses the default class of the cluster.
* `-rss` is the size of a new volume. An existing volume keeps its size.
* A list compares storage classes in one experiment: `-rst nvme,cephcsi,` starts one configuration per entry, each with a volume of its own. The empty last entry is ephemeral storage. The list is paired by position with those of `-rc`, `-lc`, `-rr` and `-lr`.

### How a Volume Is Found

A volume is found by its name, not by the experiment that created it.
The name consists of the DBMS (abbreviated), the storage class, the benchmark and its scale factor: `bexhoma-storage-pg-shared-tpch-10` holds the data of TPC-H with `-sf 10` for PostgreSQL on the class `shared`.

* In a list of storage classes or resources, the name also has the position in the list (`pg-1-nvme`, `pg-2-cephcsi`). An experiment without a list does not find these volumes.
* How the data was loaded is not part of the name: indexes, DDL parameters ([`-xddl`](DBMS.md#ddl-parameters--xddl)) and the number of workers are labels of the volume.
* Two experiments that run at the same time must not use the same volume.

`bexhoma status` lists the volumes, see [status](Tool.md#status).

### Reuse

If the volume exists and holds a finished load, bexhoma skips loading.
This applies to a later experiment as well as to repetition 2 and later of the same experiment (`-nc`).

* The loading times are copied from the volume. They are marked with `loading_inherited = True` and are not measurements of this repetition.
* The settings the data was loaded with are compared with the request. If they differ, the run uses the data as it is, and the test `Data parameters as requested` fails.
* `-rsr` deletes an existing volume before the first repetition: the experiment loads once.
* `-rsrp` deletes it before every repetition: each one loads and measures its own loading.
* Reused data is in the state the last experiment left it in. A benchmark that writes changes it, so use `-rsr` or `-rsrp` to start from fresh data, or a reset script ([`-ar`](DBMS.md#reset-scripts--ar)) between benchmark runs.

### Refusal

The experiment stops with a message instead of measuring wrong data if the volume

* holds a load that failed or did not finish,
* is on another storage class than requested,
* was loaded for another number of workers (`-nw`), unless the workers only keep a cache of a bucket.

`-rsr` removes the volume and loads again. See [Run Integrity](Malfunctions.md) for the checks of a run.

### Distributed DBMS

Each worker that stores data has a volume of its own, in addition to that of the SUT pod if it has one.
They are named by worker (`bxw-bx-w-ci-shared-tpch-10-0`, `-1`, ...), and are reused and removed together.
The storage class applies to all of them, and `-rss` is the size of each, not of the sum; some components keep the size of their template, see [Cluster SUTs](DBMS.md#cluster-suts-placement-sizing-and-scripts).

## Lifetime of the Data

A volume outlives the experiment (the source `garage` below is the exception): it stays, and takes space, until `-rsr` or you remove it.
Data on ephemeral storage or a RAM disk is gone with the pod of the SUT.

With persistent storage (`-rst`), the bucket and the volumes of a SUT are a pair: the metadata on the volume points to objects in the bucket, so neither is of use without the other.
In a `static` store the same holds for the prefix of the SUT instead of a bucket.
Whatever the source, a SUT sees a bucket and a prefix and writes only below it; the source only decides how both are created and removed.

| Event | Volume (`-rst`) | Volume and bucket (`-rst`) | Bucket without `-rst` |
|---|---|---|---|
| The SUT stops, at the end or between repetitions (`-nc`) | kept and reused | both are kept and reused | the bucket is removed after the pods of the SUT are gone |
| The SUT is kept running (`-ks yes`) | kept | both are kept | the bucket is kept with the SUT |
| `-rsr`, `-rsrp` | removed and created anew | both are removed and created anew | no effect |
| `bexhoma stop -e <code>` | kept | both are kept | the bucket is removed |
| Bexhoma was killed | kept; refused later if it was loading | both are kept; refused later if it was loading | the bucket is left over: run `bexhoma stop -e <code>` |
| Only one of the pair exists, or their ids differ | - | the experiment stops; `-rsr` removes what is left and starts anew | - |

* A store with the source `garage` is the exception: it lives as long as the experiment, and the volumes go with it even with `-rst`. See [Garage](Config.md#garage).
* `bexhoma status` lists the buckets of claims, and the prefixes in all `static` stores of the context, see [status](Tool.md#status).
* Bexhoma up to v0.14.4 wrote to the root of the bucket of a claim. A bucket that was kept from then is refused, because its data would not be found: load again with `-rsr`.
* To remove data that was kept with `-rst` without running an experiment, delete the volumes with `kubectl delete pvc`. With a bucket, delete both halves of the pair: the volumes, and the `ObjectBucketClaim` or the objects below the prefix.
* If the removal of a bucket fails, the summary has a failed test `Object storage removed`, which names what is left behind.

## Object Storage

Some DBMS keep their tables in object storage and use local storage only for metadata and a cache.
Bexhoma gives the SUT of such a DBMS a bucket the way it gives it a volume: it creates or finds the bucket, passes endpoint and keys to the pods, and removes the bucket again.
This section explains what to know before running such an experiment, and where to find the details.

| Question | Page |
|---|---|
| How do I declare a store? | [Object Stores](Config.md#object-stores) |
| How does a DBMS template use the bucket? | [Object storage of a DBMS](DBMS.md#object-storage-of-a-dbms) |
| Which metrics show the traffic? | [Object Storage Metrics](Monitoring.md#object-storage-metrics) |
| How fast is the store itself? | [S3 benchmark](Example-Hardware.md#s3) |
| Which DBMS can use it? | `ClickHouseS3` ([S3 Disk](Example-ClickHouse.md#s3-disk)), `StarRocksS3` ([Shared-Data](Example-StarRocks.md#shared-data)), `StarRocksClusterS3` ([Shared-Data Cluster](Example-StarRocks.md#shared-data-cluster)), `PgDuckDB`, `ClickHouse` and `StarRocks` in ClickBench with `-xsrc parquet-s3` ([PgDuckDB](DBMS.md#pgduckdb), [ClickHouse](DBMS.md#clickhouse), [StarRocks](DBMS.md#starrocks)); `Trino` ([Object Storage](Example-Trino.md#object-storage)) always does |

### Getting Started

1. Declare a store in `object_stores` of the cluster context, see [Object Stores](Config.md#object-stores). Without S3 in the cluster, a store with the source `garage` is enough to try it out.
1. For a `static` store, create the Kubernetes Secret with the keys. Keys never belong in `cluster.config`.
1. Run an experiment with a DBMS that uses object storage, e.g. `-dbms ClickHouseS3`. If several stores are declared, choose one with `-ros <name>`.

Before the first SUT that uses the store starts, bexhoma writes, reads, lists and deletes one object, and stops the experiment if that fails. The message names the step that failed.

### Requirements on a Store

Bexhoma works with any store that speaks S3, and relies on the core of the protocol only: `PUT`, `GET`, `HEAD`, `DELETE` (one object and many), `LIST` (version 2) and multipart uploads.
Templates have no settings for a certain provider.
A DBMS that needs more must say so in its section of [DBMS](DBMS.md).
One example is conditional writes (`If-None-Match`, `If-Match`), which not every store enforces.

The endpoint must be reachable from the pods of the cluster, not from the computer that runs bexhoma.

#### Ceph and other stores with bucket claims

* Source `claim`. The cluster must know the custom resource `ObjectBucketClaim` and have a StorageClass for buckets, as Rook provides for Ceph.
* The user of bexhoma needs the right to create, read, list and delete `objectbucketclaims` in the namespace, and to read ConfigMaps and Secrets there.
* The cluster creates a bucket and a pair of keys for each SUT. Endpoint and keys come from the claim, so nothing else has to be configured.
* The metrics `ceph_rgw_*` show how busy the object gateways are. They count all clients of the store, not only the SUT.

#### AWS and other stores with an existing bucket

* Source `static`. Create the bucket yourself, bexhoma never creates or deletes one. All SUTs share it, each with a prefix of its own.
* On AWS, set `region` to that of the bucket and `path_style` to `False`.
* The keys need the right to list the bucket, to read, write and delete objects below `prefix`, and to list and abort multipart uploads. On AWS these are `s3:ListBucket`, `s3:ListBucketMultipartUploads`, `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject` and `s3:AbortMultipartUpload`.
* Use a bucket without versioning. In a bucket with versioning, deleted objects are hidden, but still take space.
* A commercial provider may charge for requests and for traffic that leaves its region. A small cache or cold runs cause more of both.

The source `static` was tested with buckets on Ceph and Garage, not on AWS.

#### Garage

The source `garage` starts a small store for one experiment. It checks compatibility and is not for measuring performance, see [Garage](Config.md#garage).

### Adding a DBMS

Set `object_storage` in the docker entry of the DBMS and map the variables `BEXHOMA_S3_*` to its settings in the template, see [Object storage of a DBMS](DBMS.md#object-storage-of-a-dbms).

* The DBMS must write only below `BEXHOMA_S3_PREFIX`.
* Its keys must not reach a log, a configuration file on the volume or the catalog of the DBMS. After the first run, search the result folder for the keys.
* Try it with a `garage` store and with the store you want to measure, to find out whether it relies on more than the core of S3.

## What Changes in a Measurement

### A volume is part of the SUT

The storage class decides which hardware a volume is on, and with it a large part of loading and of every query that reads or writes the disk.

* **Local or network.** A volume on a local disk is as fast as the disk, and binds the pod to its node. A volume on a storage cluster such as Ceph is reached over the network, so the node of the SUT (`-rnn`) and its connection matter.
* **Redundancy.** A storage cluster usually writes several copies, a local disk one. A comparison of storage classes then compares the redundancy, too.
* **Other users.** Volumes of one pool share its disks. Repeat runs (`-nc`), and on Ceph look at the load of the pool, see [Ceph Storage Metrics](Monitoring.md#ceph-storage-metrics).
* **Ephemeral storage** is on the disk of the node, which it shares with all pods there. **A RAM disk** takes the disk out of the measurement.
* **Measure the class.** `bexhoma hardware -xht fio` shows what a storage class delivers, see [Fio](Example-Hardware.md#fio).

### An object store is part of the SUT

The time of a query includes requests to the store, so its hardware and its load are part of what is measured.
Unlike the pods of the SUT, the store is not under the control of bexhoma: `-rc`, `-rr` and `-rnn` do not apply to it.

* **Other clients.** A store is usually shared with other users. Repeat runs (`-nc`), and on Ceph look at the load of the gateways.
* **Different hardware.** A store may use other disks and another redundancy than the volumes. A comparison of a DBMS on local storage with one on object storage then compares the storage hardware, too. Choose a storage class similar to the store, or name the difference.
* **Network.** Data comes over the network, so the node of the SUT (`-rnn`) and its connection to the store matter.
* **Measure the store.** `bexhoma hardware -xht s3` shows what the store delivers, and fio (`-xht fio`) the same for a storage class, see [Hardware](Example-Hardware.md).

The summary records store, endpoint and region of each SUT, and the number and size of its objects after loading (section `Object Storage`).
It does not know the hardware behind the endpoint: when you publish results, describe it, including disks and redundancy.

### The cache of a bucket decides what is read

`ClickHouseS3` and `StarRocksS3` keep a cache of the bucket on local storage, `Trino` does so on request.
`StarRocksClusterS3` behaves as `StarRocksS3`, with a cache on each compute node.
A query is *cold* if it reads from the bucket, and *hot* if it finds its data in the cache.
In this documentation, a cold run is the first run after a restart of the SUT, with an empty cache.

| | `ClickHouseS3` | `StarRocksS3` | `Trino` |
|---|---|---|---|
| Cache is emptied | at every start | at every start | at every start |
| Loading fills the cache | no | yes | no |
| First run after loading | cold | hot, as far as the tables fit into the cache | cold |
| Cold run | first run after a start | first run after a restart: second repetition with `-nc 2` and `-rst` | first run after a start |
| Hot run | repeated query (`-xqr 2`) or later round | repeated query (`-xqr 2`) or later round | with a cache: repeated query (`-xqr 2`) or later round |
| Size of the cache | `BEXHOMA_S3_CACHE_SIZE`, default 10 GiB | `BEXHOMA_S3_CACHE_SIZE`, default 10 GiB | `BEXHOMA_S3_CACHE_SIZE`, default `0` |
| Without cache (`0`) | every query reads from the bucket | every query reads from the bucket, except for what is in the page cache in memory | every query reads the tables from the bucket |

* Only the first query of a cold run is certain to find an empty cache. Later queries may read what earlier ones brought into it.
* The size of the cache is a factor of the experiment: compare it with the size of the data. It is set with `--set`, one experiment per value; see the examples for [ClickHouse](Example-ClickHouse.md#cache-size), [StarRocks](Example-StarRocks.md#cache-size) and [Trino](Example-Trino.md#cache).
* The cache is on the volume of the SUT, or on the disk of its node without `-rst` (Trino: always on the disk of the node). The storage class therefore also decides how fast a hot run is, and `-rss` must leave room for the cache.
* Caches in memory are not affected by the size of this cache, and also help a repeated query.

### Object storage needs other metrics

Disk I/O of the SUT shows only cache and metadata.
Use `-m` for the network traffic and `-ma` for the S3 counters of the DBMS. The summary shows them side by side in the table *Object Storage I/O*, see [Object Storage Metrics](Monitoring.md#object-storage-metrics).
