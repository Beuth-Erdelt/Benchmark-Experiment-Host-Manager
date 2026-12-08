-- Benchmark-Experiment-Host-Manager | experiments/ssb/ClickHouseCluster/distributed
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis on the ClickHouse cluster (distributed dimensions, -xdim distributed).
--          ClickHouse keeps no optimizer statistics to collect; the counterpart
--          of the other DBMS' ANALYZE is to merge the parts the load left
--          behind. First sends the rows the Distributed tables still hold, then
--          merges the tables of the shards (<name>_local, ON CLUSTER) and the
--          replicated tables (on the coordinator; alter_sync = 2 waits until
--          every replica has merged). No timeout for the distributed DDL: a
--          merge of a large table takes longer than the default 180 s.

SET distributed_ddl_task_timeout = -1;
SET alter_sync = 2;

SYSTEM FLUSH DISTRIBUTED customer;
SYSTEM FLUSH DISTRIBUTED supplier;
SYSTEM FLUSH DISTRIBUTED part;
SYSTEM FLUSH DISTRIBUTED dates;
SYSTEM FLUSH DISTRIBUTED lineorder;

OPTIMIZE TABLE customer_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE supplier_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE part_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE dates_local ON CLUSTER bexhoma FINAL;
OPTIMIZE TABLE lineorder_local ON CLUSTER bexhoma FINAL;
