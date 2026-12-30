# Benchmark-Experiment-Host-Manager | experiments/ycsb/MongoDB
# Authors: Abdelrahman Abdelhamid
# Copyright (C) 2026 Abdelrahman Abdelhamid
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.
# Purpose: Pre-benchmark reset for YCSB on MongoDB, run before each
#          benchmarking round with -ar in the SUT pod. Steps of the reset
#          contract (docs/DBMS.md): 1 statistics, 2 persist, 3 counters.
#          MongoDB writes changed data to its data files in a checkpoint
#          every 60 seconds; fsync does it now and returns when it is done.
#          The data is not deleted: the round runs on the loaded records.
#          No braces (bexhoma may fill scripts with str.format()): fsync is
#          passed as a string, not as a document.

# step 1 (statistics): n/a - the query planner tries plans out, it has no statistics to refresh

# step 2 (persist): mongosh exits non-zero if it cannot connect or fsync fails
# (HOME is the data folder in the image: keep the files of mongosh out of it)
echo "invoking fsync"
HOME=/tmp mongosh --quiet --eval "db.adminCommand('fsync')"

# step 3 (counters): n/a - MongoDB resets the counters of serverStatus only at a restart
