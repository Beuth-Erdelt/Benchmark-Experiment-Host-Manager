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

######################## Show general parameters ########################
BEXHOMA_DATABASE=$BEXHOMA_VOLUME
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"

######################## Show more parameters ########################
BEXHOMA_CHILD=$(cat /tmp/tpch/BEXHOMA_CHILD )
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"

######################## Data-job suffix for parallel-loading-job keys ########################
# Always set by Python, even for a single loader entry — no conditional needed.
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"

######################## Read per-pod config from Redis ########################
BEXHOMA_POD_CONFIG_KEY="bexhoma-loading-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_DATA_JOB-config-$BEXHOMA_CHILD"
echo "Querying per-pod config at $BEXHOMA_POD_CONFIG_KEY"
BEXHOMA_POD_CONFIG_JSON="$(redis-cli -h 'bexhoma-messagequeue' get "$BEXHOMA_POD_CONFIG_KEY")"
if [ -z "$BEXHOMA_POD_CONFIG_JSON" ] || [ "$BEXHOMA_POD_CONFIG_JSON" = "nil" ]; then
    echo "No per-pod config found in Redis."
else
    eval "$(echo "$BEXHOMA_POD_CONFIG_JSON" \
      | tr -d '{}' \
      | tr ',' '\n' \
      | awk 'BEGIN{FS="\""} NF>=4 && $2!="" {print "export BEXHOMA_POD_"$2"=\""$4"\""; print "echo \"BEXHOMA_POD_"$2"="$4"\""}')"
fi

######################## Destination of raw data ########################
if test $STORE_RAW_DATA -gt 0
then
    # store in (distributed) file system
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        destination_raw=/bexhoma-data/tpch/SF$SF/$BEXHOMA_NUM_PODS/$BEXHOMA_CHILD
    else
        destination_raw=/bexhoma-data/tpch/SF$SF
    fi
else
    # only store locally, same folders as the generator
    if test $BEXHOMA_NUM_PODS -gt 1
    then
        destination_raw=/tmp/tpch/SF$SF/$BEXHOMA_NUM_PODS/$BEXHOMA_CHILD
    else
        destination_raw=/tmp/tpch/SF$SF
    fi
fi
echo "destination_raw:$destination_raw"
cd $destination_raw

######################## Show generated files ########################
echo "Found these files:"
ls $destination_raw/*tbl* -lh

######################## Fail if there is nothing to load ########################
# Before waiting for the other pods, so no pod loads a part of the data
shopt -s nullglob
raw_files=("$destination_raw"/*tbl*)
shopt -u nullglob
if [ ${#raw_files[@]} -eq 0 ]; then
    echo "FATAL: no files to load in $destination_raw"
    exit 1
fi

######################## Wait until all pods of job are ready ########################
if test $BEXHOMA_SYNCH_LOAD -gt 0
then
    echo "Decrementing job counter bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB"
    bexhoma_wait_for_pods "bexhoma-loader-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-$BEXHOMA_DATA_JOB" "job"
fi

######################## Wait until all pods of round are ready ########################
if test $BEXHOMA_SYNCH_LOAD -gt 0
then
    echo "Decrementing round counter bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
    bexhoma_wait_for_pods "bexhoma-loader-podcount-round-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT" "round"
fi

######################## Wait until all pods of experiment are ready ########################
if [ "$BEXHOMA_TENANT_BY" = "container" ]; then
    if test $BEXHOMA_SYNCH_LOAD -gt 0
    then
        echo "Decrementing experiment counter bexhoma-loader-podcount-exp-$BEXHOMA_EXPERIMENT"
        bexhoma_wait_for_pods "bexhoma-loader-podcount-exp-$BEXHOMA_EXPERIMENT" "experiment"
    fi
fi

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Rows the DBMS reports ########################
# LOAD DATA is the first statement: "Query OK, 25 rows affected" (needs -vv) is the number of rows it
# inserted. SELECT ROW_COUNT() gives the same for MySQL and MariaDB, but 0 for TiDB.
reported_rows() {
    grep -m 1 -oE '^Query OK, [0-9]+ rows? affected' | grep -oE '[0-9]+'
}
export -f reported_rows

######################## Load a file in parts ########################
# MYSQL_LOADING_LINES > 0: a longer file is sent in parts of this many lines, each a transaction of
# its own, for DBMS that keep a whole transaction in memory. Only one part is on disk at a time.
load_part() {
    # reads the lines of a part from stdin; prints and adds up the rows the DBMS reports
    local _lines _output _reported _attempt
    cat > /tmp/part.tbl
    _lines=$(wc -l < /tmp/part.tbl)
    for _attempt in 1 2 3 4 5 6 7 8 9 10; do
        _output="$(mysql --batch -vv --skip-column-names --skip-ssl --local-infile=1 --user=$BEXHOMA_USER --password=$BEXHOMA_PASSWORD --host $BEXHOMA_HOST --database $BEXHOMA_DATABASE --port $BEXHOMA_PORT -e "$PART_COMMAND" 2>&1)"
        _reported=$(echo "$_output" | reported_rows)
        if [[ "$_reported" == "$_lines" ]]; then
            echo "$_reported" >> /tmp/parts.txt
            return 0
        fi
        echo "part $(($(wc -l < /tmp/parts.txt) + 1)), attempt $_attempt, expected $_lines rows, reported ${_reported:-none}: $_output"
        # the DBMS undid the part as a whole and says so: it can be done again
        [[ "$_output" == *"ROLLBACK"* || "$_output" == *"try again later"* ]] || return 1
        sleep 1
    done
    return 1
}
export -f load_part
export BEXHOMA_USER BEXHOMA_PASSWORD BEXHOMA_HOST BEXHOMA_DATABASE BEXHOMA_PORT

######################## Execute loading ###################
mysql --version
# shuffled
#for i in `ls *tbl* | shuf`; do
# ordered
FAILED_TABLES=""
for i in *tbl*; do
    basename=${i%.tbl*}
    wordcount=($(wc -l $i))
    lines=${wordcount[0]}
    # skip table if limit to other table is set
    if [ -z "${TPCH_TABLE}" ]
    then
        echo "table limit not set"
    elif [ "${TPCH_TABLE}" == "$basename" ]
    then
        echo "limit import to this table $TPCH_TABLE"
    else
        echo "skipping $basename, import is limited to other table ($TPCH_TABLE)"
        continue
    fi
    if [[ $basename == "nation" ]]
    then
        if test $BEXHOMA_CHILD -gt 1
        then
            continue
        fi
    fi
    if [[ $basename == "region" ]]
    then
        if test $BEXHOMA_CHILD -gt 1
        then
            continue
        fi
    fi
    if [[ $basename == "customer" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@c_custkey, @c_name, @c_address, @c_nationkey, @c_phone, @c_acctbal, @c_mktsegment, @c_comment) SET c_custkey=NULLIF(@c_custkey,''), c_name=NULLIF(@c_name,''), c_address=NULLIF(@c_address,''), c_nationkey=NULLIF(@c_nationkey,''), c_phone=NULLIF(@c_phone,''), c_acctbal=NULLIF(@c_acctbal,''), c_mktsegment=NULLIF(@c_mktsegment,''), c_comment=NULLIF(@c_comment,'')"
    fi
    if [[ $basename == "lineitem" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@l_orderkey, @l_partkey, @l_suppkey, @l_linenumber, @l_quantity, @l_extendedprice, @l_discount, @l_tax, @l_returnflag, @l_linestatus, @l_shipdate, @l_commitdate, @l_receiptdate, @l_shipinstruct, @l_shipmode, @l_comment) SET l_orderkey=NULLIF(@l_orderkey,''), l_partkey=NULLIF(@l_partkey,''), l_suppkey=NULLIF(@l_suppkey,''), l_linenumber=NULLIF(@l_linenumber,''), l_quantity=NULLIF(@l_quantity,''), l_extendedprice=NULLIF(@l_extendedprice,''), l_discount=NULLIF(@l_discount,''), l_tax=NULLIF(@l_tax,''), l_returnflag=NULLIF(@l_returnflag,''), l_linestatus=NULLIF(@l_linestatus,''), l_shipdate=NULLIF(@l_shipdate,''), l_commitdate=NULLIF(@l_commitdate,''), l_receiptdate=NULLIF(@l_receiptdate,''), l_shipinstruct=NULLIF(@l_shipinstruct,''), l_shipmode=NULLIF(@l_shipmode,''), l_comment=NULLIF(@l_comment,'')"
    fi
    if [[ $basename == "nation" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@n_nationkey, @n_name, @n_regionkey, @n_comment) SET n_nationkey=NULLIF(@n_nationkey,''), n_name=NULLIF(@n_name,''), n_regionkey=NULLIF(@n_regionkey,''), n_comment=NULLIF(@n_comment,'')"
    fi
    if [[ $basename == "orders" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@o_orderkey, @o_custkey, @o_orderstatus, @o_totalprice, @o_orderdate, @o_orderpriority, @o_clerk, @o_shippriority, @o_comment) SET o_orderkey=NULLIF(@o_orderkey,''), o_custkey=NULLIF(@o_custkey,''), o_orderstatus=NULLIF(@o_orderstatus,''), o_totalprice=NULLIF(@o_totalprice,''), o_orderdate=NULLIF(@o_orderdate,''), o_orderpriority=NULLIF(@o_orderpriority,''), o_clerk=NULLIF(@o_clerk,''), o_shippriority=NULLIF(@o_shippriority,''), o_comment=NULLIF(@o_comment,'')"
    fi
    if [[ $basename == "part" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@p_partkey, @p_name, @p_mfgr, @p_brand, @p_type, @p_size, @p_container, @p_retailprice, @p_comment) SET p_partkey=NULLIF(@p_partkey,''), p_name=NULLIF(@p_name,''), p_mfgr=NULLIF(@p_mfgr,''), p_brand=NULLIF(@p_brand,''), p_type=NULLIF(@p_type,''), p_size=NULLIF(@p_size,''), p_container=NULLIF(@p_container,''), p_retailprice=NULLIF(@p_retailprice,''), p_comment=NULLIF(@p_comment,'')"
    fi
    if [[ $basename == "partsupp" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@ps_partkey, @ps_suppkey, @ps_availqty, @ps_supplycost, @ps_comment) SET ps_partkey=NULLIF(@ps_partkey,''), ps_suppkey=NULLIF(@ps_suppkey,''), ps_availqty=NULLIF(@ps_availqty,''), ps_supplycost=NULLIF(@ps_supplycost,''), ps_comment=NULLIF(@ps_comment,'')"
    fi
    if [[ $basename == "region" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@r_regionkey, @r_name, @r_comment) SET r_regionkey=NULLIF(@r_regionkey,''), r_name=NULLIF(@r_name,''), r_comment=NULLIF(@r_comment,'')"
    fi
    if [[ $basename == "supplier" ]]
    then
        COMMAND="LOAD DATA $MYSQL_LOADING_FROM INFILE '$destination_raw/$i' INTO TABLE tpch.$basename FIELDS TERMINATED BY '|'
        (@s_suppkey, @s_name, @s_address, @s_nationkey, @s_phone, @s_acctbal, @s_comment) SET s_suppkey=NULLIF(@s_suppkey,''), s_name=NULLIF(@s_name,''), s_address=NULLIF(@s_address,''), s_nationkey=NULLIF(@s_nationkey,''), s_phone=NULLIF(@s_phone,''), s_acctbal=NULLIF(@s_acctbal,''), s_comment=NULLIF(@s_comment,'')"
    fi
    #COMMAND="COPY $lines RECORDS INTO $basename FROM STDIN USING DELIMITERS '|','\\n','\"' NULL AS ''"
    #COMMAND="COPY $lines RECORDS INTO $basename FROM STDIN USING DELIMITERS '|' NULL AS ''"
    echo "============================"
    COMMAND+=";COMMIT;"
    echo "$COMMAND"
    #OUTPUT="$(mclient --host $BEXHOMA_HOST --database $BEXHOMA_DATABASE --port $BEXHOMA_PORT -s \"COPY $lines RECORDS INTO $basename FROM STDIN USING DELIMITERS '|' NULL AS ''\" - < $i)"

    # #848: retry only on known transient errors; any other answer (error, fewer rows)
    # fails this file, the pod exits 1 at the end; one BEXHOMA_INGEST line per file
    # skipped rows (duplicate keys with LOCAL) lower the number of rows LOAD DATA reports,
    # warnings do not; COMMIT for autocommit off (-xld relaxed)
    FAILED=1
    ATTEMPTS=0
    while [ $FAILED == 1 ] && [ $ATTEMPTS -lt 10 ]
    do
        FAILED=2
        ATTEMPTS=$((ATTEMPTS+1))
        SECONDS_START_FILE=$SECONDS
        echo "========== attempt $ATTEMPTS"
        if test "${MYSQL_LOADING_LINES:-0}" -gt 0 && test $lines -gt "$MYSQL_LOADING_LINES"
        then
            export PART_COMMAND="${COMMAND/"$destination_raw/$i"//tmp/part.tbl}"
            : > /tmp/parts.txt
            # split starts the filter with $SHELL; sh does not pass on functions of bash
            time SHELL=/bin/bash split -l "$MYSQL_LOADING_LINES" --filter=load_part "$i" &> /tmp/OUTPUT.txt
            echo "Loaded $(wc -l < /tmp/parts.txt) parts of $MYSQL_LOADING_LINES lines"
            # parts that were loaded stay, so the file as a whole is not tried again
            REPORTED=$(awk '{ rows += $1 } END { print rows + 0 }' /tmp/parts.txt)
            ATTEMPTS=10
        else
            time mysql --batch -vv --skip-column-names --skip-ssl --local-infile=1 --user=$BEXHOMA_USER --password=$BEXHOMA_PASSWORD --host $BEXHOMA_HOST --database $BEXHOMA_DATABASE --port $BEXHOMA_PORT -e "$COMMAND" &> /tmp/OUTPUT.txt
            REPORTED=$(reported_rows < /tmp/OUTPUT.txt)
        fi
        DURATION=$((SECONDS-SECONDS_START_FILE))
        echo "Duration $DURATION seconds"
        OUTPUT=$(cat /tmp/OUTPUT.txt )
        echo "$OUTPUT"
        if [[ "$REPORTED" == "$lines" ]]; then echo "Import ok"; FAILED=0; fi
        # rolled back as a whole, so it can be done again
        if [[ $FAILED == 2 && $OUTPUT == *"ROLLBACK"* ]]; then echo "ROLLBACK occured"; FAILED=1; fi
        if [[ $FAILED == 1 ]]; then echo "Wait 1s before retrying"; sleep 1; fi
    done
    if [[ $FAILED == 0 ]]
    then
        echo "BEXHOMA_INGEST:$i:$lines:$lines:ok"
    else
        echo "Import failed at $basename ($i, expected $lines rows, reported ${REPORTED:-none})"
        echo "BEXHOMA_INGEST:$i:$lines:$REPORTED:failed"
        FAILED_TABLES="$FAILED_TABLES $i"
    fi
    #echo "COPY $lines RECORDS INTO $basename FROM '/tmp/$i' ON CLIENT DELIMITERS '|' NULL AS '';" >> load.sql
done

######################## End measurement of time ########################
bexhoma_end_epoch=$(date -u +%s)
SECONDS_END=$SECONDS
echo "End $SECONDS_END seconds"

DURATION=$((SECONDS_END-SECONDS_START))
echo "Duration $DURATION seconds"

######################## Show timing information ###################
echo "Loading done"

DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"

SECONDS_END_SCRIPT=$SECONDS
DURATION_SCRIPT=$((SECONDS_END_SCRIPT-SECONDS_START_SCRIPT))
echo "Duration $DURATION_SCRIPT seconds (script total)"
echo "BEXHOMA_DURATION:$DURATION_SCRIPT"
echo "BEXHOMA_START:$bexhoma_start_epoch"
echo "BEXHOMA_END:$bexhoma_end_epoch"

######################## Parameters summary ########################
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_VOLUME:$BEXHOMA_VOLUME"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "destination_raw:$destination_raw"

######################## Exit ###################
# #848: a file that failed fails the pod (and the loading job, backoffLimit 0)
if [ -n "$FAILED_TABLES" ]
then
    echo "Failed tables:$FAILED_TABLES"
    exit 1
fi
exit 0
