-- Benchmark-Experiment-Host-Manager | experiments/tpcds/StarRocks
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xic: StarRocks checks no keys. Its
--          unique_constraints / foreign_key_constraints are unchecked hints for
--          table pruning (off by default, and the TPC-DS queries use columns of
--          every joined table) and materialized view rewrites. The sort key of
--          each table is set at creation (initschema-tpcds.sql). The only statement prints
--          this note, so the step is visible in the log.

SELECT 'no constraints in StarRocks: -xic has nothing to do' AS note;
