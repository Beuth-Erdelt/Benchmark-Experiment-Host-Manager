######################################################################################
# Dockerfile for Bexhoma - Loader ClickBench MariaDB
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for ClickBench data into MariaDB
# (MariaDB ColumnStore).
#
# Base Image: debian:stable-20251103-slim
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-01
# Version: 1.0
# Description: Loads the unpacked hits.tsv via LOAD DATA LOCAL INFILE '/dev/stdin'.
# Build context is images/clickbench (docker build -f loader_mariadb/Dockerfile .).
######################################################################################
FROM debian:stable-20251103-slim

RUN apt-get update && apt-get install -y --no-install-recommends mariadb-client redis-tools \
    && rm -rf /var/lib/apt/lists/*

ENV SF=1
ENV BEXHOMA_NUM_PODS=1
ENV BEXHOMA_CHILD=1
ENV BEXHOMA_HOST="www.example.com"
ENV BEXHOMA_PORT=3306
ENV BEXHOMA_USER=bexhoma
ENV BEXHOMA_PASSWORD=password
ENV BEXHOMA_DATABASE=clickbench
ENV MYSQL_CLIENT_OPTIONS=""
ENV BEXHOMA_CONNECTION=mariadb
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1
ENV BEXHOMA_CONFIGURATION=""
ENV BEXHOMA_CLIENT=1
ENV STORE_RAW_DATA=1
ENV BEXHOMA_SYNCH_LOAD=0
ENV CLICKBENCH_ROWS=0
ENV CLICKBENCH_BATCH=0

WORKDIR /tmp
RUN mkdir -p /tmp/clickbench
COPY ./loader-common.sh /tmp/loader-common.sh
COPY ./loader_mariadb/loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
