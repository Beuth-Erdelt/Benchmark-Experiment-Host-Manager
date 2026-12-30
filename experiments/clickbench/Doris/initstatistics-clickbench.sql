-- Benchmark-Experiment-Host-Manager | experiments/clickbench/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis: full statistics of hits for the cost-based
--          optimizer. Without it Doris collects statistics automatically in the
--          background after a load (sampled for large tables), so the first queries
--          may run before they are there. WITH SYNC waits until the collection is
--          done. Not done by upstream ClickBench.

ANALYZE TABLE hits WITH SYNC;
