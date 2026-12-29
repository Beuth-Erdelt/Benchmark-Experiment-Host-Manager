######################################################################################
# Dockerfile for Bexhoma - Generator ClickBench
######################################################################################
#
# This Dockerfile builds an image for the Bexhoma data provider of ClickBench.
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-01
# Version: 1.0
# Description: ClickBench data is downloaded, not generated. Pod 1 of a loading job
# downloads hits.tsv.gz (pinned URL) once to the shared data volume, stores its
# SHA-256 next to it, checks a reused download against it and unpacks it (all rows or
# the first CLICKBENCH_ROWS rows). The other pods wait for the unpacked file. The child
# index is obtained from a Redis queue. wget, pigz and redis-cli are installed via apk.
# With CLICKBENCH_FORMAT=parquet it provides hits.parquet instead; DuckDB (pinned release
# and checksum) writes the first CLICKBENCH_ROWS rows to a new Parquet file.
######################################################################################
FROM alpine:3.22

######################################################################################
# Install dependencies
######################################################################################
# GNU wget for its retry options, coreutils for GNU stat/head/sha256sum
RUN apk add --no-cache bash ca-certificates coreutils libstdc++ wget pigz redis

# DuckDB command line client (MIT licence), the build for musl (Alpine)
ARG TARGETARCH=amd64
ARG DUCKDB_VERSION=2.0.1
ARG DUCKDB_SHA256_amd64=a4b71ca703c143b1ee198a1d2d4c49778fc6660157098782acb94973a3ebcea1
ARG DUCKDB_SHA256_arm64=70b9c629688ba8a76e15021b4b9e2ee5687e04d835d2d2f14367ea698bcca913
RUN set -e; \
    file=duckdb-cli-linux-${TARGETARCH}-musl.tar.gz; \
    eval "sum=\$DUCKDB_SHA256_${TARGETARCH}"; \
    wget --no-verbose -O /tmp/$file https://github.com/duckdb/duckdb/releases/download/v${DUCKDB_VERSION}/$file; \
    echo "$sum  /tmp/$file" | sha256sum -c -; \
    tar -xzf /tmp/$file -C /usr/local/bin duckdb; \
    rm /tmp/$file; \
    duckdb --version

######################################################################################
# Environment variables — runtime configuration
######################################################################################
# Scaling and parallelism
ENV SF=1
ENV BEXHOMA_NUM_PODS=1
ENV BEXHOMA_CHILD=1

# Data source and subset; CLICKBENCH_SHA256 pins the checksum of the download (empty: not pinned)
ENV CLICKBENCH_URL=https://datasets.clickhouse.com/hits_compatible/hits.tsv.gz
ENV CLICKBENCH_SHA256=""
ENV CLICKBENCH_ROWS=0
ENV CLICKBENCH_EXPECTED_ROWS=99997497
ENV CLICKBENCH_WAIT_TIMEOUT=21600
# marker: skip hashing a reused download while size and mtime match the last full check; full: always hash
ENV CLICKBENCH_VERIFY=marker
# tsv: hits.tsv for the loaders; parquet: hits.parquet, which the DBMS reads itself
ENV CLICKBENCH_FORMAT=tsv
ENV CLICKBENCH_PARQUET_URL=https://datasets.clickhouse.com/hits_compatible/hits.parquet
ENV CLICKBENCH_PARQUET_SHA256=""
# limits of DuckDB when it writes the first CLICKBENCH_ROWS rows, and the rows per row group
ENV CLICKBENCH_DUCKDB_MEMORY=2GB
ENV CLICKBENCH_DUCKDB_THREADS=4
ENV CLICKBENCH_ROW_GROUP_SIZE=500000

# Data storage
ENV STORE_RAW_DATA=1
ENV STORE_RAW_DATA_RECREATE=0

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=postgresql
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1
ENV BEXHOMA_CONFIGURATION=""
ENV BEXHOMA_CLIENT=1

# Pod synchronisation
ENV BEXHOMA_SYNCH_GENERATE=0

######################################################################################
# Script
######################################################################################
WORKDIR /tmp
RUN mkdir -p /tmp/clickbench
COPY ./generator.sh /tmp/generator.sh
RUN chmod +x /tmp/generator.sh

######################################################################################
# Entrypoint
######################################################################################
CMD ["/bin/bash", "-c", "/tmp/generator.sh"]
