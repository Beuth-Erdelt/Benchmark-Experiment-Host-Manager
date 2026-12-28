-- Benchmark-Experiment-Host-Manager | experiments/tpcds/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xic: Doris checks no keys. Its
--          unique_constraints / foreign_key_constraints are unchecked hints for
--          table pruning (off by default, and the TPC-DS queries use columns of
--          every joined table) and materialized view rewrites. The sort key of
--          each table is set at creation (initschema-tpcds.sql). The only statement prints
--          this note, so the step is visible in the log.

SELECT 'no constraints in Doris: -xic has nothing to do' AS note;
