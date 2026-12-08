######################################################################################
# Dockerfile for Bexhoma - Generator YCSB
######################################################################################
#
# This Dockerfile builds an image for a Bexhoma loader running YCSB load phase
# to populate a target DBMS.
#
# Base Image: alpine:3.15
#
# Author: Patrick K. Erdelt
# Email: patrick.erdelt@bht-berlin.de
# Date: 2025-05-18
# Version: 1.0
# Description: Runs the YCSB 'load' phase to generate and ingest data into a DBMS.
#   Configuration is supplied via environment variables.
#   A Redis message queue is consulted for pod-assignment details.
#   Java 8 JRE, Python 2, redis-cli, jemalloc, and JDBC drivers are installed.
######################################################################################

######################################################################################
# Build stage: the aerospike binding of YCSB against the Aerospike Java client 10.x
######################################################################################
# The binding of YCSB 0.17.0 brings the client 3.1.2, older than the oldest client that
# Aerospike supports for server 8.x (6.0.0), and replaces a record on update (all fields
# not updated are lost). aerospike/AerospikeClient.java is that binding with two changes,
# see its header. The jars come from Maven Central and are checked by their SHA-1.
FROM alpine:3.15 AS aerospike-binding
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

FROM alpine:3.15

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
# Install Java 8 JRE and download YCSB
######################################################################################
RUN apk update && apk add --update curl openjdk8-jre && \
    mkdir -p /opt && cd /opt && \
    curl -O --location https://github.com/brianfrankcooper/YCSB/releases/download/${YCSB_VERSION}/ycsb-${YCSB_VERSION}.tar.gz && \
    tar xfz *.tar.gz && \
    rm -rf *.tar.gz

RUN mv "${YCSB}-${YCSB_VERSION}" "${YCSB}"

# aerospike binding from the build stage instead of the one of YCSB 0.17.0
COPY --from=aerospike-binding /build/lib/ /tmp/aerospike-lib/
COPY --from=aerospike-binding /build/licenses/ /licenses/aerospike/
RUN rm -f "${YCSB}"/aerospike-binding/lib/*.jar && \
    mv /tmp/aerospike-lib/*.jar "${YCSB}"/aerospike-binding/lib/ && \
    rm -rf /tmp/aerospike-lib

WORKDIR "${YCSB}"

######################################################################################
# Install shell utilities and C build toolchain
######################################################################################
RUN apk add --no-cache \
    bash \
    nano \
    make \
    cmake \
    gcc \
    libc-dev \
    build-base \
    git \
    autoconf \
    automake \
    libtool

######################################################################################
# Build and install jemalloc from source
######################################################################################
RUN git clone https://github.com/jemalloc/jemalloc.git /tmp/jemalloc && \
    cd /tmp/jemalloc && \
    ./autogen.sh && \
    ./configure --prefix=/usr/local && \
    make -j$(nproc) && \
    make install && \
    mkdir -p /licenses && cp COPYING /licenses/jemalloc-COPYING && \
    rm -rf /tmp/jemalloc

######################################################################################
# Build and install redis-cli from source
######################################################################################
RUN cd /tmp && \
    wget http://download.redis.io/redis-stable.tar.gz && \
    tar xvzf redis-stable.tar.gz && \
    cd redis-stable && \
    make redis-cli && \
    cp src/redis-cli /usr/local/bin/ && \
    chmod 755 /usr/local/bin/redis-cli && \
    mkdir -p /licenses/redis && cp LICENSE.txt /licenses/redis/ && \
    { cp REDISCONTRIBUTIONS.txt /licenses/redis/ || true; } && \
    rm -rf /tmp/redis-stable /tmp/redis-stable.tar.gz

######################################################################################
# Install Python 2
######################################################################################
ENV PYTHONUNBUFFERED=1
RUN apk add --update --no-cache python2 && \
    ln -sf /usr/bin/python2.7 /usr/bin/python && \
    python2 -m ensurepip && \
    pip install --no-cache --upgrade pip setuptools

######################################################################################
# Install JDBC drivers into jars/
######################################################################################
RUN mkdir -p jars

# PostgreSQL 42.5.0
RUN wget https://jdbc.postgresql.org/download/postgresql-42.5.0.jar --no-check-certificate && \
    cp postgresql-42.5.0.jar jars/

# MySQL 8.0.31
RUN wget https://dev.mysql.com/get/Downloads/Connector-J/mysql-connector-j-8.0.31.tar.gz && \
    tar -zxvf mysql-connector-j-8.0.31.tar.gz && \
    cp mysql-connector-j-8.0.31/mysql-connector-j-8.0.31.jar jars/

# MariaDB 3.1.0
RUN wget https://dlm.mariadb.com/2678616/Connectors/java/connector-java-3.1.0/mariadb-java-client-3.1.0.jar && \
    cp mariadb-java-client-3.1.0.jar jars/

# MonetDB 3.2 (jre8)
RUN wget https://www.monetdb.org/downloads/Java/archive/monetdb-jdbc-3.2.jre8.jar --no-check-certificate && \
    cp monetdb-jdbc-3.2.jre8.jar jars/

# SingleStore 1.1.4
RUN wget https://github.com/memsql/S2-JDBC-Connector/releases/download/v1.1.4/singlestore-jdbc-client-1.1.4.jar && \
    cp singlestore-jdbc-client-1.1.4.jar jars/

# Kinetica 7.1.8.7
RUN wget https://github.com/kineticadb/kinetica-client-jdbc/archive/refs/tags/v7.1.8.7.tar.gz && \
    tar -zxvf v7.1.8.7.tar.gz && \
    cp kinetica-client-jdbc-7.1.8.7/kinetica-jdbc-7.1.8.7-jar-with-dependencies.jar jars/

# YugabyteDB 42.3.5-yb-2
RUN wget https://github.com/yugabyte/pgjdbc/releases/download/v42.3.5-yb-2/jdbc-yugabytedb-42.3.5-yb-2.jar && \
    cp jdbc-yugabytedb-42.3.5-yb-2.jar jars/

# YugabyteDB 42.7.3-yb-3
RUN wget https://github.com/yugabyte/pgjdbc/releases/download/v42.7.3-yb-3/jdbc-yugabytedb-42.7.3-yb-3.jar && \
    cp jdbc-yugabytedb-42.7.3-yb-3.jar jars/

# SQL Server 9.4.1 (jre8): the last driver with encrypt=false by default; the JDBC binding of YCSB
# splits db.url at ";" (shards), so a SQL Server URL cannot carry encrypt or trustServerCertificate
RUN wget https://repo1.maven.org/maven2/com/microsoft/sqlserver/mssql-jdbc/9.4.1.jre8/mssql-jdbc-9.4.1.jre8.jar && \
    cp mssql-jdbc-9.4.1.jre8.jar jars/

# Oracle Database 23.26.3 (ojdbc8 runs on the Java 8 of YCSB); scans of the JDBC binding use LIMIT,
# which Oracle does not have, so workload E does not run
RUN wget https://repo1.maven.org/maven2/com/oracle/database/jdbc/ojdbc8/23.26.3.0.0/ojdbc8-23.26.3.0.0.jar && \
    cp ojdbc8-23.26.3.0.0.jar jars/

# Licences of the software of others in this image, see NOTICE
# (texts of the versions above; standard licence texts from SPDX)
COPY ./NOTICE /licenses/NOTICE
RUN mkdir -p /licenses/jdbc /licenses/ycsb && \
    cp LICENSE.txt NOTICE.txt /licenses/ycsb/ && \
    cp mysql-connector-j-8.0.31/LICENSE /licenses/jdbc/mysql-connector-j-LICENSE && \
    cp kinetica-client-jdbc-7.1.8.7/LICENSE /licenses/jdbc/kinetica-jdbc-LICENSE && \
    cd /licenses/jdbc && \
    wget -q -O postgresql-jdbc-LICENSE https://raw.githubusercontent.com/pgjdbc/pgjdbc/REL42.5.0/LICENSE && \
    wget -q -O mariadb-java-client-LGPL-2.1-or-later.txt https://raw.githubusercontent.com/spdx/license-list-data/v3.25.0/text/LGPL-2.1-or-later.txt && \
    wget -q -O monetdb-jdbc-MPL-2.0.txt https://raw.githubusercontent.com/spdx/license-list-data/v3.25.0/text/MPL-2.0.txt && \
    wget -q -O singlestore-jdbc-LICENSE https://raw.githubusercontent.com/memsql/S2-JDBC-Connector/v1.1.4/LICENSE && \
    wget -q -O yugabytedb-jdbc-LICENSE https://raw.githubusercontent.com/yugabyte/pgjdbc/v42.3.5-yb-2/LICENSE && \
    wget -q -O mssql-jdbc-LICENSE https://raw.githubusercontent.com/microsoft/mssql-jdbc/v9.4.1/LICENSE && \
    wget -q -O ojdbc8-oracle-free-use-terms.html https://www.oracle.com/downloads/licenses/oracle-free-license.html

######################################################################################
# Copy workload templates and entrypoint script
######################################################################################
COPY ./workloads ./workloads

COPY ./generator.sh /tmp/generator.sh
RUN ["chmod", "+x", "/tmp/generator.sh"]
CMD ["/bin/bash", "-c", "/tmp/generator.sh"]
