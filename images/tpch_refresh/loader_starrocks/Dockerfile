######################################################################################
# Dockerfile for Bexhoma - TPC-H Refresh Loader StarRocks
######################################################################################
#
# This Dockerfile builds an image for the TPC-H refresh stream (RF1 and RF2) on StarRocks.
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-11-29
# Version: 1.0
# Description: Applies RF1 (Stream Load of orders.tbl.u<K> and lineitem.tbl.u<K>, curl)
# and RF2 (DELETE of the order keys in delete.<K>, MariaDB client over the MySQL protocol)
# with the update files the generator initContainer left on the PVC. jq reads the
# answers of Stream Load; redis-cli synchronises with the query stream.
######################################################################################
FROM alpine:3.22

######################################################################################
# Install dependencies
######################################################################################
RUN apk add --no-cache bash curl jq mariadb-client redis

######################################################################################
# Environment variables - runtime configuration
######################################################################################
# Scaling and refresh sets
ENV SF=1 \
    TPCH_REFRESH_STREAMS=1 \
    TPCH_REFRESH_STREAM_OFFSET=0 \
    STORE_RAW_DATA=1

# Target DBMS connection (BEXHOMA_PORT is the MySQL port of the service, STARROCKS_HTTP_PORT
# the port that takes Stream Load)
ENV BEXHOMA_HOST=www.example.com \
    BEXHOMA_PORT=9091 \
    STARROCKS_HTTP_PORT=8040 \
    STARROCKS_LOAD_TIMEOUT=86400 \
    BEXHOMA_USER=root \
    BEXHOMA_PASSWORD= \
    BEXHOMA_DATABASE=tpch

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=starrocks \
    BEXHOMA_EXPERIMENT=12345 \
    BEXHOMA_EXPERIMENT_RUN=1 \
    BEXHOMA_CONFIGURATION="" \
    BEXHOMA_CLIENT=1 \
    BEXHOMA_BENCHMARK_RUN=2

######################################################################################
# Working directory and loader script
######################################################################################
WORKDIR /tmp
COPY ./loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
