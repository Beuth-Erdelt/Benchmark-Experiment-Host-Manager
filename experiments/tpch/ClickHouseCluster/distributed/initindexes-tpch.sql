-- Benchmark-Experiment-Host-Manager | experiments/tpch/ClickHouseCluster/distributed
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xii: the sorting key of each MergeTree table
--          (initschema-tpch.sql) is ClickHouse's primary index; secondary
--          (data-skipping) indexes are not used. The only statement prints this
--          note, so the step is visible in the log.

SELECT 'no secondary indexes in ClickHouse: the sorting key is the primary index' AS note;
