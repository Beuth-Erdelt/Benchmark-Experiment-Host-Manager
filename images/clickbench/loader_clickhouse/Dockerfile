######################################################################################
# Dockerfile for Bexhoma - Loader ClickBench ClickHouse
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for ClickBench data into ClickHouse.
#
# Base Image: clickhouse/clickhouse-server:26.8.34.13 (for clickhouse-client)
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-01
# Version: 1.0
# Description: Loads the unpacked hits.tsv via clickhouse-client INSERT ... FORMAT TSV.
# Build context is images/clickbench (docker build -f loader_clickhouse/Dockerfile .).
######################################################################################
FROM clickhouse/clickhouse-server:26.8.34.13

RUN apt-get update \
    && apt-get install -y --no-install-recommends redis-tools \
    && rm -rf /var/lib/apt/lists/*

ENV SF=1 \
    BEXHOMA_NUM_PODS=1 \
    BEXHOMA_CHILD=1
ENV BEXHOMA_HOST=www.example.com \
    BEXHOMA_PORT=9091 \
    CLICKHOUSE_PORT=9000 \
    BEXHOMA_USER=default \
    BEXHOMA_PASSWORD= \
    BEXHOMA_DATABASE=default
ENV BEXHOMA_CONNECTION=clickhouse \
    BEXHOMA_EXPERIMENT=12345 \
    BEXHOMA_EXPERIMENT_RUN=1 \
    BEXHOMA_CONFIGURATION="" \
    BEXHOMA_CLIENT=1
ENV STORE_RAW_DATA=1 \
    BEXHOMA_SYNCH_LOAD=0 \
    CLICKBENCH_ROWS=0 \
    CLICKBENCH_BATCH=0

WORKDIR /tmp
RUN mkdir -p /tmp/clickbench
COPY ./loader-common.sh /tmp/loader-common.sh
COPY ./loader_clickhouse/loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

ENTRYPOINT []
CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
