######################################################################################
# Dockerfile for Bexhoma - Loader ClickBench PostgreSQL
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for ClickBench data into
# PostgreSQL and PostgreSQL compatible DBMS (PgDuckDB, CedarDB).
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-01
# Version: 1.0
# Description: Loads the unpacked hits.tsv via psql \copy FROM STDIN. Build context is
# images/clickbench (docker build -f loader_postgresql/Dockerfile .). The child index is
# read from /tmp/clickbench/BEXHOMA_CHILD written by the generator in the same pod.
######################################################################################
FROM alpine:3.22

RUN apk update && apk add --no-cache bash coreutils grep redis postgresql-client

# Scaling and parallelism
ENV SF=1
ENV BEXHOMA_NUM_PODS=1
ENV BEXHOMA_CHILD=1

# Target DBMS connection
ENV BEXHOMA_HOST="www.example.com"
ENV BEXHOMA_PORT=5432
ENV BEXHOMA_USER=postgres
ENV BEXHOMA_PASSWORD=postgres
ENV BEXHOMA_DATABASE=postgres
ENV BEXHOMA_SCHEMA=public

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=postgresql
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1
ENV BEXHOMA_CONFIGURATION=""
ENV BEXHOMA_CLIENT=1

# Data and loading control; CLICKBENCH_COPY_FREEZE=1: with one pod TRUNCATE + COPY FREEZE in one transaction
ENV STORE_RAW_DATA=1
ENV BEXHOMA_SYNCH_LOAD=0
ENV CLICKBENCH_ROWS=0
ENV CLICKBENCH_COPY_FREEZE=1
# CLICKBENCH_BATCH=N > 0: one load per N lines, each committed on its own (no FREEZE)
ENV CLICKBENCH_BATCH=0

WORKDIR /tmp
RUN mkdir -p /tmp/clickbench
COPY ./loader-common.sh /tmp/loader-common.sh
COPY ./loader_postgresql/loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
