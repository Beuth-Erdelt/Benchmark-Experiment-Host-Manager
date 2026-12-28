-- Benchmark-Experiment-Host-Manager | experiments/clickbench/StarRocks/parquet
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder: loadData creates the database (clickbench) and runs this script in it.
--          The table and the view on the Parquet file need the address of the bucket, so a shell
--          script creates them (initdata-clickbench.sh, first post-load script).

SELECT 'the view hits on the Parquet file is created by initdata-clickbench.sh' AS note;
