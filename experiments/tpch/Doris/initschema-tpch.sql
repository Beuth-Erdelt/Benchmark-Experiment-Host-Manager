-- Benchmark-Experiment-Host-Manager | experiments/tpch/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Create TPC-H tables in Doris. loadData creates the database
--          (tpch, or tenant_<n>) and runs the script in it.
--          Every table needs a key model and a distribution at creation: the
--          key columns are the TPC-H primary key of the table, hashed over the
--          tablets (orders and lineitem by order key, so their join is local).
--          Key columns must come first, so lineitem lists l_linenumber second;
--          the loader names the columns of lineitem.tbl in file order.
--          CHAR is VARCHAR: Doris keeps no blank padding. Order keys are
--          BIGINT (SF 1000 exceeds INT).
--          The key columns are the sort key as well (Doris has no separate one).
--          Key model, partitions, buckets, compression, copies,
--          colocation groups and bloom filter indexes are DDL parameters
--          (ddl-parameters.config).

CREATE TABLE nation (
    n_nationkey  INT NOT NULL,
    n_name       VARCHAR(25) NOT NULL,
    n_regionkey  INT NOT NULL,
    n_comment    VARCHAR(152)
) {table_type} KEY(n_nationkey)
DISTRIBUTED BY HASH(n_nationkey) BUCKETS 1
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE region (
    r_regionkey  INT NOT NULL,
    r_name       VARCHAR(25) NOT NULL,
    r_comment    VARCHAR(152)
) {table_type} KEY(r_regionkey)
DISTRIBUTED BY HASH(r_regionkey) BUCKETS 1
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE part (
    p_partkey      INT NOT NULL,
    p_name         VARCHAR(55) NOT NULL,
    p_mfgr         VARCHAR(25) NOT NULL,
    p_brand        VARCHAR(10) NOT NULL,
    p_type         VARCHAR(25) NOT NULL,
    p_size         INT NOT NULL,
    p_container    VARCHAR(10) NOT NULL,
    p_retailprice  DECIMAL(15,2) NOT NULL,
    p_comment      VARCHAR(23) NOT NULL
) {table_type} KEY(p_partkey)
DISTRIBUTED BY HASH(p_partkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate_part});

CREATE TABLE supplier (
    s_suppkey    INT NOT NULL,
    s_name       VARCHAR(25) NOT NULL,
    s_address    VARCHAR(40) NOT NULL,
    s_nationkey  INT NOT NULL,
    s_phone      VARCHAR(15) NOT NULL,
    s_acctbal    DECIMAL(15,2) NOT NULL,
    s_comment    VARCHAR(101) NOT NULL
) {table_type} KEY(s_suppkey)
DISTRIBUTED BY HASH(s_suppkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE partsupp (
    ps_partkey     INT NOT NULL,
    ps_suppkey     INT NOT NULL,
    ps_availqty    INT NOT NULL,
    ps_supplycost  DECIMAL(15,2) NOT NULL,
    ps_comment     VARCHAR(199) NOT NULL
) {table_type} KEY(ps_partkey, ps_suppkey)
DISTRIBUTED BY HASH(ps_partkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate_part}{bloom_partsupp});

CREATE TABLE customer (
    c_custkey     INT NOT NULL,
    c_name        VARCHAR(25) NOT NULL,
    c_address     VARCHAR(40) NOT NULL,
    c_nationkey   INT NOT NULL,
    c_phone       VARCHAR(15) NOT NULL,
    c_acctbal     DECIMAL(15,2) NOT NULL,
    c_mktsegment  VARCHAR(10) NOT NULL,
    c_comment     VARCHAR(117) NOT NULL
) {table_type} KEY(c_custkey)
DISTRIBUTED BY HASH(c_custkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE orders (
    o_orderkey       BIGINT NOT NULL,
    o_custkey        INT NOT NULL,
    o_orderstatus    VARCHAR(1) NOT NULL,
    o_totalprice     DECIMAL(15,2) NOT NULL,
    o_orderdate      DATE NOT NULL,
    o_orderpriority  VARCHAR(15) NOT NULL,
    o_clerk          VARCHAR(15) NOT NULL,
    o_shippriority   INT NOT NULL,
    o_comment        VARCHAR(79) NOT NULL
) {table_type} KEY(o_orderkey){partition_orders}
DISTRIBUTED BY HASH(o_orderkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate_orders}{bloom_orders});

CREATE TABLE lineitem (
    l_orderkey       BIGINT NOT NULL,
    l_linenumber     INT NOT NULL,
    l_partkey        INT NOT NULL,
    l_suppkey        INT NOT NULL,
    l_quantity       DECIMAL(15,2) NOT NULL,
    l_extendedprice  DECIMAL(15,2) NOT NULL,
    l_discount       DECIMAL(15,2) NOT NULL,
    l_tax            DECIMAL(15,2) NOT NULL,
    l_returnflag     VARCHAR(1) NOT NULL,
    l_linestatus     VARCHAR(1) NOT NULL,
    l_shipdate       DATE NOT NULL,
    l_commitdate     DATE NOT NULL,
    l_receiptdate    DATE NOT NULL,
    l_shipinstruct   VARCHAR(25) NOT NULL,
    l_shipmode       VARCHAR(10) NOT NULL,
    l_comment        VARCHAR(44) NOT NULL
) {table_type} KEY(l_orderkey, l_linenumber){partition_lineitem}
DISTRIBUTED BY HASH(l_orderkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate_orders}{bloom_lineitem});
