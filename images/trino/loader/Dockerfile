######################################################################################
# Dockerfile for Bexhoma - Loader Trino
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for TPC-H and TPC-DS data into Trino.
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-28
# Version: 1.0
# Description: This container fills the tables of a Trino catalog from Trino's built-in
# generators (catalogs tpch and tpcds) with INSERT ... SELECT over Trino's REST protocol
# (curl). The answers of Trino are read with jq.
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
    BEXHOMA_NUM_PODS=1

# Target DBMS connection
ENV BEXHOMA_HOST=www.example.com \
    BEXHOMA_PORT=9091 \
    BEXHOMA_USER=trino \
    BEXHOMA_DATABASE=tpch

# Generator (tpch or tpcds) and catalog of the tables
ENV TRINO_SOURCE_CATALOG=tpch \
    TRINO_TARGET_CATALOG=iceberg

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=trino \
    BEXHOMA_EXPERIMENT=12345 \
    BEXHOMA_EXPERIMENT_RUN=1 \
    BEXHOMA_CONFIGURATION="" \
    BEXHOMA_CLIENT=1

# Loading control
ENV BEXHOMA_SYNCH_LOAD=0 \
    TRINO_TABLE=""

######################################################################################
# Loader script
######################################################################################
WORKDIR /tmp
COPY ./loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
