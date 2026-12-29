# Plan: pooled latency percentiles over parallel pods

Status: **done** (2026-12-28). M0-M7 are merged into `dev` (M0-M4 in #1144, M5-M7 in #1148), and issue #1140 is
closed. M2-M6 were run on the cluster. netperf has no pooled percentiles, and the result contract is not
changed (user, 2026-12-27). The histogram output of YCSB has no measurable effect on throughput (see M2).

Scope (user, 2026-12-26): everything that needs no change to a third-party tool. Options, build flags and
output files of a tool are fine, patches are not. HammerDB would need a patch and is out.

## Problem

Every pod reports finished percentiles. `benchmarking_aggregate_by_parallel_pods` takes their maximum per
phase. The percentile over all operations lies between the smallest and the largest percentile of the pods, so
the maximum is an upper bound: it can overstate the tail, and the maximum of medians is not a median.

Percentiles cannot be computed from percentiles, but histograms with the same buckets can be added. Old
results stay as they are: their histograms were never written.

The maximum answers a question of its own (the worst pod; with one pod per tenant, the worst tenant), so it
stays, and the pooled percentiles become additional columns.

## M0: fixes without histograms (done)

These also apply to old results when they are evaluated again.

| Tool | Column | Before | Now |
|---|---|---|---|
| YCSB, benchmarking and loading | `AverageLatency(us)` | mean over pods | weighted by `Operations` |
| YCSB, benchmarking and loading | `MinLatency(us)` | min, 0 if a pod had no such operation | min over pods with operations |
| YCSB, loading | 95th, 99th percentile | mean over pods | max, as in benchmarking |
| BenchBase | average latency | mean over pods | weighted by `Measured Requests`, else by throughput |
| HammerDB | `MIN [ms]` | max | min |
| HammerDB | `AVG [ms]` | mean over pods | weighted by `CALLS` |
| HammerDB | `CALLS`, `TOTAL [ms]` | max | sum |

A HammerDB phase still has no latency when one pod wrote no time profile. Code:
`bexhoma/evaluators/pooling.py`; tests: `tests/test_latency_pooling.py`.

The hardware tools also take the maximum of the averages (`*_AVG_MS`). That is left to M5 and M6, where the
operation counts become available (S3: done in M5; sockperf and netperf: done in M6).

## What each tool can write

Checked in the sources on 2026-12-26: YCSB at tag 0.17.0, the others at their default branch. The version in
our image can differ, so each milestone starts by checking the output of the image.

| Tool | Source of the buckets | Change | Milestone |
|---|---|---|---|
| YCSB | `measurement.histogram.verbose=true`: every recorded HdrHistogram value with its count (3 significant digits) | property, `benchmarker.sh` | M2 |
| BenchBase | `*.raw.csv`: one line per transaction with name and latency in microseconds | `benchmarker.sh` | M3 |
| fio | `--output-format=json+`: `clat_ns.bins`, value and count | `run_fio.sh` | M4 |
| elbencho | `--lathisto` | `run_s3.sh` | M5 |
| sysbench | `--histogram`: value and count, logarithmic buckets | `run_sysbench.sh` | M5 |
| sockperf | `--full-log`, already written in the pod: one line per message | `run_sockperf.sh` | M6 |
| netperf | `-v 2`, buckets much coarser than those of its own percentiles | patch needed for percentiles | M6: average only |
| HammerDB | none: percentiles come from sampled timings inside the virtual users | patch needed | out |

DBMS-Benchmarker is not affected: it keeps the time of every query execution.

## Design

- **One format for all tools:** per operation type a map from bucket value to count. Every tool above can be
  reduced to it, and merging is adding counts. The evaluator needs no new dependency; the binary `.hdr` files
  of YCSB (`hdrhistogram.fileoutput`) would need the package `hdrhistogram`.
- **Transport:** the benchmarker jobs of these tools do not mount the result volume, so the histogram goes to
  the pod log, one JSON line per operation type between `####BEXHOMA-HISTOGRAM####` markers. The marker differs
  from `####BEXHOMA####`, which BenchBase already uses. Fields: tool, operation, unit, count, buckets.
- **Bucket size:** single values (BenchBase, sockperf) are put into the buckets of HdrHistogram with 3
  significant digits in the pod: exact below 2048, then 1024 buckets per doubling, named by their largest value.
  That bounds the size of the log and has the precision of YCSB, 0.1 %. Rounding to 3 decimal digits, as first
  planned, would be off by up to 1 %.
- **Percentile:** the first bucket value that covers the rank, with the rank rounded to the nearest operation.
  HdrHistogram 2.1.4 in YCSB 0.17.0 does the same, so one pod gives exactly the values YCSB prints. fio and
  elbencho round the rank up, so their evaluator does too (`round_up`). The precision is that of the tool's buckets.
- **Same buckets only:** histograms are added only for the same tool and unit. All pods of a phase run the same
  image, so their buckets agree.
- **Storage:** the evaluator keeps the histograms of a pod as JSON in the column `latency_histograms` of its
  DataFrame. Logs without the block do not get the column.
- **No partial results:** if one pod of a phase has no histogram, the pooled columns are empty, and the summary
  says why. Pooling the rest would look complete and is not.
- **Columns:** existing columns keep name and meaning. New columns carry `pooled` in their name, for p50, p95,
  p99 and p99.9.

## Milestones

- **M1: common part (implemented).** Reader for the marker block, merge, percentile and the missing-pod rule in
  `bexhoma/evaluators/pooling.py`. Unit tests: merged buckets give the same percentiles as the pooled raw values;
  a missing pod gives no pooled values; logs without the block (old images) evaluate as before. The columns
  themselves, and the note why they are empty, come with each tool from M2 on.
- **M2: YCSB**, benchmarking and loading. The verbose lines must not reach the summary block on stdout, because
  `log_to_df` makes a column of every line starting with `[`. Write the summary with `exportfile` to a file,
  print the summary lines as today and the bucket lines as the histogram block. Check that the summary still
  arrives when the run fails.
  Implemented (2026-12-26): columns `[READ].pooled99thPercentileLatency(us)` etc.; the summary tables show the
  pooled p99 next to the maximum and name the pods without a histogram. Checked with both scripts in local
  containers against PostgreSQL: one pod gives exactly the 95th and 99th percentile YCSB prints, the counts
  equal `Operations`, and the summary arrives when the DBMS is unreachable or the load fails. With
  `YCSB_MEASUREMENT_TYPE=histogram` nothing changes. On the cluster the whole log of a pod is 100-190 KB when
  benchmarking and about 45 KB when loading.
  Throughput with and without the histogram output (2026-12-28, image 0.14.4, YCSB called directly in one client
  pod, not through an experiment; 100,000 rows; 15 pairs of 8 s runs per case in alternating order). Change with
  the output, with the 95 % confidence interval:

  | Case | Throughput | Average READ latency | Extra time after the run |
  |---|---|---|---|
  | no database (`basic`), 4 threads, 1.6 million ops/s | +0.9 % (-5.6 to +7.4) | below the resolution | 0.02 s |
  | PostgreSQL, workload c, 8 threads, 42,000 ops/s | +0.1 % (-4.9 to +5.1) | +0.3 % (-4.1 to +4.8) | 0.04 s |
  | PostgreSQL, workload a, 8 threads, 36,000 ops/s | +3.6 % (-1.2 to +8.5) | -3.0 % (-7.3 to +1.3) | 0.08 s |

  No effect is measurable; a loss of up to about 5 % could be missed. The source of YCSB 0.17.0 gives no reason for
  one: latencies are recorded in the histogram with and without the options, and the options are only used in the
  export, after the stop time is taken (`Client.java`, `OneMeasurementHdrHistogram.java`). Loading was not measured
  separately; its script uses the same options.
- **Decision after M2:** one run with several pods. Compare maximum and pooled p99. If they hardly differ,
  decide whether M3-M6 are worth it. A run with a pod per tenant is not possible here: bexhoma supports no
  multi-tenancy for YCSB. It has to wait for M3 (BenchBase supports tenants).
  Result (2026-12-26, experiment 1798292101, PostgreSQL, SF 4, workload a, 8 pods with the same load, 2
  repetitions; other experiments ran on the cluster during the second one), maximum above pooled:

  | Latency | Repetition 1 | Repetition 2 |
  |---|---|---|
  | READ p99 | 2.5 % | 6.6 % |
  | UPDATE p99 | 2.6 % | 1.7 % |
  | UPDATE p99.9 | 4.5 % | 8.9 % |
  | INSERT p99 (loading, once) | 33 % | - |
- **M3: BenchBase.** Reduce `*.raw.csv` with `awk` in the pod, all transactions and per transaction type. Check
  the size of the file for long runs, and whether it leaves out the warmup like the summary does (the count
  must equal `Measured Requests`).
  Implemented (2026-12-27): column `Latency Distribution.pooled 95th Percentile Latency (microseconds)` next to
  the maximum in the summary tables, also per tenant; p50, p99, p99.9 and the percentiles per transaction type
  in the aggregated DataFrame. The pod prints only the types, the evaluator adds them up. Checked in local
  containers against PostgreSQL (TPC-C with two unequal pods and a warmup, CH-benCHmark, unreachable DBMS): the
  counts equal `Measured Requests`, and all percentiles are within 0.1 % of those computed from the raw files.
  The raw file has about 38 bytes per transaction. 10 million transactions take 10 s to reduce, after
  `BEXHOMA_END`.
  Result (2026-12-27, PostgreSQL, TPC-C, 5 minutes per round), all transactions together, maximum above pooled.
  8 pods with the same load: experiment 1798371839, SF 32. 8 tenants by schema with a pod each: experiment
  1798374532, SF 1 per tenant, two rounds (R1, R2) per repetition:

  | Latency | 8 pods, rep. 1 | 8 pods, rep. 2 | tenants, rep. 1 R1 | rep. 1 R2 | rep. 2 R1 | rep. 2 R2 |
  |---|---|---|---|---|---|---|
  | p50 | 5.4 % | 2.6 % | 2.6 % | 1.9 % | 8.7 % | 16.3 % |
  | p95 | 20.3 % | 9.8 % | 9.1 % | 5.4 % | 6.2 % | 10.6 % |
  | p99 | 21.2 % | 14.2 % | 9.3 % | 7.9 % | 3.5 % | 9.0 % |
  | p99.9 | 15.9 % | 8.3 % | 14.6 % | 5.2 % | 3.4 % | 6.0 % |

  All tenants had the same load; uneven tenants are not tested. The log of a pod has at most 350 KB. In
  multi-tenant runs the summary has only one row per tenant; the value over all tenants comes from
  `get_summary_benchmark_per_phase()`.
- **M4: fio**, read and write separately. The bin values are in nanoseconds.
  Implemented (2026-12-27): columns `hardware_fio_read_lat_pooled_p99_ms` etc. for p50, p95, p99 and p99.9; the
  summary tables show the pooled p99 next to the maximum. Checked in local containers over SSH (two unequal pods
  with mixed reads and writes, random reads, writes with fdatasync, a failing run, sysbench): the counts equal
  the I/Os fio reports, and each pod gives exactly the percentiles fio prints. The buckets of fio are up to
  1.6 % wide. The log of a pod has at most 18 KB. fio reports no average latency to bexhoma, so weighted
  averages belong to the other tools (M5, M6).
  Result (2026-12-27, experiment 1798382613, volume of class nvme, random reads and writes of 8k, 70 % reads,
  queue depth 16, 8 jobs in total, 120 s per round, 2 repetitions). In all 18 pods the four percentiles for reads
  and writes equal those fio prints. With 8 pods, maximum above pooled:

  | Latency | read, rep. 1 | read, rep. 2 | write, rep. 1 | write, rep. 2 |
  |---|---|---|---|---|
  | p50 | 0.9 % | 0.8 % | 0.0 % | 1.0 % |
  | p95 | 1.5 % | 0.0 % | 0.8 % | 0.0 % |
  | p99 | 2.2 % | 0.0 % | 0.0 % | 1.2 % |
  | p99.9 | 29.2 % | 7.0 % | 19.3 % | 3.4 % |

  Up to p99, the differences are at most about two buckets wide. The SUT ran on a different node in each
  repetition. All pods had the same load. The log of a pod has at most 22 KB.
- **M5: elbencho and sysbench.** Check whether the JSON file of our elbencho version contains the buckets or
  only the console output does.
  Implemented (2026-12-27): columns `hardware_s3_put_lat_pooled_p99_ms` etc. for all five S3 operations and
  `hardware_sysbench_cpu_lat_pooled_p95_ms`; the average latency of S3 is weighted by the objects of each pod.
  With `--lathisto`, elbencho 3.4-3 also writes the buckets to the JSON file, up to 1.6 % wide. The buckets of
  sysbench are 1.8 % wide and printed with three decimals. Its memory test has no histogram: its operations take
  less than the smallest bucket, 0.001 ms. Checked with local containers (sysbench over SSH, S3 against Garage,
  uneven pods, multipart, failing pods): the counts equal the events and objects, and each pod gives the
  percentiles the tool prints. The log of a pod has about 20 KB.
  Result (2026-12-27, 8 threads in total, 1 pod and 8 pods, 2 repetitions). S3: experiment 1798393364, Ceph
  object store, objects of 1 MiB, 1600 per round. sysbench: experiment 1798405254, 60 s per test. In all 18 pods
  of each experiment the percentiles equal those the tool prints. With 8 pods, maximum above pooled:

  | Latency | Repetition 1 | Repetition 2 |
  |---|---|---|
  | S3 PUT p99 | 27.1 % | 31.9 % |
  | S3 GET p99 | 27.0 % | 9.0 % |
  | S3 HEAD p99 | 73.7 % | 71.8 % |
  | S3 DELETE p99 | 20.4 % | 8.3 % |
  | sysbench CPU p95 | 0.0 % | 1.8 % |

  LIST has one request per pod, so its pooled p99 is the maximum. Each pod had only 200 objects, so the p99 of a
  pod rests on its two or three slowest requests. For sysbench, 1.8 % is one bucket. All pods had the same load.
  The log of a pod has at most 43 KB for S3 and 10 KB for sysbench.
- **M6: sockperf and netperf.** Weighted averages, too; the average of a netperf pod is already a maximum over its
  instances. For netperf, check that the histogram is printed together with the `-o` output
  selection. netperf runs several instances per pod, whose histograms are merged in the pod first.
  Implemented (2026-12-28): columns `hardware_sockperf_latency_pooled_p99_ms` etc. for p50, p95, p99 and p99.9, from
  the buckets of HdrHistogram, 0.1 % wide. The averages of sockperf and netperf are weighted by the rate of each
  pod, for netperf also by the rate of each instance in the pod. Checked with local containers (uneven pods, UDP
  and TCP, a failing pod): the counts equal the messages, each pod gives the percentiles sockperf prints, and the
  pooled values equal those of all messages of all pods. The log of a pod has up to 50 KB.
  netperf has no pooled percentiles. Our image is built with the histogram, and `-v 2` prints it together with the
  `-o` output, but with 10 buckets per power of ten, up to 100 % wide. Its own percentiles come from 100 buckets,
  which it does not print. In 84 local runs, percentiles from the printed buckets differed from its own by up to
  18 % for p99 and 29 % for p90. With 16 instances, the maximum p99 was 1.3 to 2.6 times the one from the added
  printed buckets. Exact values need a patch.
  Result (2026-12-28, TCP, 60 s per round, 1 pod and 8 pods, 2 repetitions; the pods ran on the node of the SUT, so
  no network between nodes is measured). sockperf: experiment 1798449726, ping-pong at the maximum rate, one
  connection per pod. In all 18 pods the counts and percentiles equal those sockperf prints. With 8 pods, maximum
  above pooled:

  | Latency | Repetition 1 | Repetition 2 |
  |---|---|---|
  | p50 | 0.2 % | 0.5 % |
  | p99 | 3.9 % | 6.4 % |
  | p99.9 | 15.7 % | 11.2 % |

  The log of a pod has at most 32 KB. netperf: experiment 1798450576, 8 connections in total. With 8 pods, the
  highest average of a pod is up to 1.0 % above the weighted average. All latencies are 0.01 to 0.03 ms, so the two
  decimals of the summary tables do not show the differences; the DataFrames of the evaluator do.
- **M7: documentation.** `docs/Concepts.md` and `docs/Evaluators.md` (done for M2 and M3, 2026-12-27), the README files of the images. `contract_result.yml` stays as it is: no
  changes to what the agent reads without the user's consent, except for the report.

Later, not planned: p99 over time from one YCSB histogram per status interval (needs the `.hdr` files).

Each of M2-M6 needs an image rebuild, and a cluster run with `-ks no`.

## Checks per tool

1. One pod: the pooled percentiles equal those the tool prints, within the precision of the buckets.
2. Several pods: pooled lies between the minimum and the maximum of the pods, for every percentile.
3. The sum of the counts equals the number of operations the tool reports.
4. Throughput with and without the histogram agrees within the usual variation between runs.

## Risks

- **Log size:** measured in M2: up to 9,576 non-empty buckets and a line of 123 KB per operation type. With 3
  significant digits the ceiling is about 23,500 buckets, 300 KB, for latencies of up to an hour. Kubernetes
  rotates a container log at 10 MiB by default (`containerLogMaxSize`, so on our cluster), and only the newest
  file can be read. The histogram comes last, so a rotation would cost the beginning of the log.
- **Memory and disk in the pod:** raw files (BenchBase, sockperf) grow with the number of operations. They are
  written today already; reducing them takes extra time after the run, outside the measured window.
- **Two p99 values** in one summary can confuse. The names and the documentation must say which is which.
