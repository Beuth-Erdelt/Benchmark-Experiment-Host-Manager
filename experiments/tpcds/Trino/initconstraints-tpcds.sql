-- Benchmark-Experiment-Host-Manager | experiments/tpcds/Trino
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xic: Iceberg tables have no keys. NOT NULL is set at
--          creation. The only statement prints this note, so the step is visible
--          in the log.

SELECT 'no constraints in Trino: -xic has nothing to do' AS note;
