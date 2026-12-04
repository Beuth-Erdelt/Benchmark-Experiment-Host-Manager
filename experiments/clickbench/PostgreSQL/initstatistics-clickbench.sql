-- Benchmark-Experiment-Host-Manager | experiments/clickbench/PostgreSQL
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Collect statistics of hits after data loading (-xis); upstream runs
--          VACUUM ANALYZE after the load.

VACUUM VERBOSE ANALYZE public.hits;
