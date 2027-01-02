-- Benchmark-Experiment-Host-Manager | experiments/tpch/TiDB
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Create indexes on foreign key columns to support join operations
--          in TPC-H queries. Run after data loading. The same as for MySQL,
--          without the indexes on lineitem(l_orderkey) and
--          partsupp(ps_partkey): they are the first columns of the clustered
--          primary keys, so TiDB reads such ranges from the table itself.

CREATE INDEX n_r  ON tpch.nation   (n_regionkey);
CREATE INDEX c_n  ON tpch.customer (c_nationkey);
CREATE INDEX ps_s ON tpch.partsupp (ps_suppkey);
CREATE INDEX o_c  ON tpch.orders   (o_custkey);
CREATE INDEX l_ps ON tpch.lineitem (l_partkey, l_suppkey);
