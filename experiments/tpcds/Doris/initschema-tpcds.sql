-- Benchmark-Experiment-Host-Manager | experiments/tpcds/Doris
-- Authors: Patrick K. Erdelt
-- Copyright (C) 2026 Patrick K. Erdelt
-- SPDX-License-Identifier: AGPL-3.0-or-later
-- See LICENSE for details.
-- Purpose: Create the 25 TPC-DS tables in Doris. loadData creates the
--          database (tpcds) and runs the script in it.
--          All tables are Duplicate Key tables (Doris' default key model):
--          the sort key is the first columns of a table (Doris has no separate
--          one), so dimensions are sorted by their key, sales and returns by
--          their date (the column order is that of the files). The tablets are
--          hashed by the TPC-DS key (sales and returns of a channel by item, so
--          their join on item and ticket/order number is local);
--          dbgen_version has no key and one bucket. Columns without NOT NULL
--          in the TPC-DS schema are nullable. CHAR is VARCHAR (Doris keeps
--          no blank padding), TIME is VARCHAR(8).
--          Buckets, compression, copies and the colocation group of the sales
--          and returns tables are DDL parameters (ddl-parameters.config).
CREATE TABLE dbgen_version (
    dv_version       VARCHAR(16),
    dv_create_date   DATE,
    dv_create_time   VARCHAR(8),
    dv_cmdline_args  VARCHAR(200)
)
DISTRIBUTED BY RANDOM BUCKETS 1
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE customer_address (
    ca_address_sk     INT NOT NULL,
    ca_address_id     VARCHAR(16) NOT NULL,
    ca_street_number  VARCHAR(10),
    ca_street_name    VARCHAR(60),
    ca_street_type    VARCHAR(15),
    ca_suite_number   VARCHAR(10),
    ca_city           VARCHAR(60),
    ca_county         VARCHAR(30),
    ca_state          VARCHAR(2),
    ca_zip            VARCHAR(10),
    ca_country        VARCHAR(20),
    ca_gmt_offset     DECIMAL(5,2),
    ca_location_type  VARCHAR(20)
)
DUPLICATE KEY(ca_address_sk)
DISTRIBUTED BY HASH(ca_address_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE customer_demographics (
    cd_demo_sk             INT NOT NULL,
    cd_gender              VARCHAR(1),
    cd_marital_status      VARCHAR(1),
    cd_education_status    VARCHAR(20),
    cd_purchase_estimate   INT,
    cd_credit_rating       VARCHAR(10),
    cd_dep_count           INT,
    cd_dep_employed_count  INT,
    cd_dep_college_count   INT
)
DUPLICATE KEY(cd_demo_sk)
DISTRIBUTED BY HASH(cd_demo_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE date_dim (
    d_date_sk            INT NOT NULL,
    d_date_id            VARCHAR(16) NOT NULL,
    d_date               DATE,
    d_month_seq          INT,
    d_week_seq           INT,
    d_quarter_seq        INT,
    d_year               INT,
    d_dow                INT,
    d_moy                INT,
    d_dom                INT,
    d_qoy                INT,
    d_fy_year            INT,
    d_fy_quarter_seq     INT,
    d_fy_week_seq        INT,
    d_day_name           VARCHAR(9),
    d_quarter_name       VARCHAR(6),
    d_holiday            VARCHAR(1),
    d_weekend            VARCHAR(1),
    d_following_holiday  VARCHAR(1),
    d_first_dom          INT,
    d_last_dom           INT,
    d_same_day_ly        INT,
    d_same_day_lq        INT,
    d_current_day        VARCHAR(1),
    d_current_week       VARCHAR(1),
    d_current_month      VARCHAR(1),
    d_current_quarter    VARCHAR(1),
    d_current_year       VARCHAR(1)
)
DUPLICATE KEY(d_date_sk)
DISTRIBUTED BY HASH(d_date_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE warehouse (
    w_warehouse_sk     INT NOT NULL,
    w_warehouse_id     VARCHAR(16) NOT NULL,
    w_warehouse_name   VARCHAR(20),
    w_warehouse_sq_ft  INT,
    w_street_number    VARCHAR(10),
    w_street_name      VARCHAR(60),
    w_street_type      VARCHAR(15),
    w_suite_number     VARCHAR(10),
    w_city             VARCHAR(60),
    w_county           VARCHAR(30),
    w_state            VARCHAR(2),
    w_zip              VARCHAR(10),
    w_country          VARCHAR(20),
    w_gmt_offset       DECIMAL(5,2)
)
DUPLICATE KEY(w_warehouse_sk)
DISTRIBUTED BY HASH(w_warehouse_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE ship_mode (
    sm_ship_mode_sk  INT NOT NULL,
    sm_ship_mode_id  VARCHAR(16) NOT NULL,
    sm_type          VARCHAR(30),
    sm_code          VARCHAR(10),
    sm_carrier       VARCHAR(20),
    sm_contract      VARCHAR(20)
)
DUPLICATE KEY(sm_ship_mode_sk)
DISTRIBUTED BY HASH(sm_ship_mode_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE time_dim (
    t_time_sk    INT NOT NULL,
    t_time_id    VARCHAR(16) NOT NULL,
    t_time       INT,
    t_hour       INT,
    t_minute     INT,
    t_second     INT,
    t_am_pm      VARCHAR(2),
    t_shift      VARCHAR(20),
    t_sub_shift  VARCHAR(20),
    t_meal_time  VARCHAR(20)
)
DUPLICATE KEY(t_time_sk)
DISTRIBUTED BY HASH(t_time_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE reason (
    r_reason_sk    INT NOT NULL,
    r_reason_id    VARCHAR(16) NOT NULL,
    r_reason_desc  VARCHAR(100)
)
DUPLICATE KEY(r_reason_sk)
DISTRIBUTED BY HASH(r_reason_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE income_band (
    ib_income_band_sk  INT NOT NULL,
    ib_lower_bound     INT,
    ib_upper_bound     INT
)
DUPLICATE KEY(ib_income_band_sk)
DISTRIBUTED BY HASH(ib_income_band_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE item (
    i_item_sk         INT NOT NULL,
    i_item_id         VARCHAR(16) NOT NULL,
    i_rec_start_date  DATE,
    i_rec_end_date    DATE,
    i_item_desc       VARCHAR(200),
    i_current_price   DECIMAL(7,2),
    i_wholesale_cost  DECIMAL(7,2),
    i_brand_id        INT,
    i_brand           VARCHAR(50),
    i_class_id        INT,
    i_class           VARCHAR(50),
    i_category_id     INT,
    i_category        VARCHAR(50),
    i_manufact_id     INT,
    i_manufact        VARCHAR(50),
    i_size            VARCHAR(20),
    i_formulation     VARCHAR(20),
    i_color           VARCHAR(20),
    i_units           VARCHAR(10),
    i_container       VARCHAR(10),
    i_manager_id      INT,
    i_product_name    VARCHAR(50)
)
DUPLICATE KEY(i_item_sk)
DISTRIBUTED BY HASH(i_item_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE store (
    s_store_sk          INT NOT NULL,
    s_store_id          VARCHAR(16) NOT NULL,
    s_rec_start_date    DATE,
    s_rec_end_date      DATE,
    s_closed_date_sk    INT,
    s_store_name        VARCHAR(50),
    s_number_employees  INT,
    s_floor_space       INT,
    s_hours             VARCHAR(20),
    s_manager           VARCHAR(40),
    s_market_id         INT,
    s_geography_class   VARCHAR(100),
    s_market_desc       VARCHAR(100),
    s_market_manager    VARCHAR(40),
    s_division_id       INT,
    s_division_name     VARCHAR(50),
    s_company_id        INT,
    s_company_name      VARCHAR(50),
    s_street_number     VARCHAR(10),
    s_street_name       VARCHAR(60),
    s_street_type       VARCHAR(15),
    s_suite_number      VARCHAR(10),
    s_city              VARCHAR(60),
    s_county            VARCHAR(30),
    s_state             VARCHAR(2),
    s_zip               VARCHAR(10),
    s_country           VARCHAR(20),
    s_gmt_offset        DECIMAL(5,2),
    s_tax_precentage    DECIMAL(5,2)
)
DUPLICATE KEY(s_store_sk)
DISTRIBUTED BY HASH(s_store_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE call_center (
    cc_call_center_sk  INT NOT NULL,
    cc_call_center_id  VARCHAR(16) NOT NULL,
    cc_rec_start_date  DATE,
    cc_rec_end_date    DATE,
    cc_closed_date_sk  INT,
    cc_open_date_sk    INT,
    cc_name            VARCHAR(50),
    cc_class           VARCHAR(50),
    cc_employees       INT,
    cc_sq_ft           INT,
    cc_hours           VARCHAR(20),
    cc_manager         VARCHAR(40),
    cc_mkt_id          INT,
    cc_mkt_class       VARCHAR(50),
    cc_mkt_desc        VARCHAR(100),
    cc_market_manager  VARCHAR(40),
    cc_division        INT,
    cc_division_name   VARCHAR(50),
    cc_company         INT,
    cc_company_name    VARCHAR(50),
    cc_street_number   VARCHAR(10),
    cc_street_name     VARCHAR(60),
    cc_street_type     VARCHAR(15),
    cc_suite_number    VARCHAR(10),
    cc_city            VARCHAR(60),
    cc_county          VARCHAR(30),
    cc_state           VARCHAR(2),
    cc_zip             VARCHAR(10),
    cc_country         VARCHAR(20),
    cc_gmt_offset      DECIMAL(5,2),
    cc_tax_percentage  DECIMAL(5,2)
)
DUPLICATE KEY(cc_call_center_sk)
DISTRIBUTED BY HASH(cc_call_center_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE customer (
    c_customer_sk           INT NOT NULL,
    c_customer_id           VARCHAR(16) NOT NULL,
    c_current_cdemo_sk      INT,
    c_current_hdemo_sk      INT,
    c_current_addr_sk       INT,
    c_first_shipto_date_sk  INT,
    c_first_sales_date_sk   INT,
    c_salutation            VARCHAR(10),
    c_first_name            VARCHAR(20),
    c_last_name             VARCHAR(30),
    c_preferred_cust_flag   VARCHAR(1),
    c_birth_day             INT,
    c_birth_month           INT,
    c_birth_year            INT,
    c_birth_country         VARCHAR(20),
    c_login                 VARCHAR(13),
    c_email_address         VARCHAR(50),
    c_last_review_date      VARCHAR(10)
)
DUPLICATE KEY(c_customer_sk)
DISTRIBUTED BY HASH(c_customer_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE web_site (
    web_site_sk         INT NOT NULL,
    web_site_id         VARCHAR(16) NOT NULL,
    web_rec_start_date  DATE,
    web_rec_end_date    DATE,
    web_name            VARCHAR(50),
    web_open_date_sk    INT,
    web_close_date_sk   INT,
    web_class           VARCHAR(50),
    web_manager         VARCHAR(40),
    web_mkt_id          INT,
    web_mkt_class       VARCHAR(50),
    web_mkt_desc        VARCHAR(100),
    web_market_manager  VARCHAR(40),
    web_company_id      INT,
    web_company_name    VARCHAR(50),
    web_street_number   VARCHAR(10),
    web_street_name     VARCHAR(60),
    web_street_type     VARCHAR(15),
    web_suite_number    VARCHAR(10),
    web_city            VARCHAR(60),
    web_county          VARCHAR(30),
    web_state           VARCHAR(2),
    web_zip             VARCHAR(10),
    web_country         VARCHAR(20),
    web_gmt_offset      DECIMAL(5,2),
    web_tax_percentage  DECIMAL(5,2)
)
DUPLICATE KEY(web_site_sk)
DISTRIBUTED BY HASH(web_site_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE store_returns (
    sr_returned_date_sk    INT,
    sr_return_time_sk      INT,
    sr_item_sk             INT NOT NULL,
    sr_customer_sk         INT,
    sr_cdemo_sk            INT,
    sr_hdemo_sk            INT,
    sr_addr_sk             INT,
    sr_store_sk            INT,
    sr_reason_sk           INT,
    sr_ticket_number       INT NOT NULL,
    sr_return_quantity     INT,
    sr_return_amt          DECIMAL(7,2),
    sr_return_tax          DECIMAL(7,2),
    sr_return_amt_inc_tax  DECIMAL(7,2),
    sr_fee                 DECIMAL(7,2),
    sr_return_ship_cost    DECIMAL(7,2),
    sr_refunded_cash       DECIMAL(7,2),
    sr_reversed_charge     DECIMAL(7,2),
    sr_store_credit        DECIMAL(7,2),
    sr_net_loss            DECIMAL(7,2)
)
DUPLICATE KEY(sr_returned_date_sk)
DISTRIBUTED BY HASH(sr_item_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate});

CREATE TABLE household_demographics (
    hd_demo_sk         INT NOT NULL,
    hd_income_band_sk  INT,
    hd_buy_potential   VARCHAR(15),
    hd_dep_count       INT,
    hd_vehicle_count   INT
)
DUPLICATE KEY(hd_demo_sk)
DISTRIBUTED BY HASH(hd_demo_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE web_page (
    wp_web_page_sk       INT NOT NULL,
    wp_web_page_id       VARCHAR(16) NOT NULL,
    wp_rec_start_date    DATE,
    wp_rec_end_date      DATE,
    wp_creation_date_sk  INT,
    wp_access_date_sk    INT,
    wp_autogen_flag      VARCHAR(1),
    wp_customer_sk       INT,
    wp_url               VARCHAR(100),
    wp_type              VARCHAR(50),
    wp_char_count        INT,
    wp_link_count        INT,
    wp_image_count       INT,
    wp_max_ad_count      INT
)
DUPLICATE KEY(wp_web_page_sk)
DISTRIBUTED BY HASH(wp_web_page_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE promotion (
    p_promo_sk         INT NOT NULL,
    p_promo_id         VARCHAR(16) NOT NULL,
    p_start_date_sk    INT,
    p_end_date_sk      INT,
    p_item_sk          INT,
    p_cost             DECIMAL(15,2),
    p_response_target  INT,
    p_promo_name       VARCHAR(50),
    p_channel_dmail    VARCHAR(1),
    p_channel_email    VARCHAR(1),
    p_channel_catalog  VARCHAR(1),
    p_channel_tv       VARCHAR(1),
    p_channel_radio    VARCHAR(1),
    p_channel_press    VARCHAR(1),
    p_channel_event    VARCHAR(1),
    p_channel_demo     VARCHAR(1),
    p_channel_details  VARCHAR(100),
    p_purpose          VARCHAR(15),
    p_discount_active  VARCHAR(1)
)
DUPLICATE KEY(p_promo_sk)
DISTRIBUTED BY HASH(p_promo_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE catalog_page (
    cp_catalog_page_sk      INT NOT NULL,
    cp_catalog_page_id      VARCHAR(16) NOT NULL,
    cp_start_date_sk        INT,
    cp_end_date_sk          INT,
    cp_department           VARCHAR(50),
    cp_catalog_number       INT,
    cp_catalog_page_number  INT,
    cp_description          VARCHAR(100),
    cp_type                 VARCHAR(100)
)
DUPLICATE KEY(cp_catalog_page_sk)
DISTRIBUTED BY HASH(cp_catalog_page_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE inventory (
    inv_date_sk           INT NOT NULL,
    inv_item_sk           INT NOT NULL,
    inv_warehouse_sk      INT NOT NULL,
    inv_quantity_on_hand  INT
)
DUPLICATE KEY(inv_date_sk, inv_item_sk, inv_warehouse_sk)
DISTRIBUTED BY HASH(inv_date_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num});

CREATE TABLE catalog_returns (
    cr_returned_date_sk       INT,
    cr_returned_time_sk       INT,
    cr_item_sk                INT NOT NULL,
    cr_refunded_customer_sk   INT,
    cr_refunded_cdemo_sk      INT,
    cr_refunded_hdemo_sk      INT,
    cr_refunded_addr_sk       INT,
    cr_returning_customer_sk  INT,
    cr_returning_cdemo_sk     INT,
    cr_returning_hdemo_sk     INT,
    cr_returning_addr_sk      INT,
    cr_call_center_sk         INT,
    cr_catalog_page_sk        INT,
    cr_ship_mode_sk           INT,
    cr_warehouse_sk           INT,
    cr_reason_sk              INT,
    cr_order_number           INT NOT NULL,
    cr_return_quantity        INT,
    cr_return_amount          DECIMAL(7,2),
    cr_return_tax             DECIMAL(7,2),
    cr_return_amt_inc_tax     DECIMAL(7,2),
    cr_fee                    DECIMAL(7,2),
    cr_return_ship_cost       DECIMAL(7,2),
    cr_refunded_cash          DECIMAL(7,2),
    cr_reversed_charge        DECIMAL(7,2),
    cr_store_credit           DECIMAL(7,2),
    cr_net_loss               DECIMAL(7,2)
)
DUPLICATE KEY(cr_returned_date_sk)
DISTRIBUTED BY HASH(cr_item_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate});

CREATE TABLE web_returns (
    wr_returned_date_sk       INT,
    wr_returned_time_sk       INT,
    wr_item_sk                INT NOT NULL,
    wr_refunded_customer_sk   INT,
    wr_refunded_cdemo_sk      INT,
    wr_refunded_hdemo_sk      INT,
    wr_refunded_addr_sk       INT,
    wr_returning_customer_sk  INT,
    wr_returning_cdemo_sk     INT,
    wr_returning_hdemo_sk     INT,
    wr_returning_addr_sk      INT,
    wr_web_page_sk            INT,
    wr_reason_sk              INT,
    wr_order_number           INT NOT NULL,
    wr_return_quantity        INT,
    wr_return_amt             DECIMAL(7,2),
    wr_return_tax             DECIMAL(7,2),
    wr_return_amt_inc_tax     DECIMAL(7,2),
    wr_fee                    DECIMAL(7,2),
    wr_return_ship_cost       DECIMAL(7,2),
    wr_refunded_cash          DECIMAL(7,2),
    wr_reversed_charge        DECIMAL(7,2),
    wr_account_credit         DECIMAL(7,2),
    wr_net_loss               DECIMAL(7,2)
)
DUPLICATE KEY(wr_returned_date_sk)
DISTRIBUTED BY HASH(wr_item_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate});

CREATE TABLE web_sales (
    ws_sold_date_sk           INT,
    ws_sold_time_sk           INT,
    ws_ship_date_sk           INT,
    ws_item_sk                INT NOT NULL,
    ws_bill_customer_sk       INT,
    ws_bill_cdemo_sk          INT,
    ws_bill_hdemo_sk          INT,
    ws_bill_addr_sk           INT,
    ws_ship_customer_sk       INT,
    ws_ship_cdemo_sk          INT,
    ws_ship_hdemo_sk          INT,
    ws_ship_addr_sk           INT,
    ws_web_page_sk            INT,
    ws_web_site_sk            INT,
    ws_ship_mode_sk           INT,
    ws_warehouse_sk           INT,
    ws_promo_sk               INT,
    ws_order_number           INT NOT NULL,
    ws_quantity               INT,
    ws_wholesale_cost         DECIMAL(7,2),
    ws_list_price             DECIMAL(7,2),
    ws_sales_price            DECIMAL(7,2),
    ws_ext_discount_amt       DECIMAL(7,2),
    ws_ext_sales_price        DECIMAL(7,2),
    ws_ext_wholesale_cost     DECIMAL(7,2),
    ws_ext_list_price         DECIMAL(7,2),
    ws_ext_tax                DECIMAL(7,2),
    ws_coupon_amt             DECIMAL(7,2),
    ws_ext_ship_cost          DECIMAL(7,2),
    ws_net_paid               DECIMAL(7,2),
    ws_net_paid_inc_tax       DECIMAL(7,2),
    ws_net_paid_inc_ship      DECIMAL(7,2),
    ws_net_paid_inc_ship_tax  DECIMAL(7,2),
    ws_net_profit             DECIMAL(7,2)
)
DUPLICATE KEY(ws_sold_date_sk)
DISTRIBUTED BY HASH(ws_item_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate});

CREATE TABLE catalog_sales (
    cs_sold_date_sk           INT,
    cs_sold_time_sk           INT,
    cs_ship_date_sk           INT,
    cs_bill_customer_sk       INT,
    cs_bill_cdemo_sk          INT,
    cs_bill_hdemo_sk          INT,
    cs_bill_addr_sk           INT,
    cs_ship_customer_sk       INT,
    cs_ship_cdemo_sk          INT,
    cs_ship_hdemo_sk          INT,
    cs_ship_addr_sk           INT,
    cs_call_center_sk         INT,
    cs_catalog_page_sk        INT,
    cs_ship_mode_sk           INT,
    cs_warehouse_sk           INT,
    cs_item_sk                INT NOT NULL,
    cs_promo_sk               INT,
    cs_order_number           INT NOT NULL,
    cs_quantity               INT,
    cs_wholesale_cost         DECIMAL(7,2),
    cs_list_price             DECIMAL(7,2),
    cs_sales_price            DECIMAL(7,2),
    cs_ext_discount_amt       DECIMAL(7,2),
    cs_ext_sales_price        DECIMAL(7,2),
    cs_ext_wholesale_cost     DECIMAL(7,2),
    cs_ext_list_price         DECIMAL(7,2),
    cs_ext_tax                DECIMAL(7,2),
    cs_coupon_amt             DECIMAL(7,2),
    cs_ext_ship_cost          DECIMAL(7,2),
    cs_net_paid               DECIMAL(7,2),
    cs_net_paid_inc_tax       DECIMAL(7,2),
    cs_net_paid_inc_ship      DECIMAL(7,2),
    cs_net_paid_inc_ship_tax  DECIMAL(7,2),
    cs_net_profit             DECIMAL(7,2)
)
DUPLICATE KEY(cs_sold_date_sk)
DISTRIBUTED BY HASH(cs_item_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate});

CREATE TABLE store_sales (
    ss_sold_date_sk        INT,
    ss_sold_time_sk        INT,
    ss_item_sk             INT NOT NULL,
    ss_customer_sk         INT,
    ss_cdemo_sk            INT,
    ss_hdemo_sk            INT,
    ss_addr_sk             INT,
    ss_store_sk            INT,
    ss_promo_sk            INT,
    ss_ticket_number       INT NOT NULL,
    ss_quantity            INT,
    ss_wholesale_cost      DECIMAL(7,2),
    ss_list_price          DECIMAL(7,2),
    ss_sales_price         DECIMAL(7,2),
    ss_ext_discount_amt    DECIMAL(7,2),
    ss_ext_sales_price     DECIMAL(7,2),
    ss_ext_wholesale_cost  DECIMAL(7,2),
    ss_ext_list_price      DECIMAL(7,2),
    ss_ext_tax             DECIMAL(7,2),
    ss_coupon_amt          DECIMAL(7,2),
    ss_net_paid            DECIMAL(7,2),
    ss_net_paid_inc_tax    DECIMAL(7,2),
    ss_net_profit          DECIMAL(7,2)
)
DUPLICATE KEY(ss_sold_date_sk)
DISTRIBUTED BY HASH(ss_item_sk){buckets}
PROPERTIES ("compression" = "{compression}"{replication_num}{colocate});
