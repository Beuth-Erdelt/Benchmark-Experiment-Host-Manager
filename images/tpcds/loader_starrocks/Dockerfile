######################################################################################
# Dockerfile for Bexhoma - Loader TPC-DS StarRocks
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for TPC-DS data into StarRocks.
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-11-29
# Version: 1.0
# Description: This container loads pre-generated TPC-DS .dat files into StarRocks
# with Stream Load (HTTP PUT per file, curl). The column list of each table comes from the
# frontend's schema API; jq reads it and the answers of Stream Load.
# redis-cli (redis package) synchronises the loader pods.
######################################################################################
FROM alpine:3.22

######################################################################################
# Install dependencies
######################################################################################
RUN apk add --no-cache bash curl jq redis

######################################################################################
# Environment variables - runtime configuration
######################################################################################
# Scaling and parallelism
ENV SF=1 \
    BEXHOMA_NUM_PODS=4 \
    BEXHOMA_CHILD=1 \
    BEXHOMA_RNGSEED=123

# Target DBMS connection
ENV BEXHOMA_URL=jdbc:mysql://localhost:9030/tpcds \
    BEXHOMA_HOST=www.example.com \
    BEXHOMA_PORT=9091 \
    STARROCKS_HTTP_PORT=8040 \
    STARROCKS_FE_HTTP_PORT=8030 \
    STARROCKS_LOAD_TIMEOUT=86400 \
    BEXHOMA_JAR=mysql-connector-j-8.0.31.jar \
    BEXHOMA_DRIVER=com.mysql.cj.jdbc.Driver \
    BEXHOMA_USER=root \
    BEXHOMA_PASSWORD= \
    BEXHOMA_DATABASE=tpcds

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=starrocks \
    BEXHOMA_EXPERIMENT=12345 \
    BEXHOMA_EXPERIMENT_RUN=1 \
    BEXHOMA_CONFIGURATION="" \
    BEXHOMA_CLIENT=1

# Data storage and loading control
ENV STORE_RAW_DATA=0 \
    BEXHOMA_SYNCH_LOAD=0 \
    TPCDS_TABLE=""

######################################################################################
# Working directory and data folder
######################################################################################
WORKDIR /tmp
RUN mkdir -p /tmp/tpcds

######################################################################################
# Loader script
######################################################################################
COPY ./loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
