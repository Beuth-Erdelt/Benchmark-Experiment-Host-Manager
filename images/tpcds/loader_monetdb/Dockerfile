######################################################################################
# Dockerfile for Bexhoma - Loader TPC-DS MonetDB
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for TPC-DS data into MonetDB.
#
# Base Image: monetdb/monetdb:Dec2025-SP3 (the version of the SUT)
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2025-05-18
# Version: 1.0
# Description: This container loads pre-generated TPC-DS .dat files into MonetDB using
# mclient COPY ... FROM STDIN. Writes a .monetdb credentials file before loading.
# Retries on worker/producer thread errors. redis is installed via dnf.
######################################################################################
FROM monetdb/monetdb:Dec2025-SP3

# The image runs as monetdb since Dec2025-SP3; the loader installs packages and has
# always run as root
USER root

######################################################################################
# Install dependencies: redis-cli only, without upgrading the base image and
# without weak dependencies
######################################################################################
RUN dnf install -y --setopt=install_weak_deps=False redis \
    && dnf clean all \
    && rm -rf /var/cache/dnf /var/cache/yum

######################################################################################
# Environment variables — runtime configuration
######################################################################################
# Scaling and parallelism
ENV SF=1 \
    BEXHOMA_NUM_PODS=4 \
    BEXHOMA_CHILD=1 \
    BEXHOMA_RNGSEED=123

# Target DBMS connection
ENV BEXHOMA_URL=jdbc:mysql://localhost:3306/ycsb \
    BEXHOMA_HOST=www.example.com \
    BEXHOMA_PORT=3306 \
    BEXHOMA_JAR=mysql-connector-j-8.0.31.jar \
    BEXHOMA_DRIVER=com.mysql.cj.jdbc.Driver \
    BEXHOMA_USER=root \
    BEXHOMA_PASSWORD=root \
    BEXHOMA_DATABASE=demo

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=mysql \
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

######################################################################################
# Entrypoint
######################################################################################
CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
