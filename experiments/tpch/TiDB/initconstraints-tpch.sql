-- Benchmark-Experiment-Host-Manager | experiments/tpch/TiDB
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Add foreign key constraints to TPC-H tables, the same as for MySQL.
--          Run after data has been loaded. foreign_key_checks is off for this
--          session only, so the rows are not validated. TiDB creates the index
--          a foreign key needs if initindexes-tpch.sql did not.

SET SESSION foreign_key_checks = 0;

-- supplier->nation FK not applied: not required by the TPC-H query workload

ALTER TABLE tpch.nation
    ADD FOREIGN KEY (n_regionkey) REFERENCES tpch.region(r_regionkey);

ALTER TABLE tpch.partsupp
    ADD FOREIGN KEY (ps_suppkey) REFERENCES tpch.supplier(s_suppkey),
    ADD FOREIGN KEY (ps_partkey) REFERENCES tpch.part(p_partkey);

ALTER TABLE tpch.customer
    ADD FOREIGN KEY (c_nationkey) REFERENCES tpch.nation(n_nationkey);

ALTER TABLE tpch.orders
    ADD FOREIGN KEY (o_custkey)   REFERENCES tpch.customer(c_custkey);

ALTER TABLE tpch.lineitem
    ADD FOREIGN KEY (l_orderkey)           REFERENCES tpch.orders(o_orderkey),
    ADD FOREIGN KEY (l_partkey)            REFERENCES tpch.part(p_partkey),
    ADD FOREIGN KEY (l_suppkey)            REFERENCES tpch.supplier(s_suppkey),
    ADD FOREIGN KEY (l_partkey, l_suppkey) REFERENCES tpch.partsupp(ps_partkey, ps_suppkey);
