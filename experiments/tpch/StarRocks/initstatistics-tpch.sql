-- Benchmark-Experiment-Host-Manager | experiments/tpch/StarRocks
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis: full statistics of every table for the
--          cost-based optimizer. Without it StarRocks collects statistics
--          automatically in the background after a load (sampled for large
--          tables), so the first queries may run before they are there.
--          WITH SYNC MODE waits until the collection is done.

ANALYZE FULL TABLE nation WITH SYNC MODE;
ANALYZE FULL TABLE region WITH SYNC MODE;
ANALYZE FULL TABLE part WITH SYNC MODE;
ANALYZE FULL TABLE supplier WITH SYNC MODE;
ANALYZE FULL TABLE partsupp WITH SYNC MODE;
ANALYZE FULL TABLE customer WITH SYNC MODE;
ANALYZE FULL TABLE orders WITH SYNC MODE;
ANALYZE FULL TABLE lineitem WITH SYNC MODE;
