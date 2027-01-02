-- Benchmark-Experiment-Host-Manager | experiments/tpch/TiDB
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Last post-load script, always run (also without -xii/-xic/-xis).
--          Reports cluster state, primary and foreign keys, sizes and the
--          columnar replicas (TiFlash). No COUNT(*) of the tables: it would read
--          the data into the caches before the benchmark. The loader compares
--          the rows TiDB reports for each LOAD DATA with the lines of the file.

SELECT tidb_version();

SELECT * FROM information_schema.cluster_info;

SELECT * FROM INFORMATION_SCHEMA.TIKV_STORE_STATUS;

-- Primary and foreign keys per table (8 primary keys; with -xic 9 foreign keys)
SELECT TABLE_NAME, CONSTRAINT_TYPE, COUNT(*) AS constraint_count
FROM information_schema.TABLE_CONSTRAINTS
WHERE CONSTRAINT_SCHEMA = 'tpch'
  AND CONSTRAINT_TYPE IN ('PRIMARY KEY', 'FOREIGN KEY')
GROUP BY TABLE_NAME, CONSTRAINT_TYPE
ORDER BY TABLE_NAME, CONSTRAINT_TYPE;

-- Rows and sizes of the row store (estimates from the statistics, 0 without them)
SELECT table_name, table_rows,
       ROUND(data_length / 1024 / 1024)  AS data_mib,
       ROUND(index_length / 1024 / 1024) AS index_mib
FROM information_schema.tables
WHERE table_schema = 'tpch'
ORDER BY data_length + index_length DESC;

-- Columnar replicas (TiFlash), empty without TiFlash
SELECT * FROM INFORMATION_SCHEMA.TIFLASH_REPLICA;
