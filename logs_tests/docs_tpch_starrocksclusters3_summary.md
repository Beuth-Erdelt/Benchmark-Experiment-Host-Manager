## Show Summary

### Workload
TPC-H Queries SF=3
* Type: tpch
* Duration: 2519s 
* Code: 1798624015
* This includes the reading queries of TPC-H.
* This experiment compares run time and resource consumption of TPC-H queries in different DBMS.
  * TPC-H (SF=3) data is loaded and benchmark is executed.
  * Query ordering is Q1 - Q22.
  * All instances use the same query parameters.
  * Timeout per query is 1800.
  * Data transfer volume per query is also measured.
  * Load durability is relaxed (-xld; restored after the load).
  * Experiment uses bexhoma version 0.15.0.
  * System metrics are monitored by a cluster-wide installation for the SUT.
  * Application metrics are monitored by sidecar containers.
  * Experiment is limited to DBMS ['StarRocksCluster', 'StarRocksClusterS3'].
  * Import is handled by 8 processes (pods).
  * Loading is fixed to cl-worker38.
  * Benchmarking is fixed to cl-worker38.
  * SUT is fixed to cl-worker36.
  * Workers are fixed to cl-worker36, cl-worker37, cl-worker29.
  * Each query is repeated 2 times.
  * Database is persisted to disk of type nvme and size 50Gi. Persistent storage is removed at experiment start.
  * Loading is tested with [1] threads, split into [8] pods.
  * Benchmarking is tested with [1] threads, split into [1] pods.
  * Benchmarking is run as [1] times the number of benchmarking pods.
  * Experiment is run 2 times.
  * Maximum DBMS per experiment is 1.
  * Experiment is stopped and removed from the cluster at the first failed test (-ff).
  * Loading of a configuration is aborted when its SUT and loading pods stay idle (below 0.05 CPUs) for 15 minutes.
  * Distributed DBMS uses 3 worker nodes, 0 replicas and 0 shards per node.
  * SUT requests 16 CPU and 64Gi RAM. CPU limit is 16. RAM limit is 64Gi.
  * Object store is ceph.

### Connections
* starrockscluster-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:751848
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476179
    * datadisk:1
    * volume_size:9.8G
    * volume_used:840K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476179
    * datadisk:2940
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * worker 1
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:2941
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * worker 2
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752045
    * datadisk:2941
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-223
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3
* starrockscluster-1-2-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750831
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475155
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.7M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475155
    * datadisk:2942
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:750831
    * datadisk:2942
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664859
    * datadisk:2943
    * volume_size:49G
    * volume_used:2.9G
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-1-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:752364
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476182
    * datadisk:1
    * volume_size:9.8G
    * volume_used:980K
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:476182
    * datadisk:329
    * volume_size:49G
    * volume_used:329M
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:752364
    * datadisk:337
    * volume_size:49G
    * volume_used:337M
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:665882
    * datadisk:370
    * volume_size:49G
    * volume_used:370M
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3
* starrocksclusters3-1-2-1-1-1 uses docker image starrocks/fe-ubuntu:4.1.8
  * RAM:2164173156352
  * CPU:INTEL(R) XEON(R) PLATINUM 8570
  * Cores:224
  * host:6.8.0-147-generic
  * node:cl-worker36
  * disk:750832
  * datadisk:1
  * volume_size:974M
  * volume_used:24K
  * cpu_list:0-223
  * requests_cpu:16
  * requests_memory:64Gi
  * limits_cpu:16
  * limits_memory:64Gi
  * fe 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475158
    * datadisk:2
    * volume_size:9.8G
    * volume_used:1.9M
    * cpu_list:0-127
  * worker 0
    * RAM:1081853997056
    * CPU:Intel(R) Xeon(R) Gold 6438Y+
    * Cores:128
    * host:6.8.0-137-generic
    * node:cl-worker37
    * disk:475158
    * datadisk:45
    * volume_size:49G
    * volume_used:45M
    * cpu_list:0-127
  * worker 1
    * RAM:2164173156352
    * CPU:INTEL(R) XEON(R) PLATINUM 8570
    * Cores:224
    * host:6.8.0-147-generic
    * node:cl-worker36
    * disk:750826
    * datadisk:45
    * volume_size:49G
    * volume_used:45M
    * cpu_list:0-223
  * worker 2
    * RAM:1081742733312
    * CPU:AMD EPYC 7502 32-Core Processor
    * Cores:128
    * host:6.8.0-146-generic
    * node:cl-worker29
    * disk:664859
    * datadisk:45
    * volume_size:49G
    * volume_used:45M
    * cpu_list:0-127
  * resources_total: 49.25 CPU, 196.5 GiB RAM requested in 5 pods
    * fe: 1 x, 1.0 CPU, 4.0 GiB RAM
    * worker: 3 x, 48.0 CPU, 192.0 GiB RAM
    * sut: 1 x, 0.25 CPU, 0.5 GiB RAM
  * load_durability: relaxed
  * eval_parameters
    * code:1798624015
    * BEXHOMA_WORKERS:3

### Object Storage
* StarRocksClusterS3-1-1
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-1d539b7c-499c-4f55-ab7d-f151a2cbaf1c
  * prefix: data
  * pair: 0dbccb74a4b14fb8
  * reused: False
  * after loading: 288 objects, 947900378 bytes
* StarRocksClusterS3-1-2
  * store: ceph
  * source: claim
  * endpoint: rook-ceph-rgw-object-store.rook-ceph.svc:80
  * region: us-east-1
  * path_style: True
  * bucket: bexhoma-1d539b7c-499c-4f55-ab7d-f151a2cbaf1c
  * prefix: data
  * pair: 0dbccb74a4b14fb8
  * reused: True
  * after loading: 375 objects, 948750367 bytes

### Inherited Loading
* loading skipped, loading times copied from an earlier repetition: StarRocksCluster-1-2, StarRocksClusterS3-1-2

### Data Parameters of Reused Volumes
* StarRocksCluster-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* StarRocksCluster-1: loading values of the volume: script=Schema, indexing=Checks
* StarRocksClusterS3-1: DDL values of the volume: table_type=duplicate, sort_orders=key, sort_lineitem=key, partition_orders=none, partition_lineitem=none, buckets=auto, compression=lz4, replication_num=default, colocate_orders=off, colocate_part=off, bloom_lineitem=off, bloom_orders=off, bloom_partsupp=off
* StarRocksClusterS3-1: loading values of the volume: script=Schema, indexing=Checks

### Ingestion
* StarRocksCluster-1: 50 of 50 units ok
* StarRocksClusterS3-1: 50 of 50 units ok

### SUT Container Restarts
* bexhoma-sut-starrockscluster-1-1798624015-848d767f86-7lwq4: 0
* bx-fe-src-nvme-tpch-3-0: 0
* bx-w-src-nvme-tpch-3-0: 0
* bx-w-src-nvme-tpch-3-1: 0
* bx-w-src-nvme-tpch-3-2: 0
* bexhoma-sut-starrockscluster-1-1798624015-65cf5f6b6f-tskzs: 0
* bexhoma-sut-starrocksclusters3-1-1798624015-7d6b8fbffb-4dhk6: 0
* bx-fe-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-0: 0
* bx-w-sc3-nvme-ceph-tpch-3-1: 0
* bx-w-sc3-nvme-ceph-tpch-3-2: 0
* bexhoma-sut-starrocksclusters3-1-1798624015-769f6cfbd-fqkt5: 0

### Workflow

#### Actual

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 2 Client 1: tpch (1 pods)

#### Planned

* DBMS StarRocksCluster-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksCluster-1 - Experiment 2 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 1 Client 1: tpch (1 pods)
* DBMS StarRocksClusterS3-1 - Experiment 2 Client 1: tpch (1 pods)

### Loading

#### Per Run

| DBMS                   |   experiment_run |   SF |   time_load |   time_preload |   time_generate |   time_ingest |   time_postload |   loading_pods |   threads | tenant_id   | type_tenants   |   num_tenants | vol_tenants   |   Throughput [SF/h] | loading_inherited   |
|:-----------------------|-----------------:|-----:|------------:|---------------:|----------------:|--------------:|----------------:|---------------:|----------:|:------------|:---------------|--------------:|:--------------|--------------------:|:--------------------|
| StarRocksCluster-1-1   |                1 |    3 |       99.00 |          13.00 |           32.00 |         14.00 |           40.00 |              8 |         0 |             | None           |             0 | False         |              109.09 | False               |
| StarRocksCluster-1-2   |                2 |    3 |       99.00 |          13.00 |           32.00 |         14.00 |           40.00 |              8 |         0 |             | None           |             0 | False         |              109.09 | True                |
| StarRocksClusterS3-1-1 |                1 |    3 |       81.00 |          25.00 |           19.00 |         18.00 |           19.00 |              8 |         0 |             | None           |             0 | False         |              133.33 | False               |
| StarRocksClusterS3-1-2 |                2 |    3 |       81.00 |          25.00 |           19.00 |         18.00 |           19.00 |              8 |         0 |             | None           |             0 | False         |              133.33 | True                |

### Benchmarking

#### Phase Factors

| phase                    | configuration        |   experiment_run | sut_parameters_BEXHOMA_WORKER_LIST                                                                                                                                | sut_parameters_BEXHOMA_WORKER_LIST_SPACE                                                                                                                          | sut_parameters_BEXHOMA_WORKER_NAME   | sut_parameters_BEXHOMA_WORKER_SERVICE   | sut_parameters_BEXHOMA_WORKER_FIRST                   | sut_parameters_STATEFULSET_NAME   | sut_parameters_BEXHOMA_STORE_NAME   | sut_parameters_BEXHOMA_STORE_SERVICE   | sut_parameters_BEXHOMA_STORE_FIRST                            | sut_parameters_BEXHOMA_STORE_LIST                                                                                                                                                         | sut_parameters_BEXHOMA_FE_LIST                          | sut_parameters_BEXHOMA_FE_LIST_SPACE                    | sut_parameters_BEXHOMA_FE_NAME   | sut_parameters_BEXHOMA_FE_SERVICE   | sut_storage_storageConfiguration   | sut_parameters_BEXHOMA_S3_ENDPOINT                 | sut_parameters_BEXHOMA_S3_REGION   | sut_parameters_BEXHOMA_S3_PATH_STYLE   | sut_parameters_BEXHOMA_S3_TLS_VERIFY   |
|:-------------------------|:---------------------|-----------------:|:------------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-------------------------------------|:----------------------------------------|:------------------------------------------------------|:----------------------------------|:------------------------------------|:---------------------------------------|:--------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:--------------------------------------------------------|:--------------------------------------------------------|:---------------------------------|:------------------------------------|:-----------------------------------|:---------------------------------------------------|:-----------------------------------|:---------------------------------------|:---------------------------------------|
| starrockscluster-1-1-1   | StarRocksCluster-1   |                1 | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3                 | bx-w-src-nvme-tpch-3                    | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3           | bx-w-src-nvme-tpch-3              | bx-store-src-nvme-tpch-3            | bx-store-src-nvme-tpch-3               | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3           | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-1.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-2.bx-store-src-nvme-tpch-3                               | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3            | bx-fe-src-nvme-tpch-3               | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrockscluster-1-2-1   | StarRocksCluster-1   |                2 | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3,bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-1.bx-w-src-nvme-tpch-3 bx-w-src-nvme-tpch-3-2.bx-w-src-nvme-tpch-3                               | bx-w-src-nvme-tpch-3                 | bx-w-src-nvme-tpch-3                    | bx-w-src-nvme-tpch-3-0.bx-w-src-nvme-tpch-3           | bx-w-src-nvme-tpch-3              | bx-store-src-nvme-tpch-3            | bx-store-src-nvme-tpch-3               | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3           | bx-store-src-nvme-tpch-3-0.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-1.bx-store-src-nvme-tpch-3,bx-store-src-nvme-tpch-3-2.bx-store-src-nvme-tpch-3                               | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3-0.bx-fe-src-nvme-tpch-3           | bx-fe-src-nvme-tpch-3            | bx-fe-src-nvme-tpch-3               | starrockscluster                   | nan                                                | nan                                | nan                                    | nan                                    |
| starrocksclusters3-1-1-1 | StarRocksClusterS3-1 |                1 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3            | bx-w-sc3-nvme-ceph-tpch-3               | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3         | bx-store-sc3-nvme-ceph-tpch-3       | bx-store-sc3-nvme-ceph-tpch-3          | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3 | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-1.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-2.bx-store-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3       | bx-fe-sc3-nvme-ceph-tpch-3          | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |
| starrocksclusters3-1-2-1 | StarRocksClusterS3-1 |                2 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3,bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-1.bx-w-sc3-nvme-ceph-tpch-3 bx-w-sc3-nvme-ceph-tpch-3-2.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3            | bx-w-sc3-nvme-ceph-tpch-3               | bx-w-sc3-nvme-ceph-tpch-3-0.bx-w-sc3-nvme-ceph-tpch-3 | bx-w-sc3-nvme-ceph-tpch-3         | bx-store-sc3-nvme-ceph-tpch-3       | bx-store-sc3-nvme-ceph-tpch-3          | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3 | bx-store-sc3-nvme-ceph-tpch-3-0.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-1.bx-store-sc3-nvme-ceph-tpch-3,bx-store-sc3-nvme-ceph-tpch-3-2.bx-store-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3-0.bx-fe-sc3-nvme-ceph-tpch-3 | bx-fe-sc3-nvme-ceph-tpch-3       | bx-fe-sc3-nvme-ceph-tpch-3          | starrocksclusters3                 | http://rook-ceph-rgw-object-store.rook-ceph.svc:80 | us-east-1                          | true                                   | true                                   |

One row per phase, with only the setup that differs between phases; everything else is the same for all phases. Columns are named as in the connection parameters: `pods` is the number of benchmarker pods of the phase, `host_requests_*`/`host_limits_*` are the SUT's resources, `arg_*` its DBMS arguments.

#### Per Connection

| connection                   | phase                    | job                        |   experiment_run |   client |   benchmark_run |   child |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-----------------------------|:-------------------------|:---------------------------|-----------------:|---------:|----------------:|--------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1-1-1   | starrockscluster-1-1-1   | starrockscluster-1-1-1-1   |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57348.82 |          29700.00 |          -1 |
| starrockscluster-1-2-1-1-1   | starrockscluster-1-2-1   | starrockscluster-1-2-1-1   |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         18 |            0.23 |            49952.78 |          26400.00 |          -1 |
| starrocksclusters3-1-1-1-1-1 | starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1-1 |                1 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57726.78 |          29700.00 |          -1 |
| starrocksclusters3-1-2-1-1-1 | starrocksclusters3-1-2-1 | starrocksclusters3-1-2-1-1 |                2 |        1 |               1 |       1 | 3.00 |               22 |                  44 |         23 |            0.26 |            45046.56 |          20660.87 |          -1 |

#### Per Phase

| DBMS                     | phase                    |   experiment_run |   client |   benchmark_run |   pod_count |   SF |   num_of_queries |   num_of_executions |   time [s] |   Geo Times [s] |   Power@Size [~Q/h] |   Throughput@Size |   tenant_id |
|:-------------------------|:-------------------------|-----------------:|---------:|----------------:|------------:|-----:|-----------------:|--------------------:|-----------:|----------------:|--------------------:|------------------:|------------:|
| starrockscluster-1-1-1   | starrockscluster-1-1-1   |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57348.82 |          29700.00 |          -1 |
| starrockscluster-1-2-1   | starrockscluster-1-2-1   |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         18 |            0.23 |            49952.78 |          26400.00 |          -1 |
| starrocksclusters3-1-1-1 | starrocksclusters3-1-1-1 |                1 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         16 |            0.20 |            57726.78 |          29700.00 |          -1 |
| starrocksclusters3-1-2-1 | starrocksclusters3-1-2-1 |                2 |        1 |               1 |           1 | 3.00 |               22 |                  44 |         23 |            0.26 |            45046.56 |          20660.87 |          -1 |

#### Query Completion per Phase

| phase                    |   pods | Pricing Summary Report (TPC-H Q1)   | Minimum Cost Supplier Query (TPC-H Q2)   | Shipping Priority (TPC-H Q3)   | Order Priority Checking Query (TPC-H Q4)   | Local Supplier Volume (TPC-H Q5)   | Forecasting Revenue Change (TPC-H Q6)   | Volume Shipping Query (TPC-H Q7)   | National Market Share (TPC-H Q8)   | Product Type Profit Measure (TPC-H Q9)   | Returned Item Reporting Query (TPC-H Q10)   | Important Stock Identification (TPC-H Q11)   | Shipping Modes and Order Priority (TPC-H Q12)   | Customer Distribution (TPC-H Q13)   | Promotion Effect Query (TPC-H Q14)   | Top Supplier Query (TPC-H Q15)   | Parts/Supplier Relationship (TPC-H Q16)   | Small-Quantity-Order Revenue (TPC-H Q17)   | Large Volume Customer (TPC-H Q18)   | Discounted Revenue (TPC-H Q19)   | Potential Part Promotion (TPC-H Q20)   | Suppliers Who Kept Orders Waiting Query (TPC-H Q21)   | Global Sales Opportunity Query (TPC-H Q22)   | complete   |
|:-------------------------|-------:|:------------------------------------|:-----------------------------------------|:-------------------------------|:-------------------------------------------|:-----------------------------------|:----------------------------------------|:-----------------------------------|:-----------------------------------|:-----------------------------------------|:--------------------------------------------|:---------------------------------------------|:------------------------------------------------|:------------------------------------|:-------------------------------------|:---------------------------------|:------------------------------------------|:-------------------------------------------|:------------------------------------|:---------------------------------|:---------------------------------------|:------------------------------------------------------|:---------------------------------------------|:-----------|
| starrockscluster-1-1-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrockscluster-1-2-1   |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrocksclusters3-1-1-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |
| starrocksclusters3-1-2-1 |      1 | 1/1                                 | 1/1                                      | 1/1                            | 1/1                                        | 1/1                                | 1/1                                     | 1/1                                | 1/1                                | 1/1                                      | 1/1                                         | 1/1                                          | 1/1                                             | 1/1                                 | 1/1                                  | 1/1                              | 1/1                                       | 1/1                                        | 1/1                                 | 1/1                              | 1/1                                    | 1/1                                                   | 1/1                                          | yes        |

Pods that completed each query, out of the pods the phase ran (`completed/pods`). Counted per phase, so a failure in one phase does not change another phase's row. `complete` = every pod completed every active query.

### Latency of Timer Execution [ms]
| Queries                                             |   starrockscluster-1-1-1-1-1 |   starrockscluster-1-2-1-1-1 |   starrocksclusters3-1-1-1-1-1 |   starrocksclusters3-1-2-1-1-1 |
|:----------------------------------------------------|-----------------------------:|-----------------------------:|-------------------------------:|-------------------------------:|
| Pricing Summary Report (TPC-H Q1)                   |                       382.95 |                       477.75 |                         382.90 |                        1519.73 |
| Minimum Cost Supplier Query (TPC-H Q2)              |                       225.17 |                       308.44 |                         319.48 |                        1136.29 |
| Shipping Priority (TPC-H Q3)                        |                       240.13 |                       340.06 |                         238.56 |                        1044.18 |
| Order Priority Checking Query (TPC-H Q4)            |                       158.82 |                       197.38 |                         142.92 |                         608.76 |
| Local Supplier Volume (TPC-H Q5)                    |                       272.73 |                       329.56 |                         210.50 |                         248.95 |
| Forecasting Revenue Change (TPC-H Q6)               |                       133.10 |                       143.66 |                          89.93 |                          86.31 |
| Volume Shipping Query (TPC-H Q7)                    |                       252.05 |                       285.64 |                         195.53 |                         247.07 |
| National Market Share (TPC-H Q8)                    |                       270.45 |                       317.85 |                         225.17 |                         263.40 |
| Product Type Profit Measure (TPC-H Q9)              |                       284.76 |                       332.28 |                         264.64 |                         314.25 |
| Returned Item Reporting Query (TPC-H Q10)           |                       192.41 |                       209.03 |                         242.87 |                         178.04 |
| Important Stock Identification (TPC-H Q11)          |                       124.14 |                       147.32 |                         141.30 |                         132.75 |
| Shipping Modes and Order Priority (TPC-H Q12)       |                       142.88 |                       146.15 |                         134.86 |                         126.49 |
| Customer Distribution (TPC-H Q13)                   |                       218.12 |                       260.31 |                         238.17 |                         276.12 |
| Promotion Effect Query (TPC-H Q14)                  |                        97.53 |                       130.67 |                         155.41 |                          90.22 |
| Top Supplier Query (TPC-H Q15)                      |                       148.97 |                       161.18 |                         123.83 |                         151.60 |
| Parts/Supplier Relationship (TPC-H Q16)             |                       193.05 |                       181.63 |                         238.83 |                         175.72 |
| Small-Quantity-Order Revenue (TPC-H Q17)            |                       123.91 |                       134.24 |                         128.49 |                         126.53 |
| Large Volume Customer (TPC-H Q18)                   |                       202.34 |                       206.80 |                         229.24 |                         211.73 |
| Discounted Revenue (TPC-H Q19)                      |                       168.51 |                       187.49 |                         127.56 |                         127.04 |
| Potential Part Promotion (TPC-H Q20)                |                       165.56 |                       180.01 |                         160.69 |                         200.79 |
| Suppliers Who Kept Orders Waiting Query (TPC-H Q21) |                       263.40 |                       301.97 |                         309.93 |                         277.95 |
| Global Sales Opportunity Query (TPC-H Q22)          |                       125.21 |                       129.97 |                         110.78 |                         124.52 |

### Errors (failed queries)

No errors

### Warnings (result mismatch)

No warnings

### Monitoring

### Loading phase: component fe

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |        17.71 |      0.11 |           0.74 |                  0.74 |
| starrocksclusters3-1-1-1-1 |        17.37 |      0.13 |           0.85 |                  0.86 |

### Loading phase: component worker

| DBMS                       |   CPU [CPUs] |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|-------------:|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   |       156.39 |      2.76 |           3.48 |                  8.35 |
| starrocksclusters3-1-1-1-1 |        98.46 |      2.10 |           3.85 |                  6.95 |

### Benchmarking phase: component fe

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      0.03 |           0.78 |                  0.78 |
| starrockscluster-1-2-1-1   | n/a          |      0.30 |           0.81 |                  0.81 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.10 |           0.90 |                  0.90 |
| starrocksclusters3-1-2-1-1 | n/a          |      0.12 |           0.93 |                  0.94 |

### Benchmarking phase: component worker

| DBMS                       | CPU [CPUs]   |   Max CPU |   Max RAM [Gb] |   Max RAM Cached [Gb] |
|:---------------------------|:-------------|----------:|---------------:|----------------------:|
| starrockscluster-1-1-1-1   | n/a          |      1.01 |           3.20 |                 10.24 |
| starrockscluster-1-2-1-1   | n/a          |      0.05 |           0.87 |                  2.38 |
| starrocksclusters3-1-1-1-1 | n/a          |      0.06 |           1.29 |                  3.78 |
| starrocksclusters3-1-2-1-1 | n/a          |      0.08 |           0.95 |                  2.46 |

### Object Storage I/O: Loading phase: component fe

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|
| starrocksclusters3-1-1-1-1 |               0.54 |               1.40 |                    0.00 |                     0.92 |

### Object Storage I/O: Loading phase: component worker

| DBMS                       |   Network Rx [MiB] |   Network Tx [MiB] |   Filesystem Read [MiB] |   Filesystem Write [MiB] |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|-------------------:|-------------------:|------------------------:|-------------------------:|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 |            5406.36 |            3156.10 |                    0.00 |                     0.00 |                                    0.03 |            0.03 |           904.01 |                      42.00 |                       268.00 |

### Object Storage I/O: Benchmarking phase: component fe

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |
| starrocksclusters3-1-2-1-1 | n/a                | n/a                | n/a                     | n/a                      |

### Object Storage I/O: Benchmarking phase: component worker

| DBMS                       | Network Rx [MiB]   | Network Tx [MiB]   | Filesystem Read [MiB]   | Filesystem Write [MiB]   |   Read from the Local Cache of S3 [MiB] |   S3 Read [MiB] |   S3 Write [MiB] |   S3 Read Requests [count] |   S3 Objects Written [count] |
|:---------------------------|:-------------------|:-------------------|:------------------------|:-------------------------|----------------------------------------:|----------------:|-----------------:|---------------------------:|-----------------------------:|
| starrocksclusters3-1-1-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                  124.53 |            0.07 |             0.00 |                       2.00 |                         0.00 |
| starrocksclusters3-1-2-1-1 | n/a                | n/a                | n/a                     | n/a                      |                                   58.58 |          327.29 |             0.07 |                     380.00 |                         8.00 |

### Application Metrics

#### Loading phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.07 |                     0.00 |                                230.00 |                 0.25 |                0.00 |
| starrocksclusters3-1-1-1-1 |                  0.14 |                     0.00 |                                341.00 |                 0.02 |                0.00 |

#### Benchmarking phase: component worker

| DBMS                       |   Queries [queries/s] |   Failed Queries [count] |   Query Latency, 99th Percentile [ms] |   Rows Read [rows/s] |   Data Read [MiB/s] |
|:---------------------------|----------------------:|-------------------------:|--------------------------------------:|---------------------:|--------------------:|
| starrockscluster-1-1-1-1   |                  0.09 |                     0.00 |                                354.00 |           1265378.18 |               11.61 |
| starrockscluster-1-2-1-1   |                  0.02 |                     0.00 |                                 41.00 |            963632.89 |               21.33 |
| starrocksclusters3-1-1-1-1 |                  0.14 |                     0.00 |                                428.00 |            501372.10 |                8.47 |
| starrocksclusters3-1-2-1-1 |                  0.12 |                     0.00 |                               2695.00 |             92538.01 |                2.15 |

### Tests
* TEST passed: Loading measured in this experiment
* TEST passed: Data parameters as requested
* TEST passed: Init scripts without errors
* TEST passed: Loader pods without errors
* TEST passed: Loading completed without failures
* TEST passed: No SUT container restarts
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST passed: SUT pods not replaced
* TEST passed: Host information complete
* TEST passed: Loading phase: component fe contains no 0 or NaN in CPU [CPUs]
* TEST passed: Loading phase: component worker contains no 0 or NaN in CPU [CPUs]
* TEST skipped: Benchmarking phase: component fe contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST skipped: Benchmarking phase: component worker contains 0 or NaN in CPU [CPUs] (phase shorter than monitoring scrape interval)
* TEST passed: Monitoring returned data
* TEST passed: All expected metrics present (447 metric files)
* TEST passed: No monitoring metrics missing
* TEST passed: Geo Times [s] contains no 0 or NaN
* TEST passed: Power@Size [~Q/h] contains no 0 or NaN
* TEST passed: Throughput@Size contains no 0 or NaN
* TEST passed: No SQL errors
* TEST passed: No SQL warnings
* TEST passed: No reconnects of the benchmarker
* TEST passed: All active queries counted in the totals
* TEST skipped: EXPLAIN captured for every active query (-se/--store-explain not used)
* TEST passed: Workflow as planned
* TEST passed: Results of all benchmarker pods
* TEST passed: Benchmarker pods without errors

Test successful!
