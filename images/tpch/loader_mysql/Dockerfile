######################################################################################
# Dockerfile for Bexhoma - Loader TPC-H MySQL
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader for TPC-H data into MySQL.
#
# Base Image: debian:stable-20240110-slim
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2025-05-18
# Version: 1.0
# Description: This container loads pre-generated TPC-H .tbl files into MySQL using
# mysql LOAD DATA LOCAL INFILE with per-table NULLIF column mappings. The child index
# is read from /tmp/tpch/BEXHOMA_CHILD. Sets BEXHOMA_DATABASE=$BEXHOMA_VOLUME at
# runtime. nation and region are only loaded by pod 1. mysql (default-mysql-client) and
# redis-cli (redis-tools) are installed via apt.
######################################################################################
FROM debian:stable-20240110-slim

######################################################################################
# Install dependencies: redis-cli, MySQL client
######################################################################################
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update --allow-releaseinfo-change \
    && apt-get install -y --no-install-recommends wget gnupg lsb-release ca-certificates redis-tools \
    && rm -rf /var/lib/apt/lists/*
RUN wget https://dev.mysql.com/get/mysql-apt-config_0.8.36-1_all.deb \
    && dpkg -i mysql-apt-config_0.8.36-1_all.deb \
    && rm mysql-apt-config_0.8.36-1_all.deb
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        locales \
        default-mysql-client \
    && rm -rf /var/lib/apt/lists/* \
    && localedef -i en_US -c -f UTF-8 -A /usr/share/locale/locale.alias en_US.UTF-8
ENV LANG=en_US.utf8

######################################################################################
# Environment variables — runtime configuration
######################################################################################
# Scaling and parallelism
ENV SF=1
ENV BEXHOMA_NUM_PODS=4
ENV BEXHOMA_CHILD=1
ENV BEXHOMA_RNGSEED=123

# Target DBMS connection
ENV BEXHOMA_HOST="www.example.com"
ENV BEXHOMA_PORT=3306
ENV BEXHOMA_USER=root
ENV BEXHOMA_PASSWORD=root
ENV BEXHOMA_DATABASE=demo
ENV BEXHOMA_VOLUME=""
# Unused/compatibility
ENV BEXHOMA_URL=jdbc:mysql://localhost:3306/ycsb
ENV BEXHOMA_JAR=mysql-connector-j-8.0.31.jar
ENV BEXHOMA_DRIVER=com.mysql.cj.jdbc.Driver

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=mysql
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1
ENV BEXHOMA_CONFIGURATION=""
ENV BEXHOMA_CLIENT=1

# Data storage and loading control
ENV STORE_RAW_DATA=0
ENV BEXHOMA_SYNCH_LOAD=0
ENV TPCH_TABLE=""
ENV MYSQL_LOADING_FROM=LOCAL

######################################################################################
# Working directory and data folder
######################################################################################
WORKDIR /tmp
RUN mkdir -p /tmp/tpch

######################################################################################
# Loader script
######################################################################################
COPY ./loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

######################################################################################
# Entrypoint
######################################################################################
CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
