# Plan: New systems and workloads for Bexhoma

Status: **plan only, nothing implemented.**
Baseline: Bexhoma `0.12.1`, `main` at `0503517` (2026-11-21).
Status update (revision 5, 2026-12-24): compared again with `main` at `2a8bf8c` (2026-12-21), see §0.1. **Phase 1 is complete.**
Inputs: "Open-Source DBMS Deployable on Kubernetes Without Operators" (list A) and
"Vector Database Benchmarks and Tools" (list B).

Constraint (unchanged): no Operators, no CRDs. SUTs are plain
`StatefulSet`/`Deployment`/`Service`/`PVC`/`Job` manifests in
`k8s/deploymenttemplate-*.yml`; Helm only if the chart installs no Operator
(precedent: YugabyteDB). "No CRDs" means that Bexhoma neither installs nor
requires any. It may use a custom resource that the cluster already offers, as
long as there is a way without it (precedent: `ObjectBucketClaim`, §4.7).

Assumptions (revision 2, 2026-11-22):
- The cluster **has outbound network access** (image pulls from public
  registries, dataset downloads).
- Out of scope here: the agent catalog/contract (`contracts/`) and the DFG
  proposal. Neither affects priorities in this plan.
- Container images: §5 checks for every system whether an official image exists
  (Docker Hub API, 2026-11-22).
- Publishing results: §4.2 checks every system's licence for benchmark or
  publication restrictions (licence texts from each project's repository,
  2026-11-22).
- Every system/workload pair is checked for fit in §2.1; pairs that don't fit
  are dropped from the roadmap.

Scales used below:

- **Complexity** — S: new `dockers` entry + reuse of an existing template/scripts
  (~1–2 days). M: new deployment template, DDL/loading scripts, example page, test
  log (~3–7 days). L: multi-component SUT or a new benchmark folder
  `bexhoma/benchmarks/<name>/` with image, evaluator and collector (~2–4 weeks).
  XL: new benchmark family *and* a new SUT pattern (> 1 month). Estimates, not
  measurements.
- **Importance** — high: closes a category gap or opens a new research question;
  medium: adds a meaningful contrast to existing systems; low: niche, redundant,
  or blocked by licence/status/missing image.

---

## 0.1 Status since the plan (updated 2026-12-24)

Done in `main` since the baseline:

| Item | State |
|---|---|
| ClickBench (1.1) | ✅ benchmark folder `bexhoma/benchmarks/clickbench`, generator that downloads `hits` (URL and SHA-256 in its log), loaders for ClickHouse, MariaDB, MonetDB, PostgreSQL; `clickbench` key in ClickHouse, MonetDB, MariaDBCS, PgDuckDB, PostgreSQL, CedarDB; `docs/Example-ClickBench.md` |
| Aerospike (part of 3.1) | ✅ single node and cluster (`aerospike/aerospike-server:8.2.0.2`, CE, AGPL-3.0), YCSB `aerospike` binding, Prometheus exporter, `docs/Example-Aerospike.md` |
| StarRocks (not in the lists) | ✅ single node (`starrocks/allin1-ubuntu:4.1.8`) and cluster (FE/BE images), TPC-H, TPC-DS, SSB; Apache-2.0. Covers the MPP role that Doris was planned for (§1.2) |
| Apache Doris (3.2a, #823, #1191, #1192) | ✅ single node (`apache/doris:all-in-one-4.1.5`) and cluster (`DorisCluster`, FE/BE images 4.1.5), TPC-H, TPC-DS, SSB, ClickBench; Apache-2.0; `docs/Example-Doris.md`. Open: cluster runs |
| OrioleDB (not in the lists) | ✅ PostgreSQL with the OrioleDB storage engine, YCSB, Benchbase, HammerDB |
| ScyllaDB (1.2) | ✅ single node and cluster, `scylladb/scylla:2026.4.0` (source-available licence); `docs/Example-ScyllaDB.md` documents the licence conditions, and the cluster template keeps all nodes within a vCPU budget (default 50, `SCYLLA_VCPU_BUDGET`); run clusters one after the other (`-ms 1`) |
| Cleanup TPC-H folders | ✅ `experiments/tpch/CockroachDB` and `experiments/tpch/YugabyteDB` removed |
| ClickBench on StarRocks (3.2) | ✅ `clickbench` key in `StarRocks` and `StarRocksCluster` |

Phase 1 is complete. Phases 2 and 3: no item implemented yet apart from 3.2.

---

## 0. Summary

**Systems.** Of the 40 entries in list A (37 distinct; OpenSearch appears twice,
pgvector and TimescaleDB are PostgreSQL extensions), Bexhoma already covers
**12**: PostgreSQL, MySQL, MariaDB (+ ColumnStore), CockroachDB, YugabyteDB, TiDB,
ClickHouse (+ cluster), MonetDB, Cassandra (+ cluster), Redis, Valkey, and DuckDB
indirectly via PgDuckDB. It additionally has systems not in the list (Citus,
CedarDB, PGBouncer, Dragonfly, Garnet, SQL Server, Oracle Free, Db2,
DatabaseService). **Missing entirely: vector, document, graph, time-series and
search systems.**

**Workloads.** Of the workloads named in list A §7, Bexhoma has TPC-H, TPC-DS,
SSB, TPC-C (Benchbase + HammerDB), YCSB (native + Benchbase) and CH-benCHmark
(Benchbase). Missing: **ClickBench, Sysbench OLTP, VectorDBBench,
ANN-Benchmarks, VecBench** (and, for the other categories, TSBS / LDBC SNB).

**Monitoring (list B).** Prometheus, cAdvisor, node-exporter (plus DCGM, which the
list does not mention) are in. Grafana is not deployed (only legacy
`grafanaurl`/`grafanatoken` keys); Bexhoma's own dashboard replaces it.

**Images (§5).** Every system on the roadmap has an official image (Docker
Official Image or vendor namespace) with current release tags. No usable image:
LanceDB (embedded only) and Kuzu (archived). MinIO, a Milvus/Druid dependency, no
longer publishes images; the plan avoids it.

**Recommendation in one line:** the single highest-leverage step is
**VectorDBBench as a new benchmark + pgvector as the first SUT**, because it opens
a whole category and, through its client list, reaches systems Bexhoma already
deploys (PostgreSQL, MariaDB, ClickHouse, Redis/Valkey; TiDB once TiFlash is in).
Second: **ClickBench** (cheap, all OLAP SUTs at once) — done since. Third: cheap
YCSB extensions (**ScyllaDB, MongoDB**; Aerospike done).

**Publishing (§4.2).** No licence forbids publishing results. Conditions apply
only to CockroachDB ≥ 24.3 and ScyllaDB ≥ 2025.1; the pinned CockroachDB
`v24.2.4` and ScyllaDB `6.2.3` have none.

**Fit (§2.1).** Dropped as not meaningful: TPC-H on CockroachDB and YugabyteDB,
VectorDBBench on CockroachDB and MongoDB.

---

## 1. Inventory — list A vs. Bexhoma

Legend: ✅ in Bexhoma · 🟡 partial · ❌ missing.

### 1.1 Relational and distributed SQL

| DBMS | Status | Bexhoma benchmarks today | Gap | Complexity | Importance |
|---|---|---|---|---|---|
| PostgreSQL | ✅ | TPC-H, TPC-DS, SSB, YCSB, Benchbase, HammerDB | Sysbench OLTP, ClickBench | — | — |
| MySQL | ✅ | TPC-H, TPC-DS, SSB, YCSB, Benchbase, HammerDB | Sysbench OLTP (listed in §7), ClickBench | — | — |
| MariaDB | ✅ (+ ColumnStore) | same as MySQL; CS: TPC-H, TPC-DS, SSB | Sysbench OLTP | — | — |
| CockroachDB | ✅ | YCSB, Benchbase | none — TPC-H dropped (§2.1); the old `experiments/tpch/CockroachDB` folder can be deleted | — | — |
| YugabyteDB | ✅ | YCSB, Benchbase (Helm) | none — TPC-H dropped (§2.1), same for `experiments/tpch/YugabyteDB` | — | — |
| TiDB | 🟡 | YCSB, Benchbase | TPC-H via TiFlash = the **HTAP** claim of the list; template has no TiFlash component | M | high |

Notes
- TiDB "HTAP" is the interesting experiment (row store TiKV vs. columnar TiFlash
  replica, CH-benCHmark already available via Benchbase). Needs a TiFlash
  StatefulSet in `deploymenttemplate-TiDB.yml` and `ALTER TABLE … SET TIFLASH
  REPLICA` in the schema scripts.
- CockroachDB/YugabyteDB: TPC-H removed from the plan. Both are row-store OLTP
  systems without a columnar engine; their analytical side is better measured
  by CH-benCHmark (already in Bexhoma through Benchbase), see §2.1.

### 1.2 Analytical (OLAP)

| DBMS | Status | Gap | Complexity | Importance |
|---|---|---|---|---|
| ClickHouse | ✅ (single + cluster) | ClickBench | S (with ClickBench) | high |
| MonetDB | ✅ | ClickBench | S | medium |
| DuckDB | 🟡 via PgDuckDB only | standalone embedded DuckDB | L (new SUT pattern, see §4.1) | medium |
| StarRocks | ✅ (added 2026-12) | TPC-H, TPC-DS, SSB, ClickBench | — | — |
| Apache Doris | ✅ single node and cluster (added 2026-12) — GitHub issues #823, #1191, #1192 | TPC-H, TPC-DS, SSB, ClickBench | FE + BE StatefulSets | M | medium |
| Apache Pinot | ❌ | ZooKeeper + controller + broker + server (+ minion); batch ingestion job; JDBC driver; limited joins (multi-stage engine) | L | medium |
| Apache Druid | ❌ | ZooKeeper + coordinator/overlord + broker + historical + middleManager + metadata DB + deep storage (PVC; no MinIO, §4.3); Avatica JDBC | L–XL | medium–low |

Notes
- The list's "Pinot benchmarks" / "Druid benchmarks" are not defined workloads.
  Bexhoma already has the natural fit: **SSB flat** (`queries-ssb-flat*.config`,
  denormalised `lineorder_flat`). Pinot and Druid should run SSB-flat and
  ClickBench (single wide table), not TPC-H.
- Pinot and Druid share ZooKeeper; if both are planned, build one reusable
  ZooKeeper component first.

### 1.3 NoSQL

| DBMS | Status | Gap | Complexity | Importance |
|---|---|---|---|---|
| Apache Cassandra | ✅ (single + cluster) | — | — | — |
| Redis | ✅ (+ cluster) | — | — | — |
| Valkey | ✅ (+ cluster) | — | — | — |
| ScyllaDB | ✅ (added 2026-12) | single node and cluster, YCSB; source-available licence, within 50 vCPUs | — | — |
| MongoDB Community | ❌ | StatefulSet (single / replica set via init job); sharded = config servers + mongos + shards (M→L). YCSB binding `mongodb` exists in YCSB 0.17.0 → new `BEXHOMA_DBMS_TYPE=mongodb` branch in the YCSB scripts (Aerospike's branch is the template now) | M | **high** (no document store in Bexhoma at all); licence settled, §4.2 |
| Aerospike CE | ✅ (added 2026-12) | single node and cluster, YCSB, exporter | — | — |
| FoundationDB | ❌ | Cluster file, coordinators and `configure new` without operator are fiddly; YCSB binding exists but is old | L | low |

YCSB dispatch: the scripts now know `redis`, `redis-cluster`, `cassandra`,
`aerospike` and JDBC. `mongodb` would be one more branch of the same kind.

### 1.4 Vector databases

| DBMS | Status | Deployment | VectorDBBench client | Complexity (SUT only) | Importance |
|---|---|---|---|---|---|
| pgvector | ❌ | Reuse PostgreSQL template with `pgvector/pgvector:pg18` image, `base_system: PostgreSQL` (precedent: PgDuckDB) | `pgvector` (also `pgvectorscale`, `pgdiskann`, `vectorchord`) | **S** | **high** (baseline; also in VecBench) |
| Qdrant | ❌ | Single binary StatefulSet; cluster via `--bootstrap` URI; `/metrics` native | `qdrant_local` | S–M | **high** |
| Weaviate | ❌ | StatefulSet, Raft/memberlist cluster; `/metrics` native | `weaviate_cloud` (works against self-hosted URL — verify) | M | **high** |
| Milvus | ❌ | Standalone: one container with embedded etcd + local storage (no MinIO, §4.3); distributed: many components + MQ; operator-free Helm chart exists | `milvus` | M (standalone) / L (distributed) | **high** (VectorDBBench's home system) |
| OpenSearch | ❌ | StatefulSet, discovery via headless service; also covers "search engine" category | `oss_opensearch` | M | medium |
| Vespa | ❌ | Config server(s) + container + content nodes + application package deployment | `vespa` | L | medium |
| Chroma | ❌ | Single server Deployment | `chroma` | S | low (no real multi-node) |
| LanceDB | ❌ | Embedded or server; storage on PVC/object store | `lancedb` | M (embedded pattern) | low |
| Vald | ❌ | Built for Kubernetes but expects its Helm chart with agent/discoverer/gateway; operator path is the documented default | none | L | low |

Systems Bexhoma **already deploys** that VectorDBBench can also drive
(client folders `mariadb`, `clickhouse`, `tidb`, `redis`, `valkey`, `doris`,
`pinot`): MariaDB ≥ 11.7 vector type, ClickHouse vector index, Redis 8 query
engine, Valkey with `valkey-search` (`valkey-bundle` image), TiDB vector index
(needs TiFlash). This makes "general-purpose DBMS with vector support vs.
specialised vector DB" a cheap and attractive research question once the
benchmark exists. Not included: CockroachDB (vector index only from v25.2, newer
licence) and MongoDB Community (needs the separate `mongot` process), see §2.1.

### 1.5 Graph

| DBMS | Status | Gap | Complexity | Importance |
|---|---|---|---|---|
| Neo4j CE | ❌ | Single StatefulSet (CE has no clustering); Bolt, not JDBC | M (SUT) | low–medium |
| Memgraph | ❌ | StatefulSet; Bolt/Cypher | M (SUT) | low–medium |
| JanusGraph | ❌ | Needs a storage backend (Cassandra/Scylla — available) + index backend (OpenSearch) + Gremlin server | L | low |
| Apache HugeGraph | ❌ | PD + store + server components | L | low |
| Kuzu | ❌ | **Archived**, see §4.3 | — | **drop** |

No graph workload exists in Bexhoma; the systems are useless without one. LDBC
SNB (Interactive/BI) would be the workload: Spark-based datagen, Java driver,
per-system Cypher/Gremlin implementations → **XL**. Recommend: postpone.

### 1.6 Time-series and search

| DBMS | Status | Gap | Complexity | Importance |
|---|---|---|---|---|
| TimescaleDB | ❌ | PostgreSQL template + `timescale/timescaledb` image, `base_system: PostgreSQL` | S (SUT) | medium |
| QuestDB | ❌ | Single StatefulSet; PostgreSQL wire protocol → PG JDBC works | S–M (SUT) | medium |
| InfluxDB (3 Core) | ❌ | Single StatefulSet; no JDBC (Flight SQL / HTTP) | M (SUT) | low–medium |
| VictoriaMetrics | ❌ | Single or cluster (vminsert/vmselect/vmstorage) Deployments; PromQL, not SQL | M (SUT) | low |
| OpenSearch | ❌ | see 1.4 | | |
| Apache Solr | ❌ | SolrCloud + ZooKeeper | M–L | low |

Like graph, these need their own workload: **TSBS** (Time Series Benchmark
Suite) covers TimescaleDB, QuestDB, InfluxDB, VictoriaMetrics, ClickHouse,
Cassandra → L for the benchmark folder, then S–M per system. Medium importance;
attractive because ClickHouse/Cassandra/PostgreSQL are already in.

---

## 2. Inventory — workloads and benchmark tools

| Workload | In Bexhoma | Fits which SUTs | Complexity | Importance | Comment |
|---|---|---|---|---|---|
| TPC-H, TPC-DS, SSB (+ flat) | ✅ | — | — | — | |
| TPC-C (Benchbase, HammerDB) | ✅ | — | — | — | |
| YCSB (native + Benchbase) | ✅ | — | — | — | extend bindings (§1.3) |
| CH-benCHmark (HTAP) | ✅ via Benchbase `-xbt chbenchmark` | TiDB(+TiFlash), PostgreSQL, MySQL, Citus | — | — | list A does not mention it, but it is the right HTAP workload for TiDB |
| **ClickBench** | ✅ (2026-12) for ClickHouse, MonetDB, PostgreSQL, PgDuckDB, MariaDB CS, CedarDB | open: StarRocks; later Doris, Pinot, Druid | S per system | high | one table `hits` (~100 M rows), 43 queries, per-system SQL published upstream → fits DBMSBenchmarker as `experiments/clickbench/<DBMS>/` + `queries-clickbench.config`. Data is a ~14 GB download, not generated: a ClickBench generator image fetches it onto `bexhoma-data` (§4.4) |
| **Sysbench OLTP** | ❌ (only sysbench CPU/memory in Hardware) | MySQL, MariaDB, TiDB, PostgreSQL | M | medium | Lua `oltp_*` scripts; output format is simple. Partly redundant with Benchbase; worth it mainly for comparability with MySQL-world publications |
| **VectorDBBench** | ❌ | pgvector, Qdrant, Milvus, Weaviate, OpenSearch, Vespa, Chroma + existing SUTs (§1.4) | **L** | **high** | see §3 |
| ANN-Benchmarks | ❌ | libraries (+ some DB modules) | L (poor fit) | low | runs libraries via Docker-in-Docker, servers inside the container — contradicts Bexhoma's "SUT is a separate pod" model. Use only its **HDF5 datasets + ground truth** (as custom datasets for VectorDBBench) |
| VecBench | ❌ | Milvus, pgvector, Qdrant, Weaviate | M (after VectorDBBench) | medium | filtered search with controlled selectivity/correlation + updates — good *research* workload. **Repo has no LICENSE file** (list B claims MIT): clarify before building an image |
| TSBS | ❌ | §1.6 | L | medium | |
| LDBC SNB | ❌ | §1.5 | XL | low (for now) | |

### 2.1 Does each system/workload pair make sense?

Rule: a pair is kept if the workload exercises what the system is built for, or
if the system is a deliberate baseline that the workload's own community uses.
A pair that only shows "an OLTP system is slow at OLAP" is dropped.

| System | Workloads planned | Verdict | Reason |
|---|---|---|---|
| CockroachDB | ~~TPC-H~~ | ❌ drop | Row store, no columnar engine; distributed joins over 8 tables measure the network more than the engine. CH-benCHmark (Benchbase) already covers "analytics on OLTP data" |
| YugabyteDB | ~~TPC-H~~ | ❌ drop | Same as CockroachDB |
| CockroachDB | ~~VectorDBBench~~ | ❌ drop | Vector index (C-SPANN) needs v25.2 (preview); Bexhoma pins v24.2.4, which only has the vector type without an index. Upgrading means the new licence (§4.2) |
| TiDB + TiFlash | TPC-H, CH-benCHmark | ✅ | TiFlash is a columnar replica made for this; row (TiKV) vs. column (TiFlash) on the same data is the HTAP question |
| TiDB | VectorDBBench | ✅ after TiFlash | Vector indexes require TiFlash nodes, so this comes after 3.3 |
| TiDB, MySQL, MariaDB, PostgreSQL | Sysbench OLTP | ✅ | OLTP systems; Sysbench is the standard in the MySQL world, and it has a PostgreSQL driver |
| ClickHouse, MonetDB, PgDuckDB, MariaDB CS, CedarDB, Doris | ClickBench | ✅ | Analytical engines; all have entries in the upstream ClickBench results |
| PostgreSQL | ClickBench | 🟡 optional | Row-store baseline that ClickBench itself publishes; useful only as reference, needs a generous query timeout |
| Pinot, Druid | SSB-flat, ClickBench | ✅ | Single wide table; matches their data model. Not TPC-H (limited joins) |
| Doris | TPC-H, TPC-DS, SSB, ClickBench | ✅ | MPP engine with full join support |
| StarRocks | ClickBench (TPC-H, TPC-DS, SSB already in) | ✅ | Same reasoning as Doris; upstream ClickBench has StarRocks results |
| ScyllaDB, MongoDB, Aerospike | YCSB | ✅ | Key-value / document access by primary key is what YCSB measures (Aerospike: done) |
| pgvector, Qdrant, Milvus, Weaviate, OpenSearch, Vespa, Chroma | VectorDBBench | ✅ | Their purpose |
| MariaDB (vector type), ClickHouse (vector index), Redis 8 (query engine), Valkey (`valkey-bundle`) | VectorDBBench | ✅ | All have a native vector index in the pinned or a current version; good contrast to dedicated vector DBs |
| MongoDB Community | ~~VectorDBBench~~ | ❌ drop | Vector search needs the separate `mongot` process; not a simple deployment |
| Milvus, pgvector, Qdrant, Weaviate | VecBench | ✅ | Exactly the systems VecBench supports |
| TimescaleDB, QuestDB, InfluxDB, VictoriaMetrics | TSBS | ✅ | Time-series systems; TSBS has a loader and queries for each |
| ClickHouse, Cassandra | TSBS | 🟡 optional | TSBS supports both; useful as general-purpose baselines |
| Neo4j CE, Memgraph | LDBC SNB | ✅ (low priority) | Graph systems; Interactive workload fits single-node Neo4j CE |
| OpenSearch | VectorDBBench, (search workload) | ✅ for vectors | No search benchmark in the plan; only the vector part is used |

Already in Bexhoma and not part of this plan: TPC-H/TPC-DS on row stores
(PostgreSQL, MySQL, MariaDB) stay, because PostgreSQL in particular is the
standard baseline in OLAP papers.

---

## 3. Vector track in detail (VectorDBBench first)

Why first: one benchmark folder unlocks ~8 new SUTs and ~6 existing ones; the
phase model of VectorDBBench maps onto Bexhoma's phases.

| VectorDBBench | Bexhoma phase | Mechanism |
|---|---|---|
| dataset download | generate | VectorDBBench downloads by itself into its dataset cache folder; that folder is mounted on `bexhoma-data`, so later runs reuse it (§4.4) |
| insert (+ `--skip-search-*`) | loading | loading job; ingestion throughput/duration from its log |
| index build (optimize) | indexing | timed like `-xi` DDL indexing today |
| serial + concurrent search (`--skip-load`, `--skip-drop-old`) | benchmarking | benchmarking job, repeated rounds on the same loaded data (`-rst` persistent storage) |
| result JSON | evaluator | new `evaluator.py` → QPS, P99, **Recall@k**, NDCG, load duration |

Work items
1. `images/vectordbbench/` — pinned VectorDBBench version, CLI entry, writes
   result JSON to `/results`. MIT licence; check dataset licences
   (Cohere/OpenAI/LAION/GIST/SIFT) separately before publishing images or data.
2. `bexhoma/benchmarks/vectordbbench/` — `__init__.py` descriptor,
   `benchmark.py`, `experiment.py`, `evaluator.py`, `collector.py`, `cli.py`,
   root script `vectordbbench.py` (per `docs/Adding-a-Benchmark.md`).
3. New `benchmarks` key `vectordbbench` in `dockers`; per-SUT
   `benchmarking_parameters` (client name, index type, HNSW `m`/`ef_construction`,
   `ef_search`, metric).
4. SUTs in order: **pgvector** (S) → **Qdrant** (S–M) → **Milvus standalone**
   (M) → **Weaviate** (M) → OpenSearch (M) → existing SUTs with vector features
   (MariaDB, ClickHouse, Redis, Valkey; TiDB after TiFlash; see §2.1).
5. Application metrics: Qdrant, Milvus and Weaviate expose Prometheus `/metrics`
   natively → `monitor` entries in `cluster.config` are cheap.
6. Tests and docs: `docs/Example-VectorDBBench.md`, `logs_tests/` runs per SUT,
   CI tests for the evaluator on a stored result JSON.

New metric semantics to settle: Bexhoma's summaries are throughput/latency
centred; vector results are **two-dimensional (recall vs. QPS)**. The summary
needs a Pareto-front view rather than a single number.

Complexity: **L** for items 1–3 + pgvector; then S–M per additional system.

---

## 4. Cross-cutting issues

### 4.1 Embedded systems (DuckDB, Kuzu, LanceDB, Chroma-embedded)
Bexhoma's model is *SUT pod ↔ benchmarker pod over the network*. Embedded systems
have no server. Options:
- (a) treat the benchmarker pod as the SUT (precedent: `Hardware` "No DBMS"),
  resource limits and monitoring then apply to the client pod;
- (b) wrap in a thin server (e.g. DuckDB behind a PG-wire/Flight shim) —
  measures the shim as well.
Option (a) is cleaner methodologically. Complexity L, because placement,
monitoring and the "SUT" label semantics change. DuckDB is the only embedded
system worth it; PgDuckDB already covers the DuckDB engine in server form.
DuckDB now has an official image (`duckdb/duckdb`, see §5), which makes option (a)
a plain Job.

### 4.2 Licences and publishing benchmark results

Method: the licence files of each project's repository (current `main`, and the
pinned tag where it matters) were searched for clauses on benchmarks,
comparative tests, evaluation results and disclosure. OSI licences (Apache-2.0,
MIT, BSD, PostgreSQL, MPL-2.0, GPL, AGPL) contain no such restriction. The
non-OSI licences were read in full for these terms.

**Result: publishing is allowed for every system, with conditions for two
(CockroachDB ≥ 24.3 and ScyllaDB ≥ 2025.1).** No licence has a
"DeWitt clause" that forbids publication.

| System | Licence (image as pinned) | Benchmark clause | Publish? |
|---|---|---|---|
| PostgreSQL, pgvector | PostgreSQL License | none | ✅ |
| PgDuckDB, DuckDB | MIT | none | ✅ |
| MySQL | GPL-2.0 | none | ✅ |
| MariaDB (+ ColumnStore) | GPL-2.0 | none | ✅ |
| MonetDB | MPL-2.0 | none | ✅ |
| ClickHouse, TiDB, TiFlash, Cassandra, Doris, Pinot, Druid, Solr, OpenSearch, Milvus, Qdrant, Vespa, Chroma, Vald, FoundationDB, JanusGraph, HugeGraph, QuestDB, VictoriaMetrics (non-enterprise tags) | Apache-2.0 | none | ✅ |
| YugabyteDB | Apache-2.0 for the database; PolyForm Free Trial only for the management platform (not used) | none | ✅ |
| Valkey, `valkey-search` | BSD-3-Clause | none | ✅ |
| Weaviate | BSD-3-Clause; `wl/` directory = enterprise features behind a licence key (not used) | none | ✅ |
| InfluxDB 3 Core | MIT / Apache-2.0 | none | ✅ (`-core` tags only) |
| Neo4j CE | GPL-3.0 | none | ✅ (`-community` tags only) |
| Aerospike CE | AGPL-3.0 (server), Apache-2.0 (tools) | none | ✅ |
| Redis 8 | choice of RSALv2 / SSPLv1 / AGPLv3 | none in any of the three | ✅ — choose AGPLv3 |
| MongoDB Community | SSPL-1.0 | none | ✅ — Community Server images only, see below |
| Memgraph | BSL-1.1 (+ MEL for enterprise features behind a key) | none in BSL | ✅ |
| TimescaleDB | Apache-2.0 (`-oss` tags) or Timescale License (default tags) | none in either | ✅ |
| **CockroachDB `v24.2.4`** (pinned today) | BSL-1.1 + CCL (old model; BSL converts to Apache-2.0 on 2027-10-01) | none | ✅ |
| **CockroachDB ≥ 24.3** (and 23.1–24.2 patches after 2024-11-18) | CockroachDB Software License | **yes, with conditions** | 🟡 see below |
| **ScyllaDB `6.2.3`** | AGPL-3.0 | none | ✅ |
| **ScyllaDB ≥ 2025.1** (`2026.x` tags) | ScyllaDB Source Available License | **benchmarking explicitly allowed, with conditions** | 🟡 see below |

The CockroachDB docs confirm that releases from the 24.3.0 date on, *including
patches for 23.1–24.2 from that date*, are under the new licence
([CockroachDB licensing FAQ](https://www.cockroachlabs.com/docs/v23.2/licensing-faqs));
v24.2.4 is listed among the last versions with the old behaviour
([v24.2 FAQ](https://www.cockroachlabs.com/docs/v24.2/licensing-faqs)), and its
tag (2024-10-01) carries BSL + CCL.

**MongoDB (re-checked 2026-12-08).**
- Licence to respect: the SSPL v1 (https://www.mongodb.com/legal/licensing/server-side-public-license),
  identical to `LICENSE-Community.txt` in `mongodb/mongo` (`master`, 2026-12-07).
- No clause on benchmarks or publication. Section 2 affirms unlimited permission
  to run the unmodified program; section 10 forbids imposing further restrictions;
  section 13 applies only when the functionality is offered to third parties as a
  service, which an internal test system with published measurements is not.
- **Only Community Server images** (`mongo`, `mongodb/mongodb-community-server`).
  `mongodb/mongodb-enterprise-server` and `mongodb/mongodb-atlas-local` fall under
  MongoDB's commercial terms (Customer Agreement, Reseller Agreement), which forbid
  publicly disseminating performance information or benchmark results. Never use them.
- `mongot` (vector search) may have its own terms; it is not planned.

**CockroachDB Software License (≥ 24.3)**, clause on benchmarks (repository `LICENSE`):
- Publishing is allowed, but the publication must include all information
  needed to replicate the benchmark, and that information must also be given to
  Cockroach Labs. Bexhoma's result folders already contain this.
- You may not benchmark CockroachDB *against* products whose terms restrict
  benchmarking, unless you may waive those terms. In practice, don't put
  CockroachDB ≥ 24.3 in the same published comparison as a system with such a
  clause.
- Cockroach Labs may in turn publish benchmarks of "your products" (not
  relevant for a university).
- Running without a licence key is only allowed on a single node for
  non-production use. Multi-node clusters need an Enterprise Free key (academic
  research qualifies) and telemetry.

**ScyllaDB Source Available License (≥ 2025.1)**, from `LICENSE-ScyllaDB-Source-Available.md`:
- The grant explicitly covers "evaluating (including performing benchmarking or
  comparative tests or evaluations …)"; there is no publication ban.
- Conditions: only for "Never Customers" (no commercial relationship with
  ScyllaDB in the last 12 months), and a usage limit of **10 TB storage and
  50 vCPUs (hyper-threads) in total across all deployments** of the organisation.
  Telemetry is sent.
- `6.2.3` (AGPL) has none of these conditions, but is frozen.

Recommendations
- Stay on CockroachDB `v24.2.4` for published results unless a newer feature is
  needed.
- ScyllaDB: use `6.2.3` for published results, or `2026.x` if the cluster stays
  under 50 vCPUs for ScyllaDB.
- Pin community tags where a repository also has enterprise builds (Neo4j,
  InfluxDB, VictoriaMetrics, Aerospike; Weaviate/Memgraph enterprise features
  stay off without a key).
- Benchmark tools: VectorDBBench and ANN-Benchmarks are MIT; **VecBench has no
  licence file**. Dataset licences (ClickBench `hits`, Cohere/OpenAI/LAION
  embeddings) are separate from the DBMS licences and need a check before
  redistributing data; publishing *results* on them is not affected.
- Not covered here: systems already in Bexhoma but outside these lists
  (CedarDB, Dragonfly, Garnet, Citus, SQL Server, Oracle, Db2).

### 4.3 Maintenance status
- **Kuzu**: repository archived on 2025-10-10, 0.11.3 is the final release ([The Register](https://www.theregister.com/2025/10/14/kuzudb_abandoned/), [PyPI](https://pypi.org/project/kuzu/)). Remove from candidates (fork: LadybugDB, if ever needed).
- **MinIO** (dependency of Milvus' default setup, Druid deep storage): MinIO stopped publishing free community images in October 2025 ([Chainguard](https://www.chainguard.dev/unchained/secure-and-free-minio-chainguard-containers)); `docker pull minio/minio` now fails ([madewithlove](https://madewithlove.com/blog/thanks-for-all-the-buckets/)). Avoid MinIO: Milvus standalone with embedded etcd and local storage (`ETCD_USE_EMBED=true`, `COMMON_STORAGETYPE=local`) needs a single container ([Chainguard Milvus](https://cve.chainguard.dev/directory/image/milvus/overview)); Druid deep storage on a PVC.
- Check Helm chart provenance individually (list A's own note); prefer manifests
  in `k8s/` as for all other SUTs, Helm only as with YugabyteDB.

### 4.4 Datasets that are downloaded, not generated
Nothing new is needed: Bexhoma's generator pattern already covers it (the SSB
generator writes to `bexhoma-data`, and a `.complete` marker decides whether data
is reused). With outbound network access:
- **ClickBench**: a generator image that downloads `hits` instead of running
  `dbgen`. Three small additions in its script: store the SHA-256 next to the
  data (a download can change upstream under the same URL), download to a
  temporary name and rename before writing `.complete` (no half files after a
  killed pod), and only child 1 downloads while the other loader pods wait for the
  marker. Part of ClickBench's S–M estimate.
- **VectorDBBench**: no generator at all; it downloads into its own dataset
  cache folder, which is mounted on `bexhoma-data`.

Image pulls also go to public registries now. Docker Hub limits anonymous pulls;
with many SUT restarts, use an authenticated pull secret or a pull-through cache,
and pin by tag (or digest for published results).

### 4.5 Corrections to the input lists
- OpenSearch is listed twice (vector and search).
- pgvector and TimescaleDB are extensions; treat them as PostgreSQL variants with
  `base_system: PostgreSQL`, not as separate DBMS.
- "Pinot benchmarks" / "Druid benchmarks" are not defined workloads → SSB-flat,
  ClickBench.
- List B's architecture is already Bexhoma's architecture (separate runner node:
  `-rnn`/`-rnb`; phases; persistent storage; Prometheus/cAdvisor/node-exporter).
  Missing pieces are only recall as a metric and dataset provenance.

### 4.6 Monitoring tools (list B)

| Tool | Status | Action |
|---|---|---|
| Prometheus | ✅ `bexhoma/monitoring` image | none |
| cAdvisor | ✅ daemonset/sidecar, `v0.47.0` | optional: bump pinned version |
| Node Exporter | ✅ | none |
| DCGM (GPU) | ✅ (not in list B) | relevant for GPU vector indexes (Milvus GPU, CAGRA) later |
| Grafana | ❌ (legacy keys only) | low importance; Bexhoma dashboard + result folder already cover analysis. Optional dev-only Deployment |
| DBMS exporters | ✅ for PG, MySQL, Redis, Cassandra, CockroachDB, ClickHouse, TiDB, YB, PGBouncer | add per new SUT; vector DBs have native `/metrics` |

### 4.7 S3 in the cluster: shared-data designs and infrastructure

The BHT cluster provides S3 through Ceph (object gateway). Bexhoma itself must
work with **any S3-compatible store** (Ceph, AWS S3, other providers); Ceph is
one instance, not a dependency. It can serve three purposes,
which differ in how much they change what is measured. Feature claims marked
"(check)" are from memory and need verification before implementation.

**A. S3 as the database's main storage (shared-data designs).** Data lives in S3,
compute nodes keep a local cache. This is a different architecture from the
shared-nothing setups Bexhoma runs today and opens a research axis: local block
storage vs. S3 + cache, with cache size as a factor.

| System | Status | S3 role | Complexity | Importance |
|---|---|---|---|---|
| StarRocks | in Bexhoma (shared-nothing) | shared-data mode: compute nodes, tables in object storage | M | **high** (direct comparison with the existing shared-nothing setup) |
| ClickHouse | in Bexhoma | MergeTree on an S3 disk with local cache | S–M | **high** |
| Apache Doris (#823) | planned | separation of storage and compute (meta service `apache/doris:ms-*`) | M (after #823) | medium |
| MariaDB ColumnStore | in Bexhoma | data in S3 through its storage manager | S–M | medium |
| Milvus | phase 2 | object storage for segments; replaces MinIO (no images anymore); needed for distributed mode | S (standalone, optional) / required for distributed | medium |
| InfluxDB 3 Core | phase 4 | object storage with Parquet files is its native design | with 4.1 | low |
| Druid, Pinot | phase 4 | deep storage | with 4.2 | low |
| OrioleDB | in Bexhoma | experimental S3 mode (check) | M | low (experimental) |

**B. Querying data in place (lakehouse).** Queries read Parquet from S3 without
loading it. Makes "load, then query" vs. "query in place" comparable on the same
data, e.g. ClickBench `hits.parquet`.

| System | Status | Mechanism | Complexity | Importance |
|---|---|---|---|---|
| PgDuckDB | in Bexhoma | DuckDB reads Parquet from S3 | S–M | **high** (ClickBench docs already mention Parquet read by PgDuckDB) |
| ClickHouse | in Bexhoma | `s3` table function | S | medium |
| StarRocks, Doris | in Bexhoma / planned | external tables / catalogs on S3 | S–M | medium |
| DuckDB (embedded) | phase 4 | reads Parquet from S3 | with 4.3 | low |

**C. S3 for Bexhoma itself (infrastructure; does not change what is measured).**

| Use | Systems | Complexity | Importance |
|---|---|---|---|
| Datasets in S3 instead of (or next to) the `bexhoma-data` volume: shared across namespaces; loaders of ClickHouse, StarRocks, Doris can load from S3 in parallel | ClickBench, VectorDBBench, TPC data | M | medium |
| Snapshots of loaded databases: back up after loading, restore per experiment instead of reloading (saves hours at large scale factors) | built-in backup to S3: CockroachDB, TiDB, YugabyteDB, ClickHouse (in Bexhoma); OpenSearch, Weaviate, Qdrant, VictoriaMetrics (planned) | M per system | medium |
| Result archive: result folders in S3, e.g. as target of the publish bundle (`dev/plan-publish-bundle.md`) | all | S–M | medium |

No meaningful S3 use (at most backups via external tools): PostgreSQL, MySQL,
Citus, CedarDB, Cassandra, ScyllaDB, Redis, Valkey, Aerospike, MongoDB Community,
MonetDB, pgvector.

**Provider-neutral design**
- S3 is configuration, not a mount: the PVCs stay (for shared-data designs they
  become the local cache, metadata and log). No S3-backed PVCs (no POSIX
  semantics, no reliable `fsync`).
- One generic S3 block in `cluster.config`, used by all templates:
  `endpoint`, `region` (default `us-east-1`, many clients require one),
  `path_style` (true for Ceph and most self-hosted stores, false for AWS),
  `tls_verify` / optional CA bundle, `bucket` or bucket prefix, and a reference
  to a Kubernetes Secret with access key and secret key.
- Per-system mapping of these generic settings in the templates (each DBMS
  names them differently: ClickHouse storage config, StarRocks storage volume,
  DuckDB secret, MariaDB ColumnStore storage manager, ...). No provider-specific
  options in templates.
- Use only the core S3 API (GET/PUT/LIST/multipart/DELETE). If a system needs
  more (e.g. conditional writes), document it as a requirement on the store.
- **Two sources of buckets behind one interface** (decided 2026-12-24):
  `claim` = an `ObjectBucketClaim` where the cluster offers one (BHT; #1007), with
  generated bucket name and keys; `static` = configured endpoint, bucket and
  existing Secret, with a prefix per use (AWS, Garage, any other store; #1067).
  Templates see the same settings in both cases.
- **Bucket and PVC are a pair** (decided 2026-12-24), because StarRocks and
  ClickHouse keep metadata on the PVC that points to objects in the bucket. With
  `-rst`, both are named after the storage label and reused together, and `-rsr`
  removes both; if only one of them exists, the run is refused. Without `-rst`,
  both are removed with the SUT.
- Credentials come only from the Secret and never reach a log, a stored manifest
  or a stored script. `k8s/deploymenttemplate-StarRocksCluster.yml` prints all
  `SR_FE_*` variables to the pod log, so keys must not be passed that way.
- The dry-run check runs in a pod: the endpoint may be reachable only inside the
  cluster (as at BHT).
- Test against at least two implementations: Ceph (BHT) and one other
  S3-compatible store, so that Ceph-specific behaviour does not slip in.

**S3 at BHT (checked 2026-12-24)**
- Ceph 19.2.5, object gateway with 4 instances (limit 4 CPUs, 12 GiB each), plain
  HTTP inside the cluster; no endpoint outside the cluster is defined.
- Object data is erasure-coded (2+1), the bucket index is replicated (3). The data
  pool names no device class, and 63 of the 71 OSDs are HDDs, so it is mostly on
  HDD. Comparisons with the `nvme` class (replica 1, NVMe) therefore compare the
  storage hardware as well as the architecture; `cephcsi` (HDD, replica 3) is
  the closer block storage class.
- No quota on the pool or the namespace; quotas per bucket or user are not known.
- One claim gives one bucket: its key cannot create a second one (HTTP 400).
- Tested with aws-cli 2.44.8: PUT with default and SHA-256 checksum headers,
  multipart, range GET, LIST v2 with pagination, copy, multi-delete. Conditional
  writes (`If-None-Match`, `If-Match`) are enforced (HTTP 412).
- One small elbencho run (8 threads, 32 objects of 16 MiB; no benchmark): about
  60 MiB/s write, 300 MiB/s read.
- Gateway metrics are in Prometheus (`ceph_rgw_*`: requests, bytes and latency per
  operation), per gateway instance only, not per bucket or user.
- Still to ask the cluster admins: quotas, how much space may be used, and
  whether heavy load tests are allowed.

**Second S3 implementation (for compatibility tests)**
- Purpose: functional compatibility, not performance. It catches hidden
  dependencies on Ceph behaviour (path-style vs. virtual-host addressing,
  signatures, multipart uploads, list pagination, checksum headers).
- Deployed by Bexhoma like its other components: one pod with a PVC, started and
  deleted with the experiment; also usable in CI without the BHT cluster.
- Not for performance comparisons: an S3 store on a Ceph-backed PVC stacks S3 on
  Ceph block storage, so its numbers say little about either. Performance
  experiments use the real store (Ceph at BHT, AWS or another provider elsewhere).
- **Not MinIO**: the project stopped publishing community images in October 2025
  and archived its repository in April 2026; it would have to be built from
  unmaintained sources.
- **Decided 2026-12-24: Garage.** Its documentation lists multipart, LIST v2,
  multi-delete and path-style as implemented. Conditional writes and checksum
  headers are not mentioned there and have to be tested; RustFS is the fallback.
- Tested 2026-12-26 (v2.5.0, boto3 1.45.8): checksums (CRC32, SHA-1, SHA-256; a
  wrong one is refused), multipart, range, copy, paged lists, multi-delete and both
  ways to address a bucket work. **Conditional writes do not**: Garage ignores
  `If-None-Match` and `If-Match` and reports success. Bexhoma, ClickHouse and
  StarRocks as used here do not need them; a table format may.
- Implemented 2026-12-26 (#1068) as a third source `garage` in `object_stores`:
  one pod per experiment. Its Deployment owns its volume, its Secret and the
  SUTs' volumes (Kubernetes owner references), so nothing outlives it. CI job
  `s3-garage` runs `tests/test_garage.py` against the same image and configuration.
  Cluster runs with TPC-H SF1, `ClickHouseS3` and `StarRocksS3` in one Garage: all 22
  results identical, a second repetition reuses volumes and prefixes; also with the
  bucket as host name, and with a kept SUT until `stop -e`. Nothing was left behind.
- Candidates (images checked 2026-12-08):

| Store | Image | Licence | Fit |
|---|---|---|---|
| **Garage** (chosen) | `dxflrs/garage` (v2.5.0, 2026-10-24) | AGPL-3.0 | Lightweight single binary, maintained; implements a smaller subset of S3, which makes it a strict test of "core API only" |
| RustFS | `rustfs/rustfs` (1.0.7, 2026-11-26) | Apache-2.0 | Positioned as MinIO replacement, closest to MinIO behaviour; young project |
| SeaweedFS | `chrislusf/seaweedfs` | Apache-2.0 | Mature; S3 gateway in front of its own storage; heavier (master, volume, filer) |

**Measuring and monitoring**
- Measure and document the S3 store like a storage class (throughput, latency,
  small vs. large objects) with a provider-neutral S3 benchmark client, e.g. as
  part of the Hardware benchmark. With shared-data designs, S3 performance
  becomes part of the system under test.
- Primary metrics from the client side, which works with any store: the DBMS's
  own S3 counters where available (e.g. ClickHouse S3 profile events) and the
  pods' network traffic.
- Store-side metrics only as an optional add-on per provider (for Ceph: object
  gateway metrics, fits `dev/plan-ceph-pool-metrics.md`).
- Implemented 2026-12-24 (#1070): table "Object Storage I/O" (network, disk, S3
  counters of the DBMS) and the gateway metrics `ceph_rgw_*`; a definition says
  with `needs` that it needs object storage. The gateway counters have no label
  for the object store either, only the instance. ClickHouse has its counters;
  StarRocks gets them with #1071, when a shared-data setup shows their names.
- ClickHouse 26.8.34.13 with an S3 disk on Garage v2.1.0 (local, 2 million rows):
  `WriteBufferFromS3Bytes` 208.9 MB, 208.9 MB in the bucket, 209.4 MB sent by the
  container; `ReadBufferFromS3Bytes` 8.1 MB, 8.3 MB received. A second read came
  from the cache and added no S3 bytes.
- `ClickHouseS3` (#1072), cluster run with TPC-H SF3, local and S3, two repetitions:
  all 22 results identical, the second repetition reuses volume and bucket and
  starts with an empty cache. ClickHouse writes its merged configuration to the
  volume, so the keys are only in its environment (`use_environment_credentials`).
  The cache must be below `/var/lib/clickhouse/caches/`.
- ClickBench with 10 million rows, local and S3: 38 of 43 results identical, 5
  (Q22, Q33, Q39, Q40, Q41) differ in ties at `LIMIT`. Checksums over all rows and over
  the five results without `LIMIT` are identical. SSB SF3: 13 of 13 identical.
- Found on the way: the discovery of the application metrics (`-ma`) selects SUT pods
  by DBMS, not by experiment, so concurrent experiments with the same DBMS in one
  namespace get the sum of both.
- Cluster run on Ceph with `-xht s3 -mc` (two rounds of 3072 MiB written and
  read): pods sent 3082 and 3084 MiB, gateways counted 3077 and 3072 MiB in, 3075
  and 3089 MiB out. The pods' received bytes were too low (1527 and 2458 MiB): the
  last scrape was in the middle of GET, and a job pod's traffic after it is lost.
- Client for the S3 benchmark: elbencho (GPL-3.0). The release images include S3
  with LIST, custom endpoints, distributed mode and JSON/CSV output. Image tag
  `v3.4-3` stops with "Illegal instruction" on an EPYC 7352 node and runs on a
  Xeon 8570. The static binary of the same release runs on both, so the image of
  the Hardware benchmark contains that one (`-xht s3`, #1069, implemented
  2026-12-24). Several clients are several pods, not the distributed mode. Checked
  against Ceph and Garage v2.1.0; on a block volume elbencho agrees with fio
  within 6 % (4k random, 1M read) and 15 % (1M write). Open: larger runs against
  the object store at BHT, after asking the cluster admins.
- "Cold" gets a new meaning: data not yet in the local cache. Decided 2026-12-24:
  cold = the first run after a restart of the SUT with an empty cache. Open:
  whether every query gets its own cold run (much slower). Connects to the open
  cold-run question of ClickBench.
- StarRocks 4.1.8 shared-data (#1071), tested on Garage v2.1.0: works in the
  open-source image with path style, virtual host and a CA of its own (which must
  be in the certificates of the system and of Java). Keys come from the environment
  (`aws.s3.use_aws_sdk_default_behavior`); given to the storage volume, they would be
  stored in the catalog. The image writes `run_mode` only without a catalog, so the
  template writes it. Loading fills the cache, so only a restart makes a cold run.
  `datacache_disk_size = 0` keeps the cache in the read path: 1486 MB received
  for a 73 MB table; `skip_local_disk_cache` reads 79 MB. Checked at a proxy:
  `fslib_read_io_size_count` is the number of GET requests (82 of 82), but
  `fslib_write_io_size_count` is not that of PUT requests (4129 for 7).
- `StarRocksS3`, cluster run with TPC-H SF3, shared-nothing and shared-data, two
  repetitions: all 22 results identical, the second repetition reuses volume and
  bucket and starts with an empty cache. SSB SF3: 13 of 13 identical. ClickBench
  with 10 million rows: 36 of 43 identical, 7 differ in ties at `LIMIT` (Q18, Q22, Q32,
  Q33, Q39, Q40, Q41); checksums over all rows and over the seven results without
  `LIMIT` are identical.
- StarRocks: the mode (`run_mode`) cannot be changed after deployment, so
  shared-data needs its own template or DBMS entry. Path-style is
  `aws.s3.enable_path_style_access` of the storage volume (default `false`).
- Licences: the S3 features listed are part of the open-source editions as far
  as known (check per system, especially Doris storage-compute separation).
  StarRocks: the README of the Apache-2.0 repository names shared-data as a
  feature since 3.0, and the documentation marks storage volumes as `oss`.

---

## 5. Official container images

Checked on 2026-11-22 against the Docker Hub API
(`hub.docker.com/v2/repositories/<ns>/<repo>/tags`). "Official" means one of:
**DOI** = Docker Official Image (`library/…`), **Vendor** = published by the
project or vendor under its own namespace. "Latest release tag" is the newest
non-dev/non-RC tag seen; pin it (or newer) in the template.

### 5.1 Systems already in Bexhoma (images used today)

| System | Image in template | Kind |
|---|---|---|
| PostgreSQL | `postgres:18.6` | DOI |
| PgDuckDB | `pgduckdb/pgduckdb:18-v1.1.1` | Vendor |
| MySQL | `mysql:8.4.0`, `mysql:9.7.2` | DOI |
| MariaDB / ColumnStore | `mariadb:12.3.3` | DOI |
| MonetDB | `monetdb/monetdb:Dec2025-SP3` | Vendor |
| ClickHouse (+ cluster) | `clickhouse/clickhouse-server:26.8.34.13` | Vendor |
| CockroachDB | `cockroachdb/cockroach:v24.2.4` | Vendor (pre-licence-change release, §4.2) |
| TiDB | `pingcap/pd`, `pingcap/tikv`, `pingcap/tidb` `:v8.5.8` | Vendor |
| TiFlash (needed for HTAP) | `pingcap/tiflash:v8.5.8` — **exists**, same version as the rest | Vendor |
| YugabyteDB | via Helm chart (`yugabytedb/yugabyte`) | Vendor |
| Cassandra | `cassandra:5.0.9` | DOI |
| Redis | `redis:8.10.2` | DOI |
| Valkey | `valkey/valkey:9.1.3` | Vendor; with search module: `valkey/valkey-bundle` (9.2.0) |

### 5.2 New systems

| System | Official image | Kind | Latest release tag seen | Usable for Bexhoma? |
|---|---|---|---|---|
| **pgvector** | `pgvector/pgvector` | Vendor | `0.8.7-pg18-trixie` (2026-11-12) | ✅ drop-in for the PostgreSQL template |
| **Qdrant** | `qdrant/qdrant` | Vendor | `v1.20.2` (2026-11-16); also `-unprivileged`, `-gpu-amd` | ✅ |
| **Weaviate** | `semitechnologies/weaviate` | Vendor | `1.40.7` (2026-11-20) | ✅ — repo is flooded with preview/hash tags: always pin a plain `1.x.y` |
| **Milvus** | `milvusdb/milvus` | Vendor | `v2.6.27` (2026-11-06); `-gpu` variants | ✅ standalone with embedded etcd + local storage (§4.3); avoid `master-*`/`3.0-*` nightlies |
| **OpenSearch** | `opensearchproject/opensearch` | Vendor | `3.9.0`, `2.19.7` (2026-11-15) | ✅ |
| **Vespa** | `vespaengine/vespa` | Vendor | `8.751.13` (2026-09-07) | ✅ (one image for config, container and content nodes) |
| Chroma | `chromadb/chroma` | Vendor | `1.5.9` (2026-05-05); newer tags are `.dev` builds | ✅, but releases are sparse; pin `1.5.9` |
| Vald | `vdaas/vald-agent-ngt` (+ discoverer, gateway images) | Vendor | branch tags (`release-v1.8`), many PR tags | 🟡 usable, but several images and no clean semver tags on the first pages |
| LanceDB | — | — | no official server image found | ❌ embedded library only |
| **Apache Doris** | `apache/doris` | Vendor (ASF) | `fe-4.1.4`, `be-4.1.4`, `ms-4.1.4` (2026-09-11); `all-in-one-4.1.3` | ✅ separate FE/BE images fit two StatefulSets |
| Apache Pinot | `apachepinot/pinot` | Vendor (ASF project) | `1.5.0` (2026-11-19); JDK variants | ✅ — avoid `latest` (it is a 1.7.0 SNAPSHOT) |
| Apache Druid | `apache/druid` | Vendor (ASF) | `38.0.0` (2026-09-30) | ✅ (+ `zookeeper` DOI, metadata DB `postgres`) |
| DuckDB | `duckdb/duckdb` | Vendor | `2.0.0` (2026-10-21), `1.5.6` | ✅ for the embedded pattern (§4.1) |
| **ScyllaDB** | `scylladb/scylla` | Vendor | `2026.3.6`, `2026.2.11` (source-available); `6.2.3` (AGPL, 2025-02-09) still available | ✅ — licence choice decides the tag (§4.2) |
| **MongoDB** | `mongodb/mongodb-community-server` | Vendor (MongoDB Inc.) | `9.0.2-ubuntu2204` / `8.0.32` (2026-10-07) | ✅ prefer this over the DOI |
| MongoDB (alt.) | `mongo` | DOI (Docker-maintained) | `9.0.4`, `8.0.34` (2026-10-17) | ✅ alternative; slightly newer patch levels |
| Aerospike CE | `aerospike/aerospike-server` | Vendor | `8.2.0.2` (2026-11-20) | ✅ (enterprise is a separate repository) |
| FoundationDB | `foundationdb/foundationdb` | Vendor | `7.4.8` (2026-09-25) | ✅ image exists; not planned for other reasons |
| Neo4j CE | `neo4j` | DOI | `2026.07.1-community` (2026-08-25) | ✅ — pin a `-community` tag; `latest`/`enterprise` tags share the repo |
| Memgraph | `memgraph/memgraph` | Vendor | `3.14.0` (2026-10-21) | ✅ |
| JanusGraph | `janusgraph/janusgraph` | Vendor | `1.2.0` (2026-10-29) | ✅ |
| Apache HugeGraph | `hugegraph/hugegraph` | Vendor (ASF project) | `1.7.0` (2026-03-22); otherwise `latest`/CI tags | 🟡 few release tags, sparse updates |
| Kuzu | — | — | project archived (§4.3) | ❌ |
| TimescaleDB | `timescale/timescaledb` | Vendor | `2.30.2-pg18` and `2.30.2-pg18-oss` (2026-09-29) | ✅ — `-oss` = Apache-2.0 build, without TSL features; pick consciously |
| QuestDB | `questdb/questdb` | Vendor | `10.1.0` (2026-10-22) | ✅ |
| InfluxDB 3 Core | `influxdb` | DOI | `3.12.3-core` (2026-11-20); `1.12.4` for 1.x | ✅ — pin `-core`; `-enterprise` tags share the repo |
| VictoriaMetrics | `victoriametrics/victoria-metrics` (single), `victoriametrics/vmstorage` / `vminsert` / `vmselect` (cluster) | Vendor | `v1.156.0` (2026-11-09) | ✅ — avoid `-enterprise` tags |
| Apache Solr | `solr` | DOI | `10.1.0`, `9.11.0` (2026-11-20) | ✅ |

### 5.3 Supporting images

| Component | Image | Kind | Note |
|---|---|---|---|
| ZooKeeper (Pinot, Druid, Solr) | `zookeeper` | DOI | `3.9.5` (2026-09-26) |
| MinIO | — | — | ❌ no longer published (§4.3); second S3 store for tests: Garage, see §4.7 |
| etcd | not needed for Milvus standalone (embedded) | — | only for Milvus distributed |

**Result:** every system that is on the roadmap has an official image.
The only systems without a usable official image are LanceDB (embedded only) and
Kuzu (archived); both were already on "not planned". Weak spots are Vald and
HugeGraph (few clean release tags) and Chroma (sparse releases). One dependency,
MinIO, has lost its official image; the plan avoids it.

---

## 6. Roadmap

### Phase 1 — quick wins (≈ 2–3 weeks)
| # | Item | Complexity | Importance |
|---|---|---|---|
| 1.1 | ~~ClickBench on ClickHouse, MonetDB, PgDuckDB, MariaDB CS, CedarDB, PostgreSQL~~ | ✅ done | — |
| 1.2 | ~~ScyllaDB via Cassandra templates + YCSB~~ | ✅ done (`2026.4.0`, within 50 vCPUs) | — |

### Phase 2 — vector category (≈ 4–6 weeks)
| # | Item | Complexity | Importance |
|---|---|---|---|
| 2.1 | VectorDBBench benchmark folder + image + evaluator (recall) | L | high |
| 2.2 | pgvector, Qdrant, Milvus standalone, Weaviate | S → M each | high |
| 2.3 | Vector runs on existing SUTs (MariaDB, ClickHouse, Redis 8, Valkey via `valkey-bundle`) | S each | high (research question) |

### Phase 3 — breadth (≈ 6–10 weeks)
| # | Item | Complexity | Importance |
|---|---|---|---|
| 3.1 | ~~Aerospike~~ ✅ done. MongoDB Community (replica set, YCSB `mongodb` branch modelled on Aerospike's) | M | high |
| 3.2 | ~~ClickBench on StarRocks~~ | ✅ done | — |
| 3.2a | Apache Doris (FE/BE) with TPC-H, TPC-DS, SSB, ClickBench, starting from the StarRocks templates — tracked in GitHub issue #823 | M | medium |
| 3.3 | TiDB + TiFlash (`pingcap/tiflash:v8.5.8`): TPC-H and CH-benCHmark as HTAP experiment, then TiDB with VectorDBBench | M | high |
| 3.4 | VecBench (filtered search), after licence clarification | M | medium |
| 3.5 | OpenSearch (vector + search) | M | medium |
| 3.6 | Sysbench OLTP | M | medium |

### Phase 4 — new families (only if a research question needs them)
| # | Item | Complexity | Importance |
|---|---|---|---|
| 4.1 | TSBS + TimescaleDB, QuestDB, (InfluxDB, VictoriaMetrics) | L + S–M each | medium |
| 4.2 | Pinot, Druid (shared ZooKeeper) with SSB-flat, ClickBench | L each | medium–low |
| 4.3 | Embedded SUT pattern + standalone DuckDB | L | medium |
| 4.4 | Vespa, Milvus distributed | L | medium |
| 4.5 | LDBC SNB + Neo4j CE / Memgraph | XL | low |

### S3 track (independent of the phases)
Order (decided 2026-12-24): S.0b, S.0, S.0c, then S.2 (single node), then S.1; S.0a
alongside; S.3 after these; S.4 and S.5 later.

| # | Item | Complexity | Importance |
|---|---|---|---|
| S.0b | Generic S3 configuration, buckets from a claim or configured, paired with the PVC (#1067, #1007); implemented 2026-12-24 | M | high (prerequisite) |
| S.0c | Client-side S3 metrics, store-side metrics as an add-on (#1070); implemented 2026-12-24 | S–M | high (needed to read S.1–S.3) |
| S.0 | Measure and document the cluster's S3 (#1069): `-xht s3` in the Hardware benchmark; implemented 2026-12-24, larger runs open | S | high (prerequisite) |
| S.0a | Second S3 implementation (Garage) as a Bexhoma component for compatibility tests, incl. CI (#1068): implemented 2026-12-26 | S–M | high (prerequisite for "any S3") |
| S.1 | StarRocks shared-data vs. shared-nothing (TPC-H, SSB, ClickBench; cache size as factor) (#1071): DBMS `StarRocksS3`, single node; implemented 2026-12-25; cluster of several compute nodes (#1142): DBMS `StarRocksClusterS3`, implemented 2026-12-29, cluster runs open | M | high |
| S.2 | ClickHouse on an S3 disk vs. local storage (#1072): DBMS `ClickHouseS3`; implemented 2026-12-24, larger runs open | S–M | high |
| S.3 | PgDuckDB on Parquet in S3 vs. loaded tables (ClickBench) | S–M | high |
| S.4 | Snapshot/restore of loaded databases via S3 instead of reloading | M per system | medium |
| S.5 | Datasets and result archive in S3 | M | medium |

### Not planned
Kuzu (archived, no image), FoundationDB (operator-free setup cost vs. value),
Vald (operator-first, no VectorDBBench client, messy tags), Chroma/LanceDB (no
meaningful multi-node; LanceDB has no server image), JanusGraph/HugeGraph
(multi-backend, no graph workload), Solr (overlaps OpenSearch), ANN-Benchmarks as
a runner (datasets only), TPC-H on CockroachDB/YugabyteDB, VectorDBBench on
CockroachDB (needs ≥ 25.2) and MongoDB (needs `mongot`).

---

## 7. Open questions


1. ~~ScyllaDB: AGPL `6.2.3` or `2026.x`?~~ Decided: `2026.4.0` within a 50-vCPU budget (see §0.1).
2. CockroachDB: stay on `v24.2.4` (old licence, no conditions) or upgrade (conditions in §4.2)?
3. VecBench licence: ask the authors (ruc-datalab) before building an image.
4. Vector result reporting: Pareto front (recall × QPS) in the summary — new
   section or derived view?
5. Docker Hub: authenticated pull secret or pull-through cache for the cluster?
6. S3 at BHT (Ceph): quotas, usable space, and are heavy load tests allowed? The rest is answered in §4.7 (endpoint, claims in the own namespace); second implementation decided: Garage.
