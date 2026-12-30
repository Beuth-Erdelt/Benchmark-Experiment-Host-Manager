######################################################################################
# Dockerfile for Bexhoma - Loader ClickBench MonetDB
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for ClickBench data into MonetDB.
#
# Base Image: monetdb/monetdb:Dec2025-SP3 (the version of the SUT) (for mclient)
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-01
# Version: 1.0
# Description: Loads the unpacked hits.tsv via mclient COPY ... INTO hits FROM STDIN.
# Build context is images/clickbench (docker build -f loader_monetdb/Dockerfile .).
######################################################################################
FROM monetdb/monetdb:Dec2025-SP3

# The image runs as monetdb since Dec2025-SP3; the loader installs packages and has
# always run as root
USER root

# redis-cli and coreutils, without upgrading the base image and without weak dependencies
RUN dnf install -y --setopt=install_weak_deps=False redis coreutils \
    && dnf clean all \
    && rm -rf /var/cache/dnf /var/cache/yum

ENV SF=1 \
    BEXHOMA_NUM_PODS=1 \
    BEXHOMA_CHILD=1
ENV BEXHOMA_HOST=www.example.com \
    BEXHOMA_PORT=50000 \
    BEXHOMA_USER=monetdb \
    BEXHOMA_PASSWORD=monetdb \
    BEXHOMA_DATABASE=monetdb
ENV BEXHOMA_CONNECTION=monetdb \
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
COPY ./loader_monetdb/loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
