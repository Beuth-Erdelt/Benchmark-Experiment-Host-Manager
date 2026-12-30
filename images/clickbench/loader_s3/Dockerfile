######################################################################################
# Dockerfile for Bexhoma - Loader ClickBench S3
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader that uploads the ClickBench data as
# one Parquet file to the S3 bucket of the SUT (-xsrc parquet-s3).
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2026-12-28
# Version: 1.0
# Description: Uploads hits.parquet with rclone (MIT licence, multipart upload). Build
# context is images/clickbench (docker build -f loader_s3/Dockerfile .). The child index is
# read from /tmp/clickbench/BEXHOMA_CHILD written by the generator in the same pod. Bucket
# and keys are the variables BEXHOMA_S3_*, set by bexhoma.
######################################################################################
FROM alpine:3.22

RUN apk add --no-cache bash ca-certificates coreutils grep redis rclone

# Scaling and parallelism; one pod uploads the file
ENV SF=1
ENV BEXHOMA_NUM_PODS=1
ENV BEXHOMA_CHILD=1

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=postgresql
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1
ENV BEXHOMA_CONFIGURATION=""
ENV BEXHOMA_CLIENT=1

# Data and loading control
ENV STORE_RAW_DATA=1
ENV BEXHOMA_SYNCH_LOAD=0
ENV CLICKBENCH_ROWS=0
ENV CLICKBENCH_FORMAT=parquet
# parts of the upload: size and number sent at the same time (both are held in memory)
ENV CLICKBENCH_S3_CHUNK_SIZE=64Mi
ENV CLICKBENCH_S3_CONCURRENCY=8

WORKDIR /tmp
RUN mkdir -p /tmp/clickbench
COPY ./loader-common.sh /tmp/loader-common.sh
COPY ./loader_s3/loader.sh /tmp/loader.sh
RUN chmod +x /tmp/loader.sh

# no root: a loader only reads the raw data, and writes to /tmp
USER 1000:1000

CMD ["/bin/bash", "-c", "/tmp/loader.sh"]
