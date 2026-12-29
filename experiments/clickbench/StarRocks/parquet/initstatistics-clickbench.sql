-- Benchmark-Experiment-Host-Manager | experiments/clickbench/StarRocks/parquet
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xis: no statistics are collected for a view on a Parquet file.
--          The only statement prints this note, so the step is visible in the log.

SELECT 'no statistics: hits is a view on a Parquet file' AS note;
