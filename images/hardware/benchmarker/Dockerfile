######################################################################################
# Dockerfile for Bexhoma - Benchmarker Hardware
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma benchmarker running sysbench, fio, or
# sockperf hardware workloads against a SUT container.
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2025-05-18
# Version: 1.0
# Description: Connects to a SUT container via SSH and runs sysbench (CPU/memory),
#   a single ENV-configurable fio (disk I/O) workload, a sockperf (single-connection
#   network latency/throughput) workload, or a netperf (many-concurrent-connection
#   TCP_RR/UDP_RR) workload directly over the SUT's sockperf/netserver ports.
#   Configuration is supplied via environment variables. A Redis message queue is
#   consulted for pod-assignment details. redis-cli and openssh-client are installed
#   for queue interaction and SSH access; jq parses fio's JSON result into KEY:VALUE
#   metrics and a CSV summary.
######################################################################################

######################################################################################
# Build sockperf from source (not packaged for Alpine/musl) — same build as
# images/hardware/sut/Dockerfile, kept in sync with it.
######################################################################################
FROM alpine:3.22 AS sockperf-builder
RUN apk add --no-cache git gcc g++ make automake autoconf libtool linux-headers musl-dev
RUN git clone --depth 1 https://github.com/Mellanox/sockperf.git /src
WORKDIR /src
RUN sed -i '/AC_SEARCH_LIBS(\[backtrace\]/d' configure.ac \
    && sed -i '/#include <execinfo.h>/d' src/os_abstract.h \
    && awk '/^void os_printf_backtrace\(void\) \{/{print; print "}"; f=1; next} f && /^\}/{f=0; next} f{next} {print}' src/os_abstract.cpp > /tmp/os_abstract.cpp \
    && mv /tmp/os_abstract.cpp src/os_abstract.cpp \
    && sed -i '1i #include <cstdio>' src/vma-xlio-redirect.cpp \
    && sed -i '1i #include <sys/time.h>' src/ticks.h
RUN ./autogen.sh && ./configure && make -j$(nproc)

######################################################################################
# Build netperf from source (not packaged for Alpine/musl either) — same build as
# images/hardware/sut/Dockerfile, kept in sync with it. Only the client binary is
# needed here (netserver runs on the SUT side).
######################################################################################
FROM alpine:3.22 AS netperf-builder
RUN apk add --no-cache git gcc g++ make automake autoconf libtool linux-headers musl-dev
RUN git clone --depth 1 https://github.com/HewlettPackard/netperf.git /src
WORKDIR /src
RUN ./autogen.sh && ./configure --enable-histogram
# netperf calls splice() and sched_setaffinity() without a declaration: an error since GCC 14, a warning before
RUN make -C src CPPFLAGS=-Wno-error=implicit-function-declaration -j$(nproc)

######################################################################################
# Download elbencho: the static binary of the release, which contains S3 support. The
# image breuner/elbencho of the same version stops with "Illegal instruction" on some CPUs.
######################################################################################
FROM alpine:3.22 AS elbencho-download
ARG ELBENCHO_VERSION=3.4-3
ARG ELBENCHO_SHA256=8e4ea36ea849fd2df402125c011caef9e467c68d7538ee957dde3421865f0ab3
RUN wget -q -O /tmp/elbencho.tar.gz https://github.com/breuner/elbencho/releases/download/v${ELBENCHO_VERSION}/elbencho-static-x86_64.tar.gz \
    && echo "${ELBENCHO_SHA256}  /tmp/elbencho.tar.gz" | sha256sum -c - \
    && tar xzf /tmp/elbencho.tar.gz -C /usr/local/bin elbencho \
    && wget -q -O /tmp/elbencho-LICENSE https://raw.githubusercontent.com/breuner/elbencho/v${ELBENCHO_VERSION}/LICENSE

FROM alpine:3.22

######################################################################################
# Environment variables — runtime configuration
######################################################################################
# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=hardware
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1
ENV BEXHOMA_CONFIGURATION=hardware
ENV BEXHOMA_CLIENT=1
ENV BEXHOMA_BENCHMARK_RUN=1
ENV BEXHOMA_DBMS=hardware

# Scaling and parallelism
ENV BEXHOMA_NUM_PODS=1
ENV BEXHOMA_CHILD=1
ENV BEXHOMA_RNGSEED=123

# Multi-tenancy (container tenancy only — see -mtb/-mtn in hardware.py)
ENV BEXHOMA_TENANT_BY=""
ENV BEXHOMA_TENANT_NUM=""

# Pod synchronisation
ENV BEXHOMA_TIME_START=0
ENV BEXHOMA_TIME_NOW=0

# SUT connection
# BEXHOMA_HOST is injected at runtime by bexhoma's manifest builder
# (configurations/manifest.py) with the SUT's real k8s service DNS name.
ENV BEXHOMA_SUT_USER=bench
ENV BEXHOMA_SUT_KEY=/root/.ssh/id_ed25519

# Hardware benchmark parameters
ENV HARDWARE_TYPE=sysbench
ENV HARDWARE_THREADS=4
ENV HARDWARE_TEST_DIR=/database/fio-test
ENV HARDWARE_SIZE=1G
ENV HARDWARE_DURATION=30

# fio workload parameters (HARDWARE_TYPE=fio only)
ENV HARDWARE_FIO_RW=randrw
ENV HARDWARE_FIO_BS=8k
ENV HARDWARE_FIO_IODEPTH=1
ENV HARDWARE_FIO_NUMJOBS=1
ENV HARDWARE_FIO_ENGINE=sync
ENV HARDWARE_FIO_FSYNC=0
ENV HARDWARE_FIO_RWMIXREAD=50

# sockperf workload parameters (HARDWARE_TYPE=sockperf only)
ENV HARDWARE_SOCKPERF_MODE=ul
ENV HARDWARE_SOCKPERF_PROTOCOL=udp
ENV HARDWARE_SOCKPERF_MSGSIZE=64
ENV HARDWARE_SOCKPERF_MPS=max
# Must stay numerically in sync with SOCKPERF_BASE_PORT/SOCKPERF_NUM_SERVERS in
# images/hardware/sut/Dockerfile — same kind of manually-synced constant as
# SSH_PORT=9091 already is between run_fio.sh/run_sysbench.sh and the SUT's
# k8s Service (see k8s/deploymenttemplate-Hardware.yml).
ENV SOCKPERF_BASE_PORT=20000
ENV SOCKPERF_NUM_SERVERS=16

# netperf workload parameters (HARDWARE_TYPE=netperf only); HARDWARE_THREADS above
# doubles as the number of concurrent netperf client instances run_netperf.sh
# launches per pod. NETPERF_CONTROL_PORT/DATA_BASE_PORT/DATA_NUM_PORTS must stay
# numerically in sync with images/hardware/sut/Dockerfile, same convention as
# SOCKPERF_BASE_PORT/SOCKPERF_NUM_SERVERS above.
ENV HARDWARE_NETPERF_PROTOCOL=tcp
ENV NETPERF_CONTROL_PORT=12865
ENV NETPERF_DATA_BASE_PORT=30000
ENV NETPERF_DATA_NUM_PORTS=64

# S3 workload parameters (HARDWARE_TYPE=s3 only). The bucket comes as BEXHOMA_S3_*
# from bexhoma (bexhoma/object_storage.py), the keys only from a Kubernetes Secret.
ENV HARDWARE_S3_SIZE=1M
ENV HARDWARE_S3_PARTSIZE=16M
ENV HARDWARE_S3_OBJECTS=16

######################################################################################
# Install SSH client, redis-cli, jq (for fio JSON result parsing), and
# libstdc++ (sockperf's only runtime dependency), ca-certificates (S3 over https)
######################################################################################
RUN apk add --no-cache openssh-client bash redis jq libstdc++ ca-certificates

######################################################################################
# Install sockperf/netperf binaries (built in the builder stages above)
######################################################################################
COPY --from=sockperf-builder /src/sockperf /usr/local/bin/sockperf
COPY --from=netperf-builder /src/src/netperf /usr/local/bin/netperf
COPY --from=elbencho-download /usr/local/bin/elbencho /usr/local/bin/elbencho

# Licences of the software of others in this image, see NOTICE
COPY --from=sockperf-builder /src/copying /licenses/sockperf-copying
COPY --from=netperf-builder /src/COPYING /licenses/netperf-COPYING
COPY --from=elbencho-download /tmp/elbencho-LICENSE /licenses/elbencho-LICENSE
COPY ./NOTICE /licenses/NOTICE

######################################################################################
# SSH private key for SUT access
######################################################################################
# No key is built into the image: bexhoma creates an ed25519 key pair per SUT
# (bexhoma/ssh.py) and mounts it at /etc/bexhoma-ssh; benchmarker.sh copies the
# private key to BEXHOMA_SUT_KEY at start.
RUN mkdir -p /root/.ssh && chmod 700 /root/.ssh

######################################################################################
# Copy benchmark scripts and entrypoint
######################################################################################
COPY run_sysbench.sh /usr/local/bin/run_sysbench.sh
COPY run_fio.sh /usr/local/bin/run_fio.sh
COPY run_sockperf.sh /usr/local/bin/run_sockperf.sh
COPY run_netperf.sh /usr/local/bin/run_netperf.sh
COPY run_s3.sh /usr/local/bin/run_s3.sh
RUN chmod +x /usr/local/bin/run_sysbench.sh /usr/local/bin/run_fio.sh /usr/local/bin/run_sockperf.sh /usr/local/bin/run_netperf.sh /usr/local/bin/run_s3.sh

COPY benchmarker.sh /benchmarker.sh
RUN chmod +x /benchmarker.sh

CMD ["/bin/bash", "-c", "/benchmarker.sh"]
