-- Benchmark-Experiment-Host-Manager | experiments/ssb/MariaDBCS
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Collect table statistics after data loading (-xis).

ANALYZE TABLE ssb.lineorder_flat;
