-- Benchmark-Experiment-Host-Manager | experiments/tpch/StarRocks
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xii: the sort key of each table
--          (initschema-tpch.sql) is StarRocks' prefix index, and every column
--          gets zone maps; secondary indexes (bloom filter, bitmap) are not
--          used. The only statement prints this note, so the step is visible
--          in the log.

SELECT 'no secondary indexes in StarRocks: the sort key is the prefix index' AS note;
