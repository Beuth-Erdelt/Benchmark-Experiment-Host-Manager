######################################################################################
# Dockerfile for Bexhoma - Generator TPC-DS
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma generator for TPC-DS data.
#
# Base Image: debian:stable-20251103-slim
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2025-05-18
# Version: 1.0
# Description: This container generates TPC-DS .dat files (pipe-delimited) using the
# pre-compiled dsdgen binary. In multi-pod mode each pod generates its share
# (dsdgen -parallel <N> -child <i>). customer.dat is converted from ISO-8859-1 to
# UTF-8 when TRANSFORM_RAW_DATA=1. The child index is obtained from a Redis queue.
# redis-cli (redis-tools) is installed via apt.
######################################################################################
FROM debian:stable-20251103-slim

######################################################################################
# Install Redis client for message queue interaction
######################################################################################
RUN apt-get update && apt-get install -y --no-install-recommends \
    redis-tools \
    && rm -rf /var/lib/apt/lists/*

######################################################################################
# Copy TPC-DS generator files
######################################################################################
COPY ./tpc_eula.txt ./tpc_eula.txt

# Licences of the software of others in this image, see NOTICE. TPC EULA
# clause 9: every copy carries the complete EULA and the legend below.
COPY ./tpc_eula.txt /licenses/tpc_eula.txt
COPY ./NOTICE /licenses/NOTICE
LABEL org.opencontainers.image.licenses="AGPL-3.0-or-later AND LicenseRef-TPC-EULA" \
      org.opencontainers.image.description="THE TPC SOFTWARE IS AVAILABLE WITHOUT CHARGE FROM TPC."
COPY ./tpcds.idx /tmp/tpcds.idx
COPY ./dsdgen /tmp/dsdgen
RUN chmod +x /tmp/dsdgen

COPY ./generator.sh /tmp/generator.sh
RUN chmod +x /tmp/generator.sh

######################################################################################
# Environment variables — runtime configuration
######################################################################################
# Scaling and parallelism
ENV SF=1
ENV BEXHOMA_NUM_PODS=4
ENV BEXHOMA_CHILD=1
ENV BEXHOMA_RNGSEED=123

# Data storage
ENV STORE_RAW_DATA=0
ENV STORE_RAW_DATA_RECREATE=0
ENV TRANSFORM_RAW_DATA=1

# Target DBMS connection (declared for compatibility; not used during generation)
ENV BEXHOMA_URL=jdbc:mysql://localhost:3306/ycsb
ENV BEXHOMA_HOST=www.example.com
ENV BEXHOMA_PORT=3306
ENV BEXHOMA_JAR=mysql-connector-j-8.0.31.jar
ENV BEXHOMA_DRIVER=com.mysql.cj.jdbc.Driver
ENV BEXHOMA_USER=root
ENV BEXHOMA_PASSWORD=root
ENV BEXHOMA_DATABASE=demo

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=mysql
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1
ENV BEXHOMA_CONFIGURATION=""
ENV BEXHOMA_CLIENT=1

# Pod synchronisation
ENV BEXHOMA_SYNCH_GENERATE=0

######################################################################################
# Working directory and data folder
######################################################################################
WORKDIR /tmp
RUN mkdir -p /tmp/tpcds

######################################################################################
# Entrypoint
######################################################################################
CMD ["/bin/bash", "-c", "/tmp/generator.sh"]
