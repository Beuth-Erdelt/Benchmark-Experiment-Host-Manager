-- Benchmark-Experiment-Host-Manager | experiments/ssb/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Create the SSB star schema (4 dimensions + lineorder) in Doris.
--          loadData creates the database (ssb) and runs the script in it.
--          Column types follow doc/ssb.ddl of the generator (eyalroz/ssb-dbgen);
--          lo_orderkey is BIGINT (above SF 350 it exceeds INT). The date
--          dimension is named dates (date is a reserved word). CHAR is VARCHAR
--          (Doris keeps no blank padding).
--          All tables are Duplicate Key tables: dimensions are sorted and hashed
--          by their key; lineorder is hashed by lo_orderkey and sorted by order
--          date first, so the date filters skip data pages. The sort key is the
--          first columns of the table, so lo_orderdate comes first; the loader
--          names the columns in file order. Bloom filter indexes of lineorder,
--          buckets, compression and copies are DDL parameters
--          (ddl-parameters.config).

CREATE TABLE customer (
    c_custkey     INT          NOT NULL,
    c_name        VARCHAR(25)  NOT NULL,
    c_address     VARCHAR(25)  NOT NULL,
    c_city        VARCHAR(10)  NOT NULL,
    c_nation      VARCHAR(15)  NOT NULL,
    c_region      VARCHAR(12)  NOT NULL,
    c_phone       VARCHAR(15)  NOT NULL,
    c_mktsegment  VARCHAR(10)  NOT NULL
)
DUPLICATE KEY(c_custkey)
DISTRIBUTED BY HASH(c_custkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE supplier (
    s_suppkey  INT          NOT NULL,
    s_name     VARCHAR(25)  NOT NULL,
    s_address  VARCHAR(25)  NOT NULL,
    s_city     VARCHAR(10)  NOT NULL,
    s_nation   VARCHAR(15)  NOT NULL,
    s_region   VARCHAR(12)  NOT NULL,
    s_phone    VARCHAR(15)  NOT NULL
)
DUPLICATE KEY(s_suppkey)
DISTRIBUTED BY HASH(s_suppkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE part (
    p_partkey    INT          NOT NULL,
    p_name       VARCHAR(22)  NOT NULL,
    p_mfgr       VARCHAR(6)   NOT NULL,
    p_category   VARCHAR(7)   NOT NULL,
    p_brand1     VARCHAR(9)   NOT NULL,
    p_color      VARCHAR(11)  NOT NULL,
    p_type       VARCHAR(25)  NOT NULL,
    p_size       INT          NOT NULL,
    p_container  VARCHAR(10)  NOT NULL
)
DUPLICATE KEY(p_partkey)
DISTRIBUTED BY HASH(p_partkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE dates (
    d_datekey           INT          NOT NULL,
    d_date              VARCHAR(19)  NOT NULL,
    d_dayofweek         VARCHAR(10)  NOT NULL,
    d_month             VARCHAR(10)  NOT NULL,
    d_year              INT          NOT NULL,
    d_yearmonthnum      INT          NOT NULL,
    d_yearmonth         VARCHAR(8)   NOT NULL,
    d_daynuminweek      INT          NOT NULL,
    d_daynuminmonth     INT          NOT NULL,
    d_daynuminyear      INT          NOT NULL,
    d_monthnuminyear    INT          NOT NULL,
    d_weeknuminyear     INT          NOT NULL,
    d_sellingseason     VARCHAR(13)  NOT NULL,
    d_lastdayinweekfl   VARCHAR(1)   NOT NULL,
    d_lastdayinmonthfl  VARCHAR(1)   NOT NULL,
    d_holidayfl         VARCHAR(1)   NOT NULL,
    d_weekdayfl         VARCHAR(1)   NOT NULL
)
DUPLICATE KEY(d_datekey)
DISTRIBUTED BY HASH(d_datekey) BUCKETS 1
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE lineorder (
    lo_orderdate        INT          NOT NULL,
    lo_orderkey         BIGINT       NOT NULL,
    lo_linenumber       INT          NOT NULL,
    lo_custkey          INT          NOT NULL,
    lo_partkey          INT          NOT NULL,
    lo_suppkey          INT          NOT NULL,
    lo_orderpriority    VARCHAR(15)  NOT NULL,
    lo_shippriority     VARCHAR(1)   NOT NULL,
    lo_quantity         INT          NOT NULL,
    lo_extendedprice    INT          NOT NULL,
    lo_ordtotalprice    INT          NOT NULL,
    lo_discount         INT          NOT NULL,
    lo_revenue          INT          NOT NULL,
    lo_supplycost       INT          NOT NULL,
    lo_tax              INT          NOT NULL,
    lo_commitdate       INT          NOT NULL,
    lo_shipmode         VARCHAR(10)  NOT NULL
)
DUPLICATE KEY(lo_orderdate, lo_orderkey, lo_linenumber)
DISTRIBUTED BY HASH(lo_orderkey){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{bloom_lineorder});
