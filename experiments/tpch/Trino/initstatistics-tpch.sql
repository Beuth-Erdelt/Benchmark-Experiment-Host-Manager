-- Benchmark-Experiment-Host-Manager | experiments/tpch/Trino
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis: statistics of every table for the cost-based
--          optimizer. Trino also collects them while it writes a table, so they
--          exist without this step, too.

ANALYZE nation;
ANALYZE region;
ANALYZE part;
ANALYZE supplier;
ANALYZE partsupp;
ANALYZE customer;
ANALYZE orders;
ANALYZE lineitem;
