-- Benchmark-Experiment-Host-Manager | experiments/clickbench/StarRocks
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis: full statistics of hits for the cost-based
--          optimizer. Without it StarRocks collects statistics automatically in the
--          background after a load (sampled for large tables), so the first queries
--          may run before they are there. WITH SYNC MODE waits until the collection
--          is done. Not done by upstream ClickBench.

ANALYZE FULL TABLE hits WITH SYNC MODE;
