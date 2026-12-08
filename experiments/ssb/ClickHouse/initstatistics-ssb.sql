-- Benchmark-Experiment-Host-Manager | experiments/ssb/ClickHouse
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Post-load step of -xis. ClickHouse keeps no optimizer statistics
--          to collect; the counterpart of the other DBMS' ANALYZE is to merge
--          the parts the load left behind, so the queries read one part per
--          table (partition) and the data is in its final sorted form.
--          OPTIMIZE ... FINAL waits until the merge is done.

OPTIMIZE TABLE customer FINAL;
OPTIMIZE TABLE supplier FINAL;
OPTIMIZE TABLE part FINAL;
OPTIMIZE TABLE dates FINAL;
OPTIMIZE TABLE lineorder FINAL;
