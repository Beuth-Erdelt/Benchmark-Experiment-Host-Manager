# TPC-H images

Two-phase pipeline: a generator pod creates flat files on disk, then one or more
loader pods read those files and insert them into a target DBMS.

## Directory layout

```
images/tpch/
├── generator/
│   ├── Dockerfile         — generator image
│   ├── generator.sh       — generates .tbl files via dbgen
│   ├── dbgen              — pre-compiled TPC-H generator binary (not in git)
│   ├── dists.dss          — dbgen distribution file
│   └── README.md          — environment variable reference + execution flow
├── loader_postgresql/
│   ├── Dockerfile         — PostgreSQL loader image
│   ├── loader.sh          — loads .tbl via psql \COPY
│   └── README.md          — environment variable reference + execution flow
├── loader_mysql/
│   ├── Dockerfile         — MySQL loader image
│   ├── loader.sh          — loads .tbl via mysql LOAD DATA LOCAL INFILE
│   └── README.md          — environment variable reference + execution flow
├── loader_mariadb/
│   ├── Dockerfile         — MariaDB loader image
│   ├── loader.sh          — loads .tbl via mysql LOAD DATA LOCAL INFILE
│   └── README.md          — environment variable reference + execution flow
├── loader_monetdb/
│   ├── Dockerfile         — MonetDB loader image
│   ├── loader.sh          — loads .tbl via mclient COPY FROM STDIN
│   └── README.md          — environment variable reference + execution flow
├── loader_sqlserver/
│   ├── Dockerfile         — SQL Server loader image (ubuntu:22.04, no Microsoft software)
│   ├── install-tools.sh   — installs msodbcsql18 and mssql-tools18 at the start
│   ├── loader.sh          — loads .tbl via bcp
│   └── README.md          — environment variable reference + execution flow
├── loader_oracle/
│   ├── Dockerfile         — Oracle loader image (oraclelinux:9-slim + Instant Client)
│   ├── loader.sh          — loads .tbl via SQL*Loader
│   ├── ctl/               — SQL*Loader control files, one per table
│   └── README.md          — environment variable reference + execution flow
├── loader_db2/
│   ├── Dockerfile         — Db2 loader image (python:3.12-slim, no IBM software)
│   ├── install-driver.sh  — installs ibm_db (IBM's CLI driver) from PyPI at the start
│   ├── loader.sh          — loads .tbl via load.py
│   ├── load.py            — remote external table insert, one transaction per chunk
│   └── README.md          — environment variable reference + execution flow
├── loader_trino/
│   ├── Dockerfile         — Trino loader image
│   ├── loader.sh          — INSERT ... SELECT from Trino's built-in generator, no files
│   └── README.md          — environment variable reference + execution flow
└── README.md              — this file
```

Environment variables for each image are documented in that image's own README.
This file covers the shared pipeline design and decisions that apply across all
of them.

---

## Key design decisions

| Decision | Reason |
|---|---|
| Generator writes `/tmp/tpch/BEXHOMA_CHILD` | Loaders run in the same pod after the generator; this file is how the loader knows its partition index without querying Redis again |
| `nation` and `region` only loaded by pod 1 | These are reference tables (small, non-partitioned); loading them from multiple pods would cause duplicate key errors |
| `TRANSFORM_RAW_DATA` strips trailing `|` in generator | dbgen appends a trailing delimiter; stripping it at generation time avoids needing it in every loader variant |
| MySQL/MariaDB loaders override BEXHOMA_DATABASE with BEXHOMA_VOLUME | MySQL needs the database name from a separate Bexhoma volume variable that differs from the generic BEXHOMA_DATABASE |
| PostgreSQL loader has full multi-tenant support | TPC-H is used in schema/database isolation experiments; MySQL/MariaDB/MonetDB loaders do not have this |

## Per-DBMS loader differences

| DBMS | Tool | Special handling |
|---|---|---|
| PostgreSQL | `psql \COPY` | Multi-tenancy; `PGOPTIONS --search_path` for schema isolation |
| MySQL | `mysql LOAD DATA LOCAL INFILE` | BEXHOMA_DATABASE=$BEXHOMA_VOLUME; per-table column mapping with NULLIF |
| MariaDB | `mysql LOAD DATA LOCAL INFILE` | BEXHOMA_DATABASE=$BEXHOMA_VOLUME; same column mapping |
| MonetDB | `mclient COPY N RECORDS INTO ... FROM STDIN` | Writes `.monetdb` credentials file; retries on worker thread errors |
| SQL Server | `bcp ... in` (mssql-tools18) | One transaction per file, `TABLOCK`; schema `dbo` unless `BEXHOMA_SCHEMA`; retries only on connection errors |
| Oracle | `sqlldr` (Instant Client tools) | Conventional path, one commit per 50000 rows, `errors=0`; schema `BEXHOMA_DATABASE` unless `BEXHOMA_SCHEMA`; retries only on connection errors |
| Db2 | `load.py` (`ibm_db`, IBM Data Server Driver for ODBC and CLI, installed from PyPI at the start) | Remote external table (`INSERT ... SELECT * FROM EXTERNAL ... REMOTESOURCE 'YES'`), one transaction per chunk of 20000 lines, `MAXERRORS 1`; default schema of the user unless `BEXHOMA_SCHEMA`; retries a chunk only on connection errors and deadlock rollbacks (`40001`) |
| Trino | `curl` (REST protocol) | No generator pod and no files: `INSERT ... SELECT` from Trino's built-in generator, one pod only, no retry |

## Style conventions

- **Dockerfiles**: `ENV KEY=value` form, grouped by concern with section headers.
- **Shell scripts**: Section banners use `#### Title ####`.
- **READMEs**: One entry per ENV, grouped by concern, one file per generator/loader
  subfolder, each including that image's own execution flow.
