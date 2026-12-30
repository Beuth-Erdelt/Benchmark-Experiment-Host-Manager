-- Benchmark-Experiment-Host-Manager | experiments/clickbench/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xii: the sort key of hits (initschema-clickbench.sql) is
--          Doris' prefix index, and every column gets zone maps; no secondary
--          indexes, as upstream. The only statement prints this note, so the step is
--          visible in the log.

SELECT 'no secondary indexes in Doris: the sort key is the prefix index' AS note;
