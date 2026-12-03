-- Benchmark-Experiment-Host-Manager | experiments/clickbench/ClickHouse
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis. ClickHouse keeps no optimizer statistics to
--          collect; the counterpart is to merge the parts the load left behind.
--          Not done by upstream ClickBench.

OPTIMIZE TABLE hits FINAL;
