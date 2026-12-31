# Benchmark-Experiment-Host-Manager | experiments/benchbase/chbenchmark/TiDB
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: Post-load, before checkschema-benchbase.sql: create the columnar
#          replicas (TiFlash) of all tables and wait until they are complete,
#          so the benchmark does not start while data is still copied from
#          TiKV. Not in initschema-benchbase.sql, because Benchbase creates the
#          tables itself, in the database of the JDBC configuration (test).
#          Nothing to do without replicas.
#          Runs in the SUT container. Fails after 30 minutes.

DATABASE=test
REPLICAS={tiflash_replica}
if [ "$REPLICAS" = "0" ]; then
    echo "no TiFlash replicas requested"
    exit 0
fi
MYSQL="mysql -P 4000 -h 127.0.0.1 -N -B"
TABLES="FROM information_schema.tables t LEFT JOIN information_schema.tiflash_replica r ON r.TABLE_SCHEMA = t.TABLE_SCHEMA AND r.TABLE_NAME = t.TABLE_NAME WHERE t.TABLE_SCHEMA = '$DATABASE' AND t.TABLE_TYPE = 'BASE TABLE'"
QUERY="SELECT COUNT(*) $TABLES AND (r.AVAILABLE = 0 OR r.PROGRESS < 1)"
$MYSQL -e "ALTER DATABASE $DATABASE SET TIFLASH REPLICA $REPLICAS"

# a table without a replica never becomes ready: ALTER ... SET TIFLASH REPLICA failed or did not run
missing=$($MYSQL -e "SELECT COUNT(*) $TABLES AND COALESCE(r.REPLICA_COUNT, 0) <> $REPLICAS")
if [ "$missing" != "0" ]; then
    echo "ERROR: $missing tables of $DATABASE do not have $REPLICAS TiFlash replica(s)" >&2
    exit 1
fi

echo "wait for TiFlash: $REPLICAS replica(s) per table of $DATABASE"
i=0
while [ $i -lt 360 ]; do
    pending=$($MYSQL -e "$QUERY")
    echo "$(date +%T) tables pending: $pending"
    if [ "$pending" = "0" ]; then
        echo "wait for TiFlash: done"
        exit 0
    fi
    i=$((i + 1))
    sleep 5
done
echo "ERROR: tables still pending after 30 minutes: $pending" >&2
exit 1
