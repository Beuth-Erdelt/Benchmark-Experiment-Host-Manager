-- Benchmark-Experiment-Host-Manager | experiments/tpch/Trino
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Create TPC-H tables in Trino as Iceberg tables. loadData creates the
--          schema (tpch) and runs the script in it.
--          Iceberg knows VARCHAR without a length only, and no CHAR. Order keys
--          are BIGINT (SF 1000 exceeds INTEGER).
--          File format, partitions and sort order of the files are DDL
--          parameters (ddl-parameters.config).

CREATE TABLE nation (
    n_nationkey  INTEGER NOT NULL,
    n_name       VARCHAR NOT NULL,
    n_regionkey  INTEGER NOT NULL,
    n_comment    VARCHAR
) WITH (format = '{format}');

CREATE TABLE region (
    r_regionkey  INTEGER NOT NULL,
    r_name       VARCHAR NOT NULL,
    r_comment    VARCHAR
) WITH (format = '{format}');

CREATE TABLE part (
    p_partkey      INTEGER       NOT NULL,
    p_name         VARCHAR       NOT NULL,
    p_mfgr         VARCHAR       NOT NULL,
    p_brand        VARCHAR       NOT NULL,
    p_type         VARCHAR       NOT NULL,
    p_size         INTEGER       NOT NULL,
    p_container    VARCHAR       NOT NULL,
    p_retailprice  DECIMAL(15,2) NOT NULL,
    p_comment      VARCHAR       NOT NULL
) WITH (format = '{format}');

CREATE TABLE supplier (
    s_suppkey    INTEGER       NOT NULL,
    s_name       VARCHAR       NOT NULL,
    s_address    VARCHAR       NOT NULL,
    s_nationkey  INTEGER       NOT NULL,
    s_phone      VARCHAR       NOT NULL,
    s_acctbal    DECIMAL(15,2) NOT NULL,
    s_comment    VARCHAR       NOT NULL
) WITH (format = '{format}');

CREATE TABLE partsupp (
    ps_partkey     INTEGER       NOT NULL,
    ps_suppkey     INTEGER       NOT NULL,
    ps_availqty    INTEGER       NOT NULL,
    ps_supplycost  DECIMAL(15,2) NOT NULL,
    ps_comment     VARCHAR       NOT NULL
) WITH (format = '{format}');

CREATE TABLE customer (
    c_custkey     INTEGER       NOT NULL,
    c_name        VARCHAR       NOT NULL,
    c_address     VARCHAR       NOT NULL,
    c_nationkey   INTEGER       NOT NULL,
    c_phone       VARCHAR       NOT NULL,
    c_acctbal     DECIMAL(15,2) NOT NULL,
    c_mktsegment  VARCHAR       NOT NULL,
    c_comment     VARCHAR       NOT NULL
) WITH (format = '{format}');

CREATE TABLE orders (
    o_orderkey       BIGINT        NOT NULL,
    o_custkey        INTEGER       NOT NULL,
    o_orderstatus    VARCHAR       NOT NULL,
    o_totalprice     DECIMAL(15,2) NOT NULL,
    o_orderdate      DATE          NOT NULL,
    o_orderpriority  VARCHAR       NOT NULL,
    o_clerk          VARCHAR       NOT NULL,
    o_shippriority   INTEGER       NOT NULL,
    o_comment        VARCHAR       NOT NULL
) WITH (format = '{format}'{partition_orders}{sort_orders});

CREATE TABLE lineitem (
    l_orderkey       BIGINT        NOT NULL,
    l_partkey        INTEGER       NOT NULL,
    l_suppkey        INTEGER       NOT NULL,
    l_linenumber     INTEGER       NOT NULL,
    l_quantity       DECIMAL(15,2) NOT NULL,
    l_extendedprice  DECIMAL(15,2) NOT NULL,
    l_discount       DECIMAL(15,2) NOT NULL,
    l_tax            DECIMAL(15,2) NOT NULL,
    l_returnflag     VARCHAR       NOT NULL,
    l_linestatus     VARCHAR       NOT NULL,
    l_shipdate       DATE          NOT NULL,
    l_commitdate     DATE          NOT NULL,
    l_receiptdate    DATE          NOT NULL,
    l_shipinstruct   VARCHAR       NOT NULL,
    l_shipmode       VARCHAR       NOT NULL,
    l_comment        VARCHAR       NOT NULL
) WITH (format = '{format}'{partition_lineitem}{sort_lineitem});
