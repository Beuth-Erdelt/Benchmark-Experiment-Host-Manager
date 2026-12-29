#!/bin/bash

######################## Wait for the other pods ########################
# The same in every script (tests/test_pod_scripts.py compares the copies).
bexhoma_wait_for_pods() {
    # bexhoma_wait_for_pods <counter> <what>: check in at a Redis counter and wait until all pods did.
    # Gives up when the counter cannot be read for BEXHOMA_COUNTER_TIMEOUT seconds (Redis gone or
    # restarted): it never comes back. Waiting for slow pods has no limit here, bexhoma watches that.
    local _reply _limit="${BEXHOMA_COUNTER_TIMEOUT:-900}" _readable=$SECONDS
    while : ; do
        _reply="$(redis-cli -h 'bexhoma-messagequeue' decr "$1" 2>&1)"
        echo "$_reply"
        # only without a connection it is certain that the counter was not changed
        [[ "$_reply" == *"Could not connect"* ]] || break
        if test $((SECONDS - _readable)) -ge "$_limit"
        then
            echo "FATAL: counter $1 not reachable for $_limit seconds"
            exit 1
        fi
        sleep 1
    done
    while : ; do
        PODS_MISSING="$(redis-cli -h 'bexhoma-messagequeue' get "$1")"
        echo "Pods still missing in $2: $PODS_MISSING"
        if [[ "$PODS_MISSING" =~ ^-?[0-9]+$ ]]
        then
            _readable=$SECONDS
            if test "$PODS_MISSING" -le 0
            then
                echo "OK, all pods in $2 are ready."
                break
            fi
        elif test $((SECONDS - _readable)) -ge "$_limit"
        then
            echo "FATAL: counter $1 not readable for $_limit seconds"
            exit 1
        fi
        sleep 1
    done
}

######################## Start timing ########################
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS
bexhoma_start_epoch=$(date -u +%s)

######################## Show general parameters ########################
# MariaDB uses BEXHOMA_VOLUME as the database name
BEXHOMA_DATABASE=$BEXHOMA_VOLUME
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_HOST:$BEXHOMA_HOST"
echo "BEXHOMA_PORT:$BEXHOMA_PORT"
echo "SF:$SF"
echo "TPCH_REFRESH_STREAMS:$TPCH_REFRESH_STREAMS"
echo "TPCH_REFRESH_STREAM_OFFSET:$TPCH_REFRESH_STREAM_OFFSET"

######################## Compute set range ########################
FIRST_SET=$((TPCH_REFRESH_STREAM_OFFSET + 1))
LAST_SET=$((TPCH_REFRESH_STREAM_OFFSET + TPCH_REFRESH_STREAMS))
echo "Applying refresh sets $FIRST_SET to $LAST_SET"

######################## Destination of raw data ########################
if test $STORE_RAW_DATA -gt 0
then
    destination_raw=/bexhoma-data/tpch-refresh/SF$SF
else
    destination_raw=/tmp/tpch-refresh/SF$SF
fi
echo "destination_raw:$destination_raw"
cd $destination_raw

######################## Show refresh files ########################
echo "Found these refresh files:"
ls $destination_raw -lh

######################## MariaDB connection options ########################
MYSQL_OPTS="-h $BEXHOMA_HOST -P $BEXHOMA_PORT -u $BEXHOMA_USER -p$BEXHOMA_PASSWORD --local-infile=1"

######################## Engine of the RF2 key table ########################
# the engine of lineitem (InnoDB, Columnstore, ...); empty: server default
LINEITEM_ENGINE=$(mysql $MYSQL_OPTS --batch --skip-column-names -e \
    "SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA='$BEXHOMA_DATABASE' AND TABLE_NAME='lineitem'")
KEYS_ENGINE=${LINEITEM_ENGINE:+ENGINE=$LINEITEM_ENGINE}
echo "LINEITEM_ENGINE:$LINEITEM_ENGINE"

######################## Wait until all pods of job are ready ########################
echo "Decrementing job counter bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT" "job"

######################## Wait until all pods of round are ready ########################
echo "Decrementing round counter bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT" "round"

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Apply RF1 and RF2 for each refresh set ########################
######################## Result per unit (#848) ########################
# one BEXHOMA_INGEST line per statement; a failed one fails the pod at the end
FAILED_UNITS=""
ingest_result() {
    # $1 unit, $2 expected rows (empty: not known), $3 reported rows, $4 exit code of the client
    if [ "$4" -eq 0 ] && { [ -z "$2" ] || [ "$2" == "$3" ]; }
    then
        echo "BEXHOMA_INGEST:$1:$2:$3:ok"
    else
        echo "Refresh failed at $1 (exit code $4, expected ${2:-?} rows, reported ${3:-none})"
        echo "BEXHOMA_INGEST:$1:$2:$3:failed"
        FAILED_UNITS="$FAILED_UNITS $1"
    fi
}

for K in $(seq $FIRST_SET $LAST_SET); do
    echo "============================"
    echo "Applying refresh set $K"

    #### RF1: insert new orders and lineitems ####
    # ROW_COUNT() is the number of rows LOAD DATA inserted (skipped rows lower it)
    echo "RF1: inserting orders.tbl.u$K"
    expected=$(wc -l < "$destination_raw/orders.tbl.u$K")
    mysql $MYSQL_OPTS --batch --skip-column-names $BEXHOMA_DATABASE -e \
        "LOAD DATA LOCAL INFILE '$destination_raw/orders.tbl.u$K'
         INTO TABLE orders FIELDS TERMINATED BY '|'
         (@o_orderkey, @o_custkey, @o_orderstatus, @o_totalprice, @o_orderdate,
          @o_orderpriority, @o_clerk, @o_shippriority, @o_comment)
         SET o_orderkey=NULLIF(@o_orderkey,''), o_custkey=NULLIF(@o_custkey,''),
             o_orderstatus=NULLIF(@o_orderstatus,''), o_totalprice=NULLIF(@o_totalprice,''),
             o_orderdate=NULLIF(@o_orderdate,''), o_orderpriority=NULLIF(@o_orderpriority,''),
             o_clerk=NULLIF(@o_clerk,''), o_shippriority=NULLIF(@o_shippriority,''),
             o_comment=NULLIF(@o_comment,'');
         SELECT ROW_COUNT();" &> /tmp/OUTPUT.txt
    RC=$?
    cat /tmp/OUTPUT.txt
    reported=$(grep -xE '[0-9]+' /tmp/OUTPUT.txt | head -1)
    ingest_result "rf1-orders-$K" "$expected" "$reported" $RC

    echo "RF1: inserting lineitem.tbl.u$K"
    expected=$(wc -l < "$destination_raw/lineitem.tbl.u$K")
    mysql $MYSQL_OPTS --batch --skip-column-names $BEXHOMA_DATABASE -e \
        "LOAD DATA LOCAL INFILE '$destination_raw/lineitem.tbl.u$K'
         INTO TABLE lineitem FIELDS TERMINATED BY '|'
         (@l_orderkey, @l_partkey, @l_suppkey, @l_linenumber, @l_quantity,
          @l_extendedprice, @l_discount, @l_tax, @l_returnflag, @l_linestatus,
          @l_shipdate, @l_commitdate, @l_receiptdate, @l_shipinstruct,
          @l_shipmode, @l_comment)
         SET l_orderkey=NULLIF(@l_orderkey,''), l_partkey=NULLIF(@l_partkey,''),
             l_suppkey=NULLIF(@l_suppkey,''), l_linenumber=NULLIF(@l_linenumber,''),
             l_quantity=NULLIF(@l_quantity,''), l_extendedprice=NULLIF(@l_extendedprice,''),
             l_discount=NULLIF(@l_discount,''), l_tax=NULLIF(@l_tax,''),
             l_returnflag=NULLIF(@l_returnflag,''), l_linestatus=NULLIF(@l_linestatus,''),
             l_shipdate=NULLIF(@l_shipdate,''), l_commitdate=NULLIF(@l_commitdate,''),
             l_receiptdate=NULLIF(@l_receiptdate,''), l_shipinstruct=NULLIF(@l_shipinstruct,''),
             l_shipmode=NULLIF(@l_shipmode,''), l_comment=NULLIF(@l_comment,'');
         SELECT ROW_COUNT();" &> /tmp/OUTPUT.txt
    RC=$?
    cat /tmp/OUTPUT.txt
    reported=$(grep -xE '[0-9]+' /tmp/OUTPUT.txt | head -1)
    ingest_result "rf1-lineitem-$K" "$expected" "$reported" $RC

    #### RF2: delete orders identified in delete file ####
    # no expected count: a set applied again (reused volume) deletes nothing;
    # the client stops at the first error and exits 1
    # ROW_COUNT() prints the rows each DELETE removed (session value, reads no table)
    # The key table is a regular table in the engine of lineitem: ColumnStore runs a join with a
    # table of another engine (a TEMPORARY table is never ColumnStore) as a cross-engine join, which
    # needs credentials in Columnstore.xml and cannot see the temporary tables of this session.
    # One table per set, dropped first in case a failed run left it behind.
    echo "RF2: deleting rows from delete.$K"
    KEYS_TABLE=_tpch_refresh_delete_$K
    mysql $MYSQL_OPTS $BEXHOMA_DATABASE &> /tmp/OUTPUT.txt <<SQL
DROP TABLE IF EXISTS $KEYS_TABLE;
CREATE TABLE $KEYS_TABLE (orderkey BIGINT) $KEYS_ENGINE;
LOAD DATA LOCAL INFILE '$destination_raw/delete.$K'
    INTO TABLE $KEYS_TABLE FIELDS TERMINATED BY '\n';
DELETE l FROM lineitem l WHERE l.l_orderkey IN (SELECT orderkey FROM $KEYS_TABLE);
SELECT ROW_COUNT() AS lineitem_deleted;
DELETE o FROM orders o WHERE o.o_orderkey IN (SELECT orderkey FROM $KEYS_TABLE);
SELECT ROW_COUNT() AS orders_deleted;
DROP TABLE $KEYS_TABLE;
SQL
    RC=$?
    cat /tmp/OUTPUT.txt
    ingest_result "rf2-$K" "" "" $RC

    echo "Refresh set $K done"
done

######################## End measurement of time ########################
bexhoma_end_epoch=$(date -u +%s)
SECONDS_END_SCRIPT=$SECONDS
DURATION_SCRIPT=$((SECONDS_END_SCRIPT-SECONDS_START_SCRIPT))

echo "Refresh stream done"
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
echo "Duration $DURATION_SCRIPT seconds (script total)"
echo "BEXHOMA_DURATION:$DURATION_SCRIPT"
echo "BEXHOMA_START:$bexhoma_start_epoch"
echo "BEXHOMA_END:$bexhoma_end_epoch"

######################## Parameters summary ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_HOST:$BEXHOMA_HOST"
echo "BEXHOMA_PORT:$BEXHOMA_PORT"
echo "SF:$SF"
echo "TPCH_REFRESH_STREAMS:$TPCH_REFRESH_STREAMS"
echo "TPCH_REFRESH_STREAM_OFFSET:$TPCH_REFRESH_STREAM_OFFSET"
echo "destination_raw:$destination_raw"

######################## Exit ########################
if test -n "$FAILED_UNITS"
then
    echo "Refresh stream failed:$FAILED_UNITS"
    exit 1
fi
exit 0
