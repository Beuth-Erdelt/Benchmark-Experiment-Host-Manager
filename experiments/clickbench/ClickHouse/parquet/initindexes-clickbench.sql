-- Benchmark-Experiment-Host-Manager | experiments/clickbench/ClickHouse/parquet
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xii: a table on a Parquet file has no indexes.
--          The only statement prints this note, so the step is visible in the log.

SELECT 'no indexes: hits is a table on a Parquet file' AS note;
