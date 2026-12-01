-- Benchmark-Experiment-Host-Manager | experiments/clickbench/ClickHouse
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xii: the primary key of the MergeTree table is
--          ClickHouse's index; no secondary indexes, as upstream.

SELECT 'no secondary indexes in ClickHouse: the sorting key is the primary index' AS note;
