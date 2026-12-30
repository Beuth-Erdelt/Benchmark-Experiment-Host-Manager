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
bexhoma_start_epoch=$(date -u +%s)
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "$DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS

######################## Show general parameters ########################
echo "HAMMERDB_TYPE:$HAMMERDB_TYPE"
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
BEXHOMA_CHILD_INITIAL="$BEXHOMA_CHILD"
echo "BEXHOMA_CHILD_INITIAL:$BEXHOMA_CHILD_INITIAL"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "HAMMERDB_NUM_VU:$HAMMERDB_NUM_VU"
echo "HAMMERDB_ITERATIONS:$HAMMERDB_ITERATIONS"
echo "HAMMERDB_DURATION:$HAMMERDB_DURATION"
echo "HAMMERDB_RAMPUP:$HAMMERDB_RAMPUP"
echo "HAMMERDB_TIMEPROFILE:$HAMMERDB_TIMEPROFILE"
echo "HAMMERDB_ALLWAREHOUSES:$HAMMERDB_ALLWAREHOUSES"
echo "HAMMERDB_KEYANDTHINK:$HAMMERDB_KEYANDTHINK"

######################## Wait for synched starting time ########################
echo "benchmark started at $BEXHOMA_TIME_NOW"
echo "benchmark should wait until $BEXHOMA_TIME_START"
if test "$BEXHOMA_TIME_START" != "0"
then
    benchmark_start_epoch=$(date -u -d "$BEXHOMA_TIME_NOW" +%s)
    echo "that is $benchmark_start_epoch"

    TZ=UTC printf -v current_epoch '%(%Y-%m-%d %H:%M:%S)T\n' -1
    echo "now is $current_epoch"
    current_epoch=$(date -u +%s)
    echo "that is $current_epoch"
    target_epoch=$(date -u -d "$BEXHOMA_TIME_START" +%s)
    echo "wait until $BEXHOMA_TIME_START"
    echo "that is $target_epoch"
    sleep_seconds=$(( $target_epoch - $current_epoch ))
    echo "that is wait $sleep_seconds seconds"

    if test $sleep_seconds -lt 0
    then
        echo "FATAL: start time has already passed"
        exit 1
    fi

    sleep $sleep_seconds
    bexhoma_start_epoch=$(date -u +%s)
else
    echo "ignore that start time"
fi

######################## Make sure result folder exists ########################
mkdir -p /results/$BEXHOMA_EXPERIMENT

######################## Get number of client in job queue ########################
echo "Querying message queue bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
BEXHOMA_CHILD="$(redis-cli -h 'bexhoma-messagequeue' lpop bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT)"
if [ -z "$BEXHOMA_CHILD" ]
then
    # bexhoma fills the queue with 1..parallelism before every job, also for one pod.
    # Empty means a pod Kubernetes started again (backoffLimit) after one of its pods
    # failed, or Redis is unreachable. Running as child 1 would run that child twice
    # and leave the failed pod's child out, so fail the pod instead.
    echo "FATAL: no child number in message queue bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT (queue empty or Redis unreachable)"
    exit 1
else
    echo "Found entry number $BEXHOMA_CHILD in message queue."
fi

######################## Read per-pod config from Redis ########################
BEXHOMA_POD_CONFIG_KEY="bexhoma-benchmarker-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT-config-$BEXHOMA_CHILD"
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

######################## Wait until all pods of job are ready ########################
echo "Decrementing job counter bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-job-$BEXHOMA_CONNECTION-$BEXHOMA_EXPERIMENT" "job"

######################## Wait until all pods of round are ready ########################
echo "Decrementing round counter bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT"
bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-round-$BEXHOMA_EXPERIMENT_RUN-$BEXHOMA_CLIENT-$BEXHOMA_CONFIGURATION-$BEXHOMA_EXPERIMENT" "round"

######################## Wait until all pods of experiment are ready ########################
if [ "$BEXHOMA_TENANT_BY" = "container" ]; then
    echo "Decrementing experiment counter bexhoma-benchmarker-podcount-exp-$BEXHOMA_EXPERIMENT"
    bexhoma_wait_for_pods "bexhoma-benchmarker-podcount-exp-$BEXHOMA_EXPERIMENT" "experiment"
fi

######################## Show more parameters ########################
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"

######################## TLS (MySQL 9) ########################
# bexhoma mounts the CA of the SUT's TLS Secret at /etc/mysql/certs/ca-cert.pem and sets
# BEXHOMA_TLS=true; HammerDB disables SSL (and then fails) when that file is missing.
MYSQL_SSL_LINE=""
if [ "$BEXHOMA_TLS" = "true" ]; then
    MYSQL_SSL_LINE="diset connection mysql_ssl true"
fi
echo "BEXHOMA_TLS:$BEXHOMA_TLS"

######################## Transaction counter (#455) ########################
# tcset only configures the counter; tcstart/tcstop around each VU test run it.
# It logs "<n> <DBMS> tpm @ <date>" every refreshrate seconds to /tmp/hdbtcount*.log.
# unique 1 gives every tcstart its own file, so VU tests do not overwrite each other.
TCOUNT_CONFIG="tcset refreshrate 10
tcset timestamps 1
tcset unique 1
tcset logtotemp 1"

######################## Keepalive margin ########################
# The CLI's vurun returns after rampup + duration + keepalive_margin seconds (60 by
# default), or earlier once all VUs are complete; vudestroy then kills the VUs still
# running. With key-and-think a worker finishes its last think time (up to 10x the
# mean, ~2 minutes) after the test ends, and the monitor VU writes the time profile
# only after all workers have reported. 60 seconds then kills the monitor before
# /tmp/hdbxtprofile.log is written. A larger margin costs nothing when VUs finish early.
HAMMERDB_KEEPALIVE_MARGIN=${HAMMERDB_KEEPALIVE_MARGIN:-300}
echo "HAMMERDB_KEEPALIVE_MARGIN:$HAMMERDB_KEEPALIVE_MARGIN"
KEEPALIVE_CONFIG="giset commandline keepalive_margin $HAMMERDB_KEEPALIVE_MARGIN"

######################## Generate workflow file (MySQL) ########################

if [ "$HAMMERDB_TYPE" = "mysql" ]; then
    echo "#!/bin/tclsh
proc runtimer { seconds } {
set x 0
set timerstop 0
while {!\$timerstop} {
incr x
after 1000
  if { ![ expr {\$x % 60} ] } {
          set y [ expr \$x / 60 ]
          puts \"Timer: \$y minutes elapsed\"
  }
update
if {  [ vucomplete ] || \$x eq \$seconds } { set timerstop 1 }
    }
return
}
puts \"SETTING CONFIGURATION\"
dbset db mysql
diset connection mysql_host $BEXHOMA_HOST
diset connection mysql_port $BEXHOMA_PORT
$MYSQL_SSL_LINE
diset tpcc mysql_count_ware $SF
diset tpcc mysql_num_vu $HAMMERDB_NUM_VU
diset tpcc mysql_user $BEXHOMA_USER
diset tpcc mysql_pass $BEXHOMA_PASSWORD
diset tpcc mysql_driver timed
diset tpcc mysql_rampup $HAMMERDB_RAMPUP
diset tpcc mysql_duration $HAMMERDB_DURATION
diset tpcc mysql_total_iterations $HAMMERDB_ITERATIONS
diset tpcc mysql_timeprofile $HAMMERDB_TIMEPROFILE
diset tpcc mysql_allwarehouse $HAMMERDB_ALLWAREHOUSES
diset tpcc mysql_keyandthink $HAMMERDB_KEYANDTHINK
vuset logtotemp 1
$TCOUNT_CONFIG
$KEEPALIVE_CONFIG
loadscript
puts \"SEQUENCE STARTED\"
foreach z { $HAMMERDB_VUSERS } {
puts \"\$z VU TEST\"
vuset vu \$z
vucreate
tcstart
vurun
runtimer 600
vudestroy
tcstop
after 5000
        }
puts \"TEST SEQUENCE COMPLETE\"" > benchmark.tcl
fi

######################## Generate workflow file (MariaDB) ########################

if [ "$HAMMERDB_TYPE" = "mariadb" ]; then
    echo "#!/bin/tclsh
proc runtimer { seconds } {
set x 0
set timerstop 0
while {!\$timerstop} {
incr x
after 1000
  if { ![ expr {\$x % 60} ] } {
          set y [ expr \$x / 60 ]
          puts \"Timer: \$y minutes elapsed\"
  }
update
if {  [ vucomplete ] || \$x eq \$seconds } { set timerstop 1 }
    }
return
}
puts \"SETTING CONFIGURATION\"
dbset db maria
diset connection maria_host $BEXHOMA_HOST
diset connection maria_port $BEXHOMA_PORT
diset tpcc maria_count_ware $SF
diset tpcc maria_num_vu $HAMMERDB_NUM_VU
diset tpcc maria_user $BEXHOMA_USER
diset tpcc maria_pass $BEXHOMA_PASSWORD
diset tpcc maria_driver timed
diset tpcc maria_rampup $HAMMERDB_RAMPUP
diset tpcc maria_duration $HAMMERDB_DURATION
diset tpcc maria_total_iterations $HAMMERDB_ITERATIONS
diset tpcc maria_timeprofile $HAMMERDB_TIMEPROFILE
diset tpcc maria_allwarehouse $HAMMERDB_ALLWAREHOUSES
diset tpcc maria_keyandthink $HAMMERDB_KEYANDTHINK
vuset logtotemp 1
$TCOUNT_CONFIG
$KEEPALIVE_CONFIG
loadscript
puts \"SEQUENCE STARTED\"
foreach z { $HAMMERDB_VUSERS } {
puts \"\$z VU TEST\"
vuset vu \$z
vucreate
tcstart
vurun
runtimer 600
vudestroy
tcstop
after 5000
        }
puts \"TEST SEQUENCE COMPLETE\"" > benchmark.tcl
fi

######################## Generate workflow file (PostgreSQL) ########################

if [ "$HAMMERDB_TYPE" = "postgresql" ]; then
    echo "#!/bin/tclsh
puts \"SETTING CONFIGURATION\"
dbset db pg
diset connection pg_host $BEXHOMA_HOST
diset connection pg_port $BEXHOMA_PORT
diset tpcc pg_count_ware $SF
diset tpcc pg_num_vu $HAMMERDB_NUM_VU
diset tpcc pg_superuser postgres
diset tpcc pg_superuserpass postgres
diset tpcc pg_defaultdbase postgres
diset tpcc pg_user $BEXHOMA_USER
diset tpcc pg_pass $BEXHOMA_PASSWORD
diset tpcc pg_dbase $BEXHOMA_DATABASE
diset tpcc pg_driver timed
diset tpcc pg_rampup $HAMMERDB_RAMPUP
diset tpcc pg_duration $HAMMERDB_DURATION
diset tpcc pg_total_iterations $HAMMERDB_ITERATIONS
diset tpcc pg_timeprofile $HAMMERDB_TIMEPROFILE
diset tpcc pg_allwarehouse $HAMMERDB_ALLWAREHOUSES
diset tpcc pg_keyandthink $HAMMERDB_KEYANDTHINK
vuset logtotemp 1
$TCOUNT_CONFIG
$KEEPALIVE_CONFIG
loadscript
puts \"SEQUENCE STARTED\"
foreach z { $HAMMERDB_VUSERS } {
    puts \"\$z VU TEST\"
    vuset vu \$z
    vucreate
    tcstart
    vurun
    vudestroy
    tcstop
    after 5000
}
puts \"TEST SEQUENCE COMPLETE\"" > benchmark.tcl
fi

######################## Generate workflow file (Citus) ########################

if [ "$HAMMERDB_TYPE" = "citus" ]; then
    echo "#!/bin/tclsh
proc runtimer { seconds } {
set x 0
set timerstop 0
while {!\$timerstop} {
incr x
after 1000
  if { ![ expr {\$x % 60} ] } {
          set y [ expr \$x / 60 ]
          puts \"Timer: \$y minutes elapsed\"
  }
update
if {  [ vucomplete ] || \$x eq \$seconds } { set timerstop 1 }
    }
return
}
puts \"SETTING CONFIGURATION\"
dbset db pg
diset connection pg_host $BEXHOMA_HOST
diset connection pg_port $BEXHOMA_PORT
diset tpcc pg_count_ware $SF
diset tpcc pg_num_vu $HAMMERDB_NUM_VU
diset tpcc pg_superuser postgres
diset tpcc pg_superuserpass postgres
diset tpcc pg_defaultdbase postgres
diset tpcc pg_user $BEXHOMA_USER
diset tpcc pg_pass $BEXHOMA_PASSWORD
diset tpcc pg_dbase $BEXHOMA_DATABASE
diset tpcc pg_driver timed
diset tpcc pg_rampup $HAMMERDB_RAMPUP
diset tpcc pg_duration $HAMMERDB_DURATION
diset tpcc pg_total_iterations $HAMMERDB_ITERATIONS
diset tpcc pg_cituscompat true
diset tpcc pg_storedprocs false
diset tpcc pg_timeprofile $HAMMERDB_TIMEPROFILE
diset tpcc pg_allwarehouse $HAMMERDB_ALLWAREHOUSES
diset tpcc pg_keyandthink $HAMMERDB_KEYANDTHINK
vuset logtotemp 1
$TCOUNT_CONFIG
$KEEPALIVE_CONFIG
loadscript
print vuconf
puts \"SEQUENCE STARTED\"
foreach z { $HAMMERDB_VUSERS } {
puts \"\$z VU TEST\"
vuset vu \$z
vucreate
tcstart
runtimer $HAMMERDB_DURATION
vurun
vudestroy
tcstop
after 5000
        }
puts \"TEST SEQUENCE COMPLETE\"" > benchmark.tcl
fi

######################## Generate workflow file (SQL Server) ########################
# ODBC Driver 18 encrypts by default; the server has a self-signed certificate

if [ "$HAMMERDB_TYPE" = "mssqlserver" ]; then
    echo "#!/bin/tclsh
proc runtimer { seconds } {
set x 0
set timerstop 0
while {!\$timerstop} {
incr x
after 1000
  if { ![ expr {\$x % 60} ] } {
          set y [ expr \$x / 60 ]
          puts \"Timer: \$y minutes elapsed\"
  }
update
if {  [ vucomplete ] || \$x eq \$seconds } { set timerstop 1 }
    }
return
}
puts \"SETTING CONFIGURATION\"
dbset db mssqls
diset connection mssqls_linux_server $BEXHOMA_HOST
diset connection mssqls_tcp true
diset connection mssqls_port $BEXHOMA_PORT
diset connection mssqls_linux_authent sql
diset connection mssqls_linux_odbc {ODBC Driver 18 for SQL Server}
diset connection mssqls_uid $BEXHOMA_USER
diset connection mssqls_pass $BEXHOMA_PASSWORD
diset connection mssqls_encrypt_connection true
diset connection mssqls_trust_server_cert true
diset tpcc mssqls_dbase $BEXHOMA_DATABASE
diset tpcc mssqls_count_ware $SF
diset tpcc mssqls_num_vu $HAMMERDB_NUM_VU
diset tpcc mssqls_driver timed
diset tpcc mssqls_rampup $HAMMERDB_RAMPUP
diset tpcc mssqls_duration $HAMMERDB_DURATION
diset tpcc mssqls_total_iterations $HAMMERDB_ITERATIONS
diset tpcc mssqls_timeprofile $HAMMERDB_TIMEPROFILE
diset tpcc mssqls_allwarehouse $HAMMERDB_ALLWAREHOUSES
diset tpcc mssqls_keyandthink $HAMMERDB_KEYANDTHINK
vuset logtotemp 1
$TCOUNT_CONFIG
$KEEPALIVE_CONFIG
loadscript
puts \"SEQUENCE STARTED\"
foreach z { $HAMMERDB_VUSERS } {
puts \"\$z VU TEST\"
vuset vu \$z
vucreate
tcstart
vurun
runtimer 600
vudestroy
tcstop
after 5000
        }
puts \"TEST SEQUENCE COMPLETE\"" > benchmark.tcl
fi

######################## Generate workflow file (Oracle) ########################
# Instant Client of the image; the instance is an EZConnect string of the pluggable database

if [ "$HAMMERDB_TYPE" = "oracle" ]; then
    echo "#!/bin/tclsh
proc runtimer { seconds } {
set x 0
set timerstop 0
while {!\$timerstop} {
incr x
after 1000
  if { ![ expr {\$x % 60} ] } {
          set y [ expr \$x / 60 ]
          puts \"Timer: \$y minutes elapsed\"
  }
update
if {  [ vucomplete ] || \$x eq \$seconds } { set timerstop 1 }
    }
return
}
puts \"SETTING CONFIGURATION\"
dbset db ora
diset connection system_user system
diset connection system_password $BEXHOMA_PASSWORD
diset connection instance //$BEXHOMA_HOST:$BEXHOMA_PORT/${ORACLE_SERVICE:-FREEPDB1}
diset tpcc tpcc_user $BEXHOMA_DATABASE
diset tpcc tpcc_pass $BEXHOMA_PASSWORD
diset tpcc count_ware $SF
diset tpcc num_vu $HAMMERDB_NUM_VU
diset tpcc ora_driver timed
diset tpcc rampup $HAMMERDB_RAMPUP
diset tpcc duration $HAMMERDB_DURATION
diset tpcc total_iterations $HAMMERDB_ITERATIONS
diset tpcc ora_timeprofile $HAMMERDB_TIMEPROFILE
diset tpcc allwarehouse $HAMMERDB_ALLWAREHOUSES
diset tpcc keyandthink $HAMMERDB_KEYANDTHINK
vuset logtotemp 1
$TCOUNT_CONFIG
$KEEPALIVE_CONFIG
loadscript
puts \"SEQUENCE STARTED\"
foreach z { $HAMMERDB_VUSERS } {
puts \"\$z VU TEST\"
vuset vu \$z
vucreate
tcstart
vurun
runtimer 600
vudestroy
tcstop
after 5000
        }
puts \"TEST SEQUENCE COMPLETE\"" > benchmark.tcl
fi

######################## Show workflow file ########################
cat benchmark.tcl

######################## Start measurement of time ########################
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"
bexhoma_start_epoch=$(date -u +%s)

######################## Execute workload ###################
# libpq (PostgreSQL, Citus) takes this as application_name, so the sessions show up
# in the "Number of Active Application Sessions" metric; other DBMS ignore it
export PGAPPNAME=hammerdb
# HammerDB ends with 0 even if no virtual user could connect; the output is kept to find failed ones
./hammerdbcli auto benchmark.tcl 2>&1 | tee /tmp/hammerdb.stdout
TOOL_EXIT=${PIPESTATUS[0]}
# no ^: a carriage return may precede the line
USERS_FAILED=$(grep -c 'Vuser [0-9]*:FINISHED FAILED' /tmp/hammerdb.stdout)
if [ "$TOOL_EXIT" -eq 0 ] && [ "$USERS_FAILED" -gt 0 ]; then
    echo "FATAL: $USERS_FAILED HammerDB virtual users failed"
    TOOL_EXIT=1
fi

######################## End time measurement ###################
SECONDS_END=$SECONDS
echo "End $SECONDS_END seconds"

DURATION=$((SECONDS_END-SECONDS_START))
echo "Duration $DURATION seconds"

######################## Store results ###################
UUID=$(cat /proc/sys/kernel/random/uuid)
cp /tmp/hammerdb.log /results/$BEXHOMA_EXPERIMENT/hammerdb.$BEXHOMA_CONNECTION.$BEXHOMA_CLIENT.$UUID.log
echo "/results/$BEXHOMA_EXPERIMENT/hammerdb.$BEXHOMA_CONNECTION.$BEXHOMA_CLIENT.$UUID.log"
# cat /results/$BEXHOMA_EXPERIMENT/hammerdb.$BEXHOMA_CONNECTION.$BEXHOMA_CLIENT.$UUID.log
echo "/tmp/hdbxtprofile.log"
cat /tmp/hdbxtprofile.log
# Transaction counter logs, one per VU test, oldest first
for f in $(ls -tr /tmp/hdbtcount*.log 2>/dev/null); do
    echo "$f"
    cat "$f"
done
# Without a profile the report has no latency, and stdout only says
# "Vuser 1:FINISHED FAILED". /results is not persisted for this job, so show
# the error lines of HammerDB's own log here. Result lines are left out and
# "Error " is lowercased, so the evaluator neither double-counts results nor
# errors that stdout already has.
if [ "$HAMMERDB_TIMEPROFILE" = "true" ] && [ ! -s /tmp/hdbxtprofile.log ] && [ -f /tmp/hammerdb.log ]; then
    echo "No time profile written; error lines of /tmp/hammerdb.log:"
    grep -i -E "error|exception|fail|can't|invalid|timeout" /tmp/hammerdb.log \
        | grep -v -E "TEST RESULT|Active Virtual|SUMMARY OF" \
        | tail -n 50 \
        | sed -e 's/Error /error /g' -e 's/^/hammerdb.log: /'
fi

######################## Show timing information ###################
echo "Benchmarking done"

DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "$DATEANDTIME"

SECONDS_END_SCRIPT=$SECONDS
DURATION_SCRIPT=$((SECONDS_END_SCRIPT-SECONDS_START_SCRIPT))
echo "Duration $DURATION_SCRIPT seconds"
echo "BEXHOMA_DURATION:$DURATION_SCRIPT"

bexhoma_end_epoch=$(date -u +%s)
echo "BEXHOMA_START:$bexhoma_start_epoch"
echo "BEXHOMA_END:$bexhoma_end_epoch"

######################## Parameters summary ########################
echo "HAMMERDB_TYPE:$HAMMERDB_TYPE"
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_EXPERIMENT:$BEXHOMA_EXPERIMENT"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "BEXHOMA_BENCHMARK_RUN:$BEXHOMA_BENCHMARK_RUN"
echo "BEXHOMA_CHILD_INITIAL:$BEXHOMA_CHILD_INITIAL"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
echo "SF:$SF"
echo "HAMMERDB_NUM_VU:$HAMMERDB_NUM_VU"
echo "HAMMERDB_ITERATIONS:$HAMMERDB_ITERATIONS"
echo "HAMMERDB_DURATION:$HAMMERDB_DURATION"
echo "HAMMERDB_RAMPUP:$HAMMERDB_RAMPUP"
echo "HAMMERDB_TIMEPROFILE:$HAMMERDB_TIMEPROFILE"
echo "HAMMERDB_ALLWAREHOUSES:$HAMMERDB_ALLWAREHOUSES"
echo "HAMMERDB_KEYANDTHINK:$HAMMERDB_KEYANDTHINK"
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"

######################## Exit ########################
# A failed tool fails the test "Benchmarker pods without errors" through this line, not through
# the exit code: Kubernetes would start a pod that finds no child number in the queue any more,
# and stop the other pods of the job while they still measure.
echo "BEXHOMA_TOOL_EXIT:hammerdb:$TOOL_EXIT"
exit 0
