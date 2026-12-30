######################################################################################
# Dockerfile for Bexhoma - Loader ClickBench StarRocks
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for ClickBench data into StarRocks.
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-04
# Version: 1.0
# Description: Loads the unpacked hits.tsv with Stream Load (HTTP PUT, curl), one Stream
# Load per batch (-xbatch); the answer of StarRocks is read with jq. coreutils for split
# (line parts and batches), redis-cli (redis package) synchronises the loader pods.
# Build context is images/clickbench (docker build -f loader_starrocks/Dockerfile .).
######################################################################################
FROM alpine:3.22

RUN apk add --no-cache bash coreutils curl grep jq redis

ENV SF=1 \
    BEXHOMA_NUM_PODS=1 \
    BEXHOMA_CHILD=1
ENV BEXHOMA_HOST=www.example.com \
    BEXHOMA_PORT=9091 \
    STARROCKS_HTTP_PORT=8040 \
    STARROCKS_LOAD_TIMEOUT=86400 \
    BEXHOMA_USER=root \
    BEXHOMA_PASSWORD= \
    BEXHOMA_DATABASE=clickbench
ENV BEXHOMA_CONNECTION=starrocks \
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
COPY ./loader_starrocks/loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

ENTRYPOINT []
CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
