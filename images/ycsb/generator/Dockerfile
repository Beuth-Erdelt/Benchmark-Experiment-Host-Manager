######################################################################################
# Dockerfile for Bexhoma - Generator YCSB
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader running YCSB load phase
# to populate a target DBMS.
#
# Base Image: alpine:3.22
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2025-05-18
# Version: 1.0
# Description: Runs the YCSB 'load' phase to generate and ingest data into a DBMS.
#   Configuration is supplied via environment variables.
#   A Redis message queue is consulted for pod-assignment details.
#   Java 8 JRE, Python 3 (bin/ycsb), redis-cli and JDBC drivers are installed.
#   Build and download stages keep compilers and archives out of the image; of the
#   bindings of YCSB only those Bexhoma uses are kept.
######################################################################################

######################################################################################
# Build stage: the aerospike binding of YCSB against the Aerospike Java client 10.x
######################################################################################
# The binding of YCSB 0.17.0 brings the client 3.1.2, older than the oldest client that
# Aerospike supports for server 8.x (6.0.0), and replaces a record on update (all fields
# not updated are lost). aerospike/AerospikeClient.java is that binding with two changes,
# see its header. The jars come from Maven Central and are checked by their SHA-1.
FROM alpine:3.22 AS aerospike-binding
RUN apk add --no-cache openjdk8 curl
WORKDIR /build
RUN mkdir -p lib core src/site/ycsb/db classes && \
    fetch() { curl -sSfL -o "$2/$(basename "$1")" "https://repo1.maven.org/maven2/$1" && echo "$3  $2/$(basename "$1")" | sha1sum -c -; } && \
    fetch com/aerospike/aerospike-client-jdk8/10.5.0/aerospike-client-jdk8-10.5.0.jar lib cf98b27e860811621e59d258813b8596e8948c37 && \
    fetch org/gnu/gnu-crypto/2.0.1/gnu-crypto-2.0.1.jar lib f53ad21694351e9cc3b4bfb2f5c1bb68aa4d2bae && \
    fetch org/luaj/luaj-jse/3.0.1/luaj-jse-3.0.1.jar lib 99245b2df284805e1cb835e9be47c243f9717511 && \
    fetch org/mindrot/jbcrypt/0.4/jbcrypt-0.4.jar lib af7e61017f73abb18ac4e036954f9f28c6366c07 && \
    fetch org/yaml/snakeyaml/2.4/snakeyaml-2.4.jar lib e0666b825b796f85521f02360e77f4c92c5a7a07 && \
    fetch site/ycsb/core/0.17.0/core-0.17.0.jar core d47f6ddaedd1c2e531e5ed73eecdde140d4f7aa9
COPY ./aerospike/AerospikeClient.java src/site/ycsb/db/AerospikeClient.java
RUN javac -source 8 -target 8 -cp "lib/*:core/*" -d classes src/site/ycsb/db/AerospikeClient.java && \
    jar cf lib/aerospike-binding-0.17.0-bexhoma.jar -C classes . && \
    mkdir -p licenses && \
    curl -sSfL -o licenses/aerospike-client-java-LICENSE.md https://raw.githubusercontent.com/aerospike/aerospike-client-java/10.5.0/LICENSE.md && \
    curl -sSfL -o licenses/luaj-README-MIT.html https://raw.githubusercontent.com/luaj/luaj/v3.0.1/README.html && \
    curl -sSfL -o licenses/jbcrypt-LICENSE https://raw.githubusercontent.com/jeremyh/jBCrypt/e015c2c110ab7cf544400893f3543b45f359ff58/LICENSE && \
    curl -sSfL -o licenses/snakeyaml-Apache-2.0.txt https://raw.githubusercontent.com/spdx/license-list-data/v3.25.0/text/Apache-2.0.txt && \
    curl -sSfL -o licenses/gnu-crypto-GPL-2.0-or-later.txt https://raw.githubusercontent.com/spdx/license-list-data/v3.25.0/text/GPL-2.0-or-later.txt && \
    curl -sSfL -o licenses/gnu-crypto-Classpath-exception-2.0.txt https://raw.githubusercontent.com/spdx/license-list-data/v3.25.0/text/Classpath-exception-2.0.txt

######################################################################################
# Build stage: redis-cli from source
######################################################################################
FROM alpine:3.22 AS redis-cli
RUN apk add --no-cache build-base linux-headers
RUN mkdir -p /out/licenses/redis && cd /tmp && \
    wget -q http://download.redis.io/redis-stable.tar.gz && \
    tar xzf redis-stable.tar.gz && \
    cd redis-stable && \
    make redis-cli && \
    cp src/redis-cli /out/redis-cli && \
    cp LICENSE.txt /out/licenses/redis/ && \
    { cp REDISCONTRIBUTIONS.txt /out/licenses/redis/ || true; }

######################################################################################
# Download stage: YCSB with the bindings Bexhoma uses, JDBC drivers, licence texts
######################################################################################
FROM alpine:3.22 AS download
RUN apk add --no-cache curl python3
ENV YCSB_VERSION=0.17.0
WORKDIR /download

# YCSB; Bexhoma runs the bindings jdbc, redis, cassandra-cql, aerospike and mongodb only,
# the other bindings (about 840 MB) are removed
RUN curl -sSfL -O https://github.com/brianfrankcooper/YCSB/releases/download/${YCSB_VERSION}/ycsb-${YCSB_VERSION}.tar.gz && \
    tar xzf ycsb-${YCSB_VERSION}.tar.gz && \
    mv ycsb-${YCSB_VERSION} ycsb && \
    rm ycsb-${YCSB_VERSION}.tar.gz && \
    cd ycsb && \
    for d in *-binding; do \
        case "$d" in \
            jdbc-binding|redis-binding|cassandra-binding|aerospike-binding|mongodb-binding) ;; \
            *) rm -rf "$d" ;; \
        esac; \
    done

# bin/ycsb of YCSB 0.17.0 is written in Python 2, which Alpine no longer has: convert it to
# Python 3 (lib2to3 is part of Python up to 3.12)
RUN sed -i -e '1s/python$/python3/' -e 's/io\.BytesIO/io.StringIO/' ycsb/bin/ycsb && \
    python3 -W ignore -m lib2to3 -w -n ycsb/bin/ycsb && \
    python3 -m py_compile ycsb/bin/ycsb && rm -rf ycsb/bin/__pycache__

# aerospike binding from the build stage instead of the one of YCSB 0.17.0
COPY --from=aerospike-binding /build/lib/ /tmp/aerospike-lib/
RUN rm -f ycsb/aerospike-binding/lib/*.jar && \
    mv /tmp/aerospike-lib/*.jar ycsb/aerospike-binding/lib/

# JDBC drivers into jars/:
# PostgreSQL 42.5.0, MariaDB 3.1.0, MonetDB 3.2 (jre8), SingleStore 1.1.4,
# YugabyteDB 42.3.5-yb-2 and 42.7.3-yb-3,
# SQL Server 9.4.1 (jre8): the last driver with encrypt=false by default; the JDBC binding of YCSB
#   splits db.url at ";" (shards), so a SQL Server URL cannot carry encrypt or trustServerCertificate,
# Oracle Database 23.26.3 (ojdbc8 runs on the Java 8 of YCSB); scans of the JDBC binding use LIMIT,
#   which Oracle does not have, so workload E does not run
RUN mkdir -p ycsb/jars && cd ycsb/jars && \
    curl -sSfL -O https://jdbc.postgresql.org/download/postgresql-42.5.0.jar && \
    curl -sSfL -O https://dlm.mariadb.com/2678616/Connectors/java/connector-java-3.1.0/mariadb-java-client-3.1.0.jar && \
    curl -sSfL -O https://www.monetdb.org/downloads/Java/archive/monetdb-jdbc-3.2.jre8.jar && \
    curl -sSfL -O https://github.com/memsql/S2-JDBC-Connector/releases/download/v1.1.4/singlestore-jdbc-client-1.1.4.jar && \
    curl -sSfL -O https://github.com/yugabyte/pgjdbc/releases/download/v42.3.5-yb-2/jdbc-yugabytedb-42.3.5-yb-2.jar && \
    curl -sSfL -O https://github.com/yugabyte/pgjdbc/releases/download/v42.7.3-yb-3/jdbc-yugabytedb-42.7.3-yb-3.jar && \
    curl -sSfL -O https://repo1.maven.org/maven2/com/microsoft/sqlserver/mssql-jdbc/9.4.1.jre8/mssql-jdbc-9.4.1.jre8.jar && \
    curl -sSfL -O https://repo1.maven.org/maven2/com/oracle/database/jdbc/ojdbc8/23.26.3.0.0/ojdbc8-23.26.3.0.0.jar

# MySQL 8.0.31 and Kinetica 7.1.8.7 come as archives: keep the jar and the licence only
RUN mkdir -p licenses/jdbc && cd /tmp && \
    curl -sSfL -O https://dev.mysql.com/get/Downloads/Connector-J/mysql-connector-j-8.0.31.tar.gz && \
    tar xzf mysql-connector-j-8.0.31.tar.gz && \
    cp mysql-connector-j-8.0.31/mysql-connector-j-8.0.31.jar /download/ycsb/jars/ && \
    cp mysql-connector-j-8.0.31/LICENSE /download/licenses/jdbc/mysql-connector-j-LICENSE && \
    curl -sSfL -O https://github.com/kineticadb/kinetica-client-jdbc/archive/refs/tags/v7.1.8.7.tar.gz && \
    tar xzf v7.1.8.7.tar.gz && \
    cp kinetica-client-jdbc-7.1.8.7/kinetica-jdbc-7.1.8.7-jar-with-dependencies.jar /download/ycsb/jars/ && \
    cp kinetica-client-jdbc-7.1.8.7/LICENSE /download/licenses/jdbc/kinetica-jdbc-LICENSE && \
    rm -rf /tmp/*

# Licences of the software of others in this image, see NOTICE
# (texts of the versions above; standard licence texts from SPDX)
COPY --from=aerospike-binding /build/licenses/ licenses/aerospike/
RUN mkdir -p licenses/ycsb && \
    cp ycsb/LICENSE.txt ycsb/NOTICE.txt licenses/ycsb/ && \
    cd licenses/jdbc && \
    curl -sSfL -o postgresql-jdbc-LICENSE https://raw.githubusercontent.com/pgjdbc/pgjdbc/REL42.5.0/LICENSE && \
    curl -sSfL -o mariadb-java-client-LGPL-2.1-or-later.txt https://raw.githubusercontent.com/spdx/license-list-data/v3.25.0/text/LGPL-2.1-or-later.txt && \
    curl -sSfL -o monetdb-jdbc-MPL-2.0.txt https://raw.githubusercontent.com/spdx/license-list-data/v3.25.0/text/MPL-2.0.txt && \
    curl -sSfL -o singlestore-jdbc-LICENSE https://raw.githubusercontent.com/memsql/S2-JDBC-Connector/v1.1.4/LICENSE && \
    curl -sSfL -o yugabytedb-jdbc-LICENSE https://raw.githubusercontent.com/yugabyte/pgjdbc/v42.3.5-yb-2/LICENSE && \
    curl -sSfL -o mssql-jdbc-LICENSE https://raw.githubusercontent.com/microsoft/mssql-jdbc/v9.4.1/LICENSE && \
    curl -sSfL -o ojdbc8-oracle-free-use-terms.html https://www.oracle.com/downloads/licenses/oracle-free-license.html

######################################################################################
# Final image
######################################################################################
FROM alpine:3.22

######################################################################################
# Environment variables — runtime configuration
######################################################################################
# YCSB installation paths
ENV YCSB_VERSION=0.17.0
ENV YCSB=/opt/ycsb
ENV PATH=${PATH}:/usr/bin

# Scaling and parallelism
ENV SF=1
ENV BEXHOMA_NUM_PODS=4
ENV BEXHOMA_CHILD=1
ENV BEXHOMA_RNGSEED=123

# Target DBMS connection (JDBC defaults; override for Redis)
ENV BEXHOMA_DBMS_TYPE=jdbc
ENV BEXHOMA_URL=jdbc:mysql://localhost:3306/ycsb
ENV BEXHOMA_HOST=www.example.com
ENV BEXHOMA_PORT=3306
ENV BEXHOMA_JAR=mysql-connector-j-8.0.31.jar
ENV BEXHOMA_DRIVER=com.mysql.cj.jdbc.Driver
ENV BEXHOMA_USER=root
ENV BEXHOMA_PASSWORD=root
ENV DATABASE=demo

# Bexhoma experiment identity
ENV BEXHOMA_CONNECTION=mysql
ENV BEXHOMA_EXPERIMENT=12345
ENV BEXHOMA_EXPERIMENT_RUN=1

# Pod synchronisation
ENV BEXHOMA_SYNCH_LOAD=1
ENV BEXHOMA_TIME_START=0
ENV BEXHOMA_TIME_NOW=0

# YCSB workload parameters
ENV YCSB_THREADCOUNT=1
ENV YCSB_TARGET=10000
ENV YCSB_STATUS_INTERVAL=10
ENV YCSB_STATUS=0
ENV YCSB_WORKLOAD=a
ENV YCSB_BATCHSIZE=""
ENV YCSB_MEASUREMENT_TYPE=hdrhistogram
ENV YCSB_USE_HOSTLIST=0
ENV YCSB_INSERTORDER=hashed

######################################################################################
# Install bash, Java 8 JRE and Python 2 (bin/ycsb is a Python 2 script)
######################################################################################
ENV PYTHONUNBUFFERED=1
RUN apk add --no-cache bash openjdk8-jre python3

######################################################################################
# YCSB, JDBC drivers, redis-cli and licence texts from the build stages
######################################################################################
COPY --from=download /download/ycsb/ ${YCSB}/
COPY --from=download /download/licenses/ /licenses/
COPY --from=redis-cli /out/redis-cli /usr/local/bin/redis-cli
COPY --from=redis-cli /out/licenses/ /licenses/
COPY ./NOTICE /licenses/NOTICE

WORKDIR "${YCSB}"

######################################################################################
# Copy workload templates and entrypoint script
######################################################################################
COPY ./workloads ./workloads

COPY ./generator.sh /tmp/generator.sh
RUN ["chmod", "+x", "/tmp/generator.sh"]
CMD ["/bin/bash", "-c", "/tmp/generator.sh"]
