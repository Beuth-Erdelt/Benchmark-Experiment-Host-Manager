######################################################################################
# Dockerfile for Bexhoma - Generator ClickBench
######################################################################################
#
# This Dockerfile builds an image for the Bexhoma data provider of ClickBench.
#
# Base Image: debian:stable-20251103-slim
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-01
# Version: 1.0
# Description: ClickBench data is downloaded, not generated. Pod 1 of a loading job
# downloads hits.tsv.gz (pinned URL) once to the shared data volume, stores its
# SHA-256 next to it, checks a reused download against it and unpacks it (all rows or
# the first CLICKBENCH_ROWS rows). The other pods wait for the unpacked file. The child
# index is obtained from a Redis queue. wget, pigz and redis-cli are installed via apt.
######################################################################################
FROM debian:stable-20251103-slim

######################################################################################
# Install dependencies
######################################################################################
RUN apt-get update -y \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        wget \
        pigz \
        redis-tools \
    && rm -rf /var/lib/apt/lists/*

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
