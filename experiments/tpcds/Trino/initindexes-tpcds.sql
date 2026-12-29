-- Benchmark-Experiment-Host-Manager | experiments/tpcds/Trino
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xii: Iceberg tables have no indexes; Trino skips files
--          and row groups by their minima and maxima. The only statement prints
--          this note, so the step is visible in the log.

SELECT 'no indexes in Trino' AS note;
