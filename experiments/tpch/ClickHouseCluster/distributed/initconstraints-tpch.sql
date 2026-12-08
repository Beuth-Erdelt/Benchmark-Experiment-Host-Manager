-- Benchmark-Experiment-Host-Manager | experiments/tpch/ClickHouseCluster/distributed
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Placeholder for -xic: ClickHouse has no primary or foreign keys
--          (CHECK constraints apply only to rows inserted after them). The
--          only statement prints this note, so the step is visible in the log.

SELECT 'no constraints in ClickHouse: -xic has nothing to do' AS note;
