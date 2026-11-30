# Benchmark-Experiment-Host-Manager | experiments/ycsb/Aerospike
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: Pre-benchmark reset for YCSB on Aerospike, run before each
#          benchmarking round with -ar: in the SUT pod (single node) or on
#          every worker (cluster, script target 'workers'). Steps of the reset
#          contract (docs/DBMS.md): 1 statistics, 2 persist, 3 counters.
#          Aerospike writes to its data file in blocks: a full block waits in
#          the write queue, the last partial block is written every
#          flush-max-ms, and defragmentation rewrites blocks in the background.
#          The data is not deleted: the round runs on the loaded records.
#          No pipes (sh -e sees a failing asinfo) and no braces (bexhoma may
#          fill scripts with str.format()): the replies of asinfo, fields
#          separated by ';', are split with IFS.

# step 1 (statistics): n/a - key-value store without optimizer statistics

# step 2 (persist): wait until the write and defrag queues of every file are
# empty, then for one flush-max-ms, so that the partial block is written too
TIMEOUT=600
waited=0
while true; do
  STATS=$(asinfo -v namespace/ycsb)
  if [ -z "$STATS" ]; then
    echo "ERROR: no statistics of namespace ycsb" >&2
    exit 1
  fi
  QUEUED=0
  IFS=';'
  for field in $STATS; do
    case "$field" in
      *write_q=*)
        IFS='='
        set -- $field
        IFS=';'
        QUEUED=$((QUEUED + $2))
        ;;
      *defrag_q=*)
        IFS='='
        set -- $field
        IFS=';'
        QUEUED=$((QUEUED + $2))
        ;;
    esac
  done
  unset IFS
  if [ "$QUEUED" -eq 0 ]; then
    break
  fi
  if [ $waited -ge $TIMEOUT ]; then
    echo "ERROR: $QUEUED blocks still queued after $waited s" >&2
    exit 1
  fi
  sleep 1
  waited=$((waited+1))
done
echo "waited $waited s for the write and defrag queues"
FLUSH_MS=1000
CONFIG=$(asinfo -v 'get-config:context=namespace;id=ycsb')
IFS=';'
for field in $CONFIG; do
  case "$field" in
    storage-engine.flush-max-ms=*)
      IFS='='
      set -- $field
      IFS=';'
      FLUSH_MS=$2
      ;;
  esac
done
unset IFS
FLUSH_S=$(( (FLUSH_MS + 999) / 1000 ))
echo "waiting $FLUSH_S s (flush-max-ms $FLUSH_MS)"
sleep $FLUSH_S

# step 3 (counters): n/a - Aerospike has no command to reset its statistics
