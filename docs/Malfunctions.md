# Concept: Run Integrity

A benchmark run has many moving parts: data generators, loader pods, scripts in the SUT, benchmarker pods, monitoring, and the Kubernetes cluster underneath.
Any of them can fail in a way that does not stop the run, but makes its numbers wrong.
This page lists such malfunctions: how each can happen, what it would mean for the result, and how bexhoma checks a run for it.
The last section lists malfunctions that are not noticed.

## How a run reports problems

Every summary ends with a list of tests:

```
### Tests
* TEST passed: Loader pods without errors
* TEST failed: Results of all benchmarker pods - missing: postgresql-1-1-2-1-3
* TEST skipped: SUT data survived container restarts (no restarts)
* TEST warning: Host information incomplete (CPU)
```

* **failed**: something did not work as planned; the numbers of this run are not to be trusted as they are.
* **skipped**: the test does not apply to this run, the reason is given.
* **warning**: worth a look, but not wrong in itself.

After the summary, bexhoma prints `Test successful!` or `Tests failed: N of M`, and exits with code 1 if a test failed.
An experiment with several benchmarks prints one list per benchmark.
`bexhoma summary -e <code>` shows the same tests later, including those found while the experiment ran (they are stored in the result folder).

Most tests judge the result folder only: logs, pod and job descriptions, `connections.config`.
A test without anything to judge (e.g. no loader pod was stored, because a volume was reused) is not recorded at all.

Some things are expected and only reported, never a failed test:

* errors in OLTP workloads (Benchbase, HammerDB), such as aborted transactions: they belong to the workload and are counted;
* differences of query results: there are no reference answers for every scale factor, so results are compared between the DBMS of a run (test `No SQL warnings`).

Failed operations of YCSB are an exception: they fail the test `Execution Phase: contains no FAILED column`.

### Stopping at the first failed test

By default (`-ff`, `--fail-fast`), the tests that can be judged while an experiment runs are checked as soon as they apply, and the first failure stops the whole experiment.
With `-nff` (`--no-fail-fast`), the experiment runs its whole plan and judges it at the end, e.g. when SUT restarts under load are what a study looks at.
The checks while running:

| When | Checks |
|---|---|
| A configuration has loaded (once per repetition) | `Loading completed without failures`, `Init scripts without errors`, `Loader pods without errors` |
| A benchmarker job has ended | `Benchmarker pods without errors`, `Results of all benchmarker pods` (benchmarks with a result per pod: YCSB, Benchbase, HammerDB, hardware), `No SUT container restarts`, `SUT pods not replaced` (since loading) |
| A repetition has ended | `No SUT container restarts`, `SUT pods not replaced` |
| Every pass of the main loop | every test that failed while the experiment ran, e.g. a job in Kubernetes' terminal Failed condition, a round that did not start, a pod log that could not be stored, a failed cluster call |

Pods of the SUT's own Jobs (e.g. the init job of a cluster) are not checked for restarts while running; the summary checks them.
An init job that fails ends the experiment, see [The SUT during the run](#the-sut-during-the-run).
Warnings and skipped tests never stop an experiment.

When a check fails, bexhoma

1. records the failed test `Stopped early after <when> of <configuration> (-ff): <failed tests>`,
2. ends benchmarker jobs that have finished but were not processed yet, as usual,
3. stores the logs and descriptions of all loading and benchmarker pods (of running ones as far as they got) and, for each SUT whose loading has started, its logs, previous logs, descriptions and restart counts,
4. removes every component of the experiment; with `-ks` the SUTs are kept for inspection and only the loading and benchmarker jobs are removed,
5. shows the summary of what has run, and exits with code 1.

In that summary, `Workflow as planned` is skipped, since the plan was cut short on purpose; `bexhoma summary -e <code>` shows the same later.

## Data generation

| Malfunction | How it can happen | Consequence | How it is handled |
|---|---|---|---|
| Raw data generated only partly | The generator fails, runs out of disk, or its pod is evicted | The loaders read incomplete files; later runs that reuse the folder would load too few rows as well | A generator writes a completion marker only after it succeeded. Raw data without the marker is generated again, never reused |

## Loading

| Malfunction | How it can happen | Consequence | How it is handled |
|---|---|---|---|
| Rows not loaded | The DBMS rejects a load statement or reports fewer rows than the file has | Tables are smaller than they should be; queries run faster than they would on complete data | Every loader compares the reply with the file and stops with an error. Test `Loader pods without errors`, which also lists each failed unit (table, file chunk); a failed loading job ends the experiment |
| No raw data in the loader's folder | The loader looks in another folder than the generator used, or the files are missing | The tables stay empty; queries run on no data | A TPC-H, TPC-DS or SSB loader without any file to load stops with an error before it waits for the other pods; a ClickBench loader stops without the completion marker. Test `Loader pods without errors`; a failed loading job ends the experiment |
| YCSB rows not inserted | A YCSB thread stops at its first failed insert, while the others and the pod go on | The pod ends without error, but rows are missing | Rows inserted are compared with the scale factor. Test `Loading Phase: all rows inserted` |
| A loading script fails | A schema, index, constraint or statistics statement returns an error | An index or constraint is missing, so query plans and times differ | The error lines of the DBMS client and the script's exit code are checked. Test `Init scripts without errors` |
| A script is cut off | The connection to the SUT pod breaks, or the pod goes away, while a script runs | The script stops halfway, e.g. only some indexes exist | Every script prints an end marker when it is done; a missing marker counts as failed, as does a non-zero exit code. Test `Init scripts without errors` |
| A script does not run | Loading stops or skips a script the folder of the DBMS has, e.g. it ends before the post-load scripts | A step is missing, e.g. the final check or the indexes | The scripts of the folder that a loading list names must each leave a log; one without a log counts as failed. Test `Init scripts without errors`. A listed script the folder does not have is not an error: the DBMS has nothing to do in that step (recorded as `loading_skipped` in `connections.config`). A step requested with `-xii`, `-xic` or `-xis` that a DBMS has no script for is announced at the start |
| A failing command goes unnoticed inside a script | A command whose output is passed on to another command (a pipe) fails, but only the last command's result counts | The script reports success although a step failed | Script authors follow a rule for such commands, and a repository test lists every one of them, so a new one has to be checked first |
| A loader pod cannot start | The cluster has no room for it, or its image cannot be pulled | Loading waits forever, or its measured time includes the wait | The experiment ends when a loader pod stays unschedulable for 15 minutes, when a loading job reaches the Kubernetes state `Failed`, or when loading exceeds its timeout (`-lt`). A wait for an image is a failed test, because it is part of the loading time |
| Loading makes no progress | A loader or the DBMS waits on a lock, loader pods block each other, or a connection hangs, while all pods keep running | Loading waits forever; no label or pod state changes | With monitoring (`-m` or `-mc`), the experiment ends when the SUT and loading pods of a configuration together use less than 0.05 CPUs for 15 minutes (`-lit`, 0 turns the check off); the reason is a failed test. A long step, e.g. a COPY or an index, keeps the SUT busy and is not affected. Without monitoring, only `-lt` ends such a load; the summary header says that the check did not run |
| A label of the load is lost | The cluster rejects a label the loading scripts write to the SUT pod or its volume (pod gone, invalid value, no permission), or the thread running them ends with an error | The experiment waits for a phase that is long over | A rejected label is written again up to 3 times. Then a lost label of the SUT pod ends the load with that reason (a failed test, the experiment aborts); a lost label of the volume is a loading failure, so the volume is not marked as loaded |
| The SUT restarts during loading | The DBMS container crashes, e.g. out of memory | Data loaded so far may be lost | The load counts as failed (test `Loading completed without failures`), and its volume is never marked as loaded, so it is not reused |
| A reused volume holds an unfinished or failed load | An earlier experiment was aborted or its load failed | The run would measure partial data | The volume is refused: the SUT is not started, the experiment ends with a failed test |
| A reused volume does not fit | It is on another storage class, or was loaded for another number of workers (allowed when the workers only keep a cache of a bucket) | The run would measure another backend, or incomplete data | The volume is refused, as above |
| A reused volume holds other data | A persistent volume was loaded with other settings than requested | The run measures other data than asked for | The settings the volume was loaded with are compared with the request. Test `Data parameters as requested`; skipped when the volume has no labels for them |
| Loading times are not measured | The volume was reused, or loading was switched off (`-sl`) | The loading times are copies from another experiment, or there are none | Test `Loading measured in this experiment` is skipped with the reason |

## The SUT during the run

| Malfunction | How it can happen | Consequence | How it is handled |
|---|---|---|---|
| The SUT does not start | The cluster has no room for its pod, its node is not available, or its image or volume does not get ready | The experiment waits forever | The experiment ends when the SUT pod of a configuration stays pending for 60 minutes (`-spt`, 0 turns the limit off); the reason the cluster gives is a failed test. Waiting for a free slot (`-ms`, `-mse`) does not count. Workers, and a SUT that runs but is not ready, have no such limit |
| A cluster is not formed | The init job of a clustered DBMS fails, e.g. because it refuses the number of workers or does not reach one | The workers never become ready and the experiment waits forever, or loading starts on a cluster that does not exist | The experiment ends when the init job reaches the Kubernetes state `Failed`, after its retries; the reason is a failed test, and the description of the job and the logs of its pods are stored. An init job that never ends is not noticed; only `--experiment-timeout` ends it |
| A container of the SUT restarts | The DBMS crashes or is killed, e.g. out of memory | Caches are cold again; without a data volume, the database is empty after the restart | Restarts are counted per repetition, with the reason. Tests `No SUT container restarts` and `SUT data survived container restarts` |
| The SUT pod is replaced | The pod is evicted, rescheduled or deleted, and Kubernetes starts a new one | The benchmark continues against a different pod: empty, or with an interrupted load | bexhoma notes the pod's UID when loading starts, at the start of every round and at the end of every repetition, for the SUT pod and every worker pod. A replaced pod is not loaded again; the experiment ends. Test `SUT pods not replaced` |
| A pod terminated on purpose | A benchmark that measures recovery terminates a pod or container | Same as above | Treated like any other replacement or restart: the tests fail |

## Benchmarking

| Malfunction | How it can happen | Consequence | How it is handled |
|---|---|---|---|
| A benchmarker pod fails | The pod crashes or is evicted; Kubernetes may start a replacement | Without care, the replacement would run as a second copy of another client, and one client would never run | Each benchmarker pod takes its client number from a queue; a replacement finds the queue empty and stops with an error. Tests `Benchmarker pods without errors` (also counts failed pods whose description is gone) and `Results of all benchmarker pods`, which names the missing clients, or a client that has two results |
| A benchmarker job fails | The job reaches the Kubernetes state `Failed` | Its pods do not all run | The job is ended like a finished one, the run goes on, with a failed test |
| A benchmarker pod starts too late | It is scheduled after the common start time of its round | It ends without running, with exit code 0 | It leaves no result. Test `Results of all benchmarker pods` |
| A benchmarker pod leaves no result | Its log is lost or cut, or it ended before it printed a result | Throughput is summed over fewer pods than planned, and the total looks plausible | Every planned pod must have a result. Test `Results of all benchmarker pods` |
| A pod ran shorter than configured | The benchmark tool ended early | Throughput over a shorter time is not comparable | Compared with the configured duration (Benchbase, HammerDB) or number of operations (YCSB). Tests `Every pod ran for the configured time`, `Execution Phase: every pod ran its configured operations` |
| HammerDB virtual users fail | A virtual user cannot connect or ends with an error | The workload runs with fewer users than planned | Test `No virtual user FINISHED FAILED`. Transaction errors are counted only |
| Queries fail | A query of TPC-H, TPC-DS or SSB returns an error | The query is missing from the totals of every DBMS of the run | Tests `No SQL errors` and `All active queries counted in the totals` |
| The connection of a query stream breaks | The DBMS restarts or drops its connections, e.g. out of memory | Without care, every later query of the stream fails | DBMSBenchmarker connects again before the next query and waits for the DBMS (`-xrw`, default 300 s); the later queries ran against a restarted DBMS. Test `No reconnects of the benchmarker`, listed in `benchmarking.md`'s Reconnects and in the Failure Timeline |
| Results differ between DBMS | A DBMS returns another result set for the same query | One of them computes something else | Test `No SQL warnings` (result mismatch) |
| Query plans are missing | EXPLAIN was requested (`-se`), but not stored for every query | Plans cannot be compared | Test `EXPLAIN captured for every active query`; skipped without `-se` |
| No or zero throughput | The benchmark ran, but measured nothing | Results are empty | Tests on the main metrics: `... contains no 0 or NaN` (e.g. throughput, NOPM, Power@Size); for hardware benchmarks a test per tool that no round measured 0 |
| Efficiency is zero | Benchbase or HammerDB TPC-C ran without key-and-think time, or with other threads than 10 x SF | Efficiency is not defined | The efficiency test is skipped with the reason; it is tested only where it is computed |
| The workflow differs from the plan | A round was skipped, ran twice, ran another benchmark, or a repetition is missing | The result describes another experiment | Test `Workflow as planned`: configurations, repetitions, rounds, and the benchmark and planned number of pods of each job. The pods that really ran are counted by `Results of all benchmarker pods` |
| A round cannot start | Benchmarker pods cannot be scheduled in time | The round would wait forever | The round is skipped after 15 minutes, with a failed test; the other rounds go on |
| An option has no effect in this benchmark | `-nbp`/`-nbt` split one client over pods and threads, but a TPC-H, TPC-DS or SSB client runs the full query stream in one pod | The run looks valid but measures another load than requested | Refused at the start with a pointer to `-ne` (parallel clients); the default `1` is accepted |
| A reset before a round fails | A reset script (`-ar`) returns an error | The round starts from another state than the others | Test `Reset scripts ran without errors` |

## Monitoring

| Malfunction | How it can happen | Consequence | How it is handled |
|---|---|---|---|
| A metric is missing | Prometheus returns no data for a query | The metric is filled with zeros and looks like an idle component | The fetch reports each missing metric. Test `No monitoring metrics missing`; gaps with a known reason are skipped (a phase shorter than the scrape interval, pre-existing data, a series that exists only while non-zero) |
| Disk I/O of a component is missing | The container did no disk I/O, so there is no series | Plausible for an in-memory DBMS, suspicious for one on disk | A warning, when CPU of the same component has data (its pods were scraped); otherwise a failed test |
| No monitoring data at all | Monitoring did not work in this run | No resource numbers for the run | Test `Monitoring returned data` |
| A metric fetch fails or never runs | The dashboard pod is gone, the connection to it breaks, the fetch ends with an exception, or a code path skips the fetch | A connection or component is missing from the monitoring tables while the others are there | Every fetch writes down the metric files it is going to produce (`bexhoma-metrics-expected.csv`); each one must be in the result folder, and a connection that loaded or was benchmarked must have loading or benchmarking metrics. Test `All expected metrics present`, see [Monitoring](Monitoring.md#expected-metrics) |
| CPU of a component is zero | The component was not measured, or idle | Resource numbers per component are wrong | Test `... contains no 0 or NaN in CPU [CPUs]`, skipped for phases too short to be measured |
| A required metric is switched off | `-mm` switches off CPU or memory metrics | Core resource numbers are missing | `-mm` refuses to switch off the required metrics (CPU utilization and time, memory with and without cache) |
| A job's metrics include other pods | A loader or benchmarker query selects pods of other jobs | Resource numbers of one job include another's | Each job's queries select only its own pods, by the pod names Kubernetes gives them (see below for the limits) |
| The SUT's metrics include its own jobs | The network and "CPU Others" queries of the SUT have no `container="dbms"` filter, and the loading and benchmarker pods carry the configuration's name too | The SUT's network counts the traffic of its loaders and benchmarkers as well, and bytes between them twice | The SUT's queries select the pods of the configuration's Deployments (SUT and, e.g., pool) by name |
| The SUT's metrics include another configuration | One configuration name ends with another one of the same experiment (e.g. `PG-1` and `XPG-1`) | The SUT metrics of the shorter one include the DBMS container of the other | The SUT's queries select `bexhoma-<component>-<configuration>-<code>-...`; component names contain no `-`, so `bexhoma-sut-xpg-1-...` does not match `PG-1` |
| A job name is too long | A long configuration name: Kubernetes names the pods of a job `<job>-<5 characters>`, but cuts `<job>-` to 58 characters first | Jobs that differ only at the end (repetition, round, benchmark or loading job number) share their pod names, so their metrics mix and their start and end times are lost | Refused before anything is started: `<configuration>: job name ... has ... characters, at most 57 are allowed`. Loading and benchmarker job names are checked with the highest numbers the experiment reaches |

## Results and the experiment

| Malfunction | How it can happen | Consequence | How it is handled |
|---|---|---|---|
| A pod log cannot be stored | The log could not be read from the cluster after several attempts | Results or diagnostics of that pod are missing | Failed test `Pod log stored: <file>` |
| A cluster call fails | kubectl rejects creating a component (`create -f`) or a cleanup (`delete`), or `eksctl` fails | A component never starts, or objects of the experiment stay in the cluster | Failed test `Cluster call: <command>: <error>`; deleting what is already gone counts as success. Restart counts that cannot be read are unknown, not "no restarts" |
| A pod log has no start or end time | The pod ended before it printed them | The pod is left out of the job's timing, so the phase may look shorter | Failed test `Start and end time in pod log <file>` |
| A job has no start and end times | No pod log of the job was stored, or none has times | The job's phase has no timing; for a benchmarker job, no monitoring of that round is fetched | Failed test `Start and end times of job <job>` |
| A job takes the times of another job | Job `...-1` would match the logs of `...-10` to `...-19` by name prefix | The phase of job `...-1` spans the pods of other jobs | The times are read only from logs named `<job>-<5 characters>.<container>.log` |
| The cluster cannot be reached | The API server is only reachable over a VPN that drops, or restarts | Without care, the experiment would crash although its pods keep running | kubectl calls are repeated for up to 5 minutes, then fail as before; calls of the Kubernetes Python client are retried for about 5 minutes and then asked again (`Cluster unreachable through the Kubernetes API, retries spent`) until the cluster answers, so a longer outage only delays the run. A connection the API server resets while it sends an answer is asked again as well (`Cluster connection broken while reading the answer of GET`), for requests that may be repeated (GET, PUT, DELETE, ...); a POST or PATCH is not, since it may have been applied |
| The experiment hits its time limit | `--experiment-timeout` ends a run that takes too long | Parts of the plan did not run | Failed test `Experiment ended by --experiment-timeout ...` |
| The experiment is stopped early | `-ff` stops it at the first failed test, see [Stopping at the first failed test](#stopping-at-the-first-failed-test) | Parts of the plan did not run | Failed test `Stopped early after ... (-ff): ...`; `Workflow as planned` is skipped |
| Host information is incomplete | A probe in the SUT pod finds no value, e.g. a missing tool in the image | Results lack the hardware they ran on | Warning `Host information incomplete (...)`. RAM, CPU, cores and node must have a value. For kernel, disk, data disk, volume, hugepages and CPU list a failed probe is named (`disk (probe failed)`); an empty value is fine there, e.g. no volume with ephemeral storage. A failed probe is stored as unknown, not as 0 |
| A result folder has no summary | Its workload type belongs to no benchmark | Nothing is evaluated | Failed test `No summary: workload type ... belongs to no benchmark` |
| An experiment ends before its first result | Loading failed before any benchmark ran | Nothing to evaluate | A short summary with the tests that explain why: scripts, loader pods, the reason the experiment ended |

## Not noticed

Pods of similar names:

* **DBMS not managed by bexhoma.** For a system whose components bexhoma did not deploy (e.g. YugabyteDB via Helm), workers are selected by component name only and without a container filter: any other pod of the namespace with that name part counts too.

Monitoring:

* a fetch that was never queued for a component other than the SUT, the loaders and the benchmarkers (data generator, workers, pool), or for every connection of a configuration: there is nothing to compare it with;
* a required metric switched off in the cluster configuration itself (`active: False`): it is not fetched, so it is not reported as missing; only `-mm` is checked;
* zeros in other columns than CPU (memory, network, disk) are not tested; only a missing series is.
* the last seconds of a job pod: Prometheus scrapes every `scrape_interval` (30 s), and a loader or benchmarker pod usually ends between two scrapes. What it did after its last scrape (CPU seconds, network and disk bytes) is never recorded, so the job's counter totals are too low by up to one scrape interval of work per pod. Pods that work fastest at the end lose most: in a TPC-DS SF10 loading of PostgreSQL with 8 loader pods, the loaders' network transmit missed about 2,000 of 12,450 MiB (16%) that the SUT received. The SUT's counters are complete, since its pod lives through the whole phase.
