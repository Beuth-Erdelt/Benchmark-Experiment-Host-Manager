#!/bin/bash
# Resume of the #1078 cluster runs after the driver died at 2026-12-11 00:29:
# the remaining experiments of test-docs-mysql, -mariadb and -monetdb, starting
# with the experiment each one was running. The three run in parallel (at most 3).
# Run from anywhere: bash dev/run-1078-resume.sh > logs_tests/local/run-1078-resume-driver.log 2>&1
# The cut scripts and their logs go to logs_tests/local.
cd "$(dirname "$0")/.." || exit 1
export PATH="/c/Users/Patrick/anaconda3/envs/bexhoma:/c/Users/Patrick/anaconda3/envs/bexhoma/Scripts:$PATH"
python -m pip show bexhoma >/dev/null 2>&1 || { echo "python/bexhoma not found"; exit 1; }
L=logs_tests/local
# script and the first log to run again
for pair in mysql:docs_benchbase_mysql_scale mariadb:docs_ycsb_mariadb_storage monetdb:docs_tpcds_monetdb_sf30; do
  s=${pair%%:*}; first=${pair#*:}
  python dev/make-1078-resume.py scripts/test-docs-$s.sh $first $L/test-docs-$s-resume.sh || exit 1
done
for s in mysql mariadb monetdb; do
  ( bash $L/test-docs-$s-resume.sh > $L/run-1078-$s-resume.log 2>&1; echo "$(date '+%F %T') test-docs-$s resume exit $?" ) &
  echo "$(date '+%F %T') test-docs-$s resume start"
  sleep 120
done
wait
echo "$(date '+%F %T') all done"
