-- Benchmark-Experiment-Host-Manager | experiments/ssb/Citus/distributed
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Collect table statistics after data loading (-xis). ANALYZE of a
--          distributed or reference table is passed on to its shards.

ANALYZE VERBOSE public.customer;
ANALYZE VERBOSE public.supplier;
ANALYZE VERBOSE public.part;
ANALYZE VERBOSE public.dates;
ANALYZE VERBOSE public.lineorder;
