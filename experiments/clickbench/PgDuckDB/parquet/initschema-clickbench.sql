-- Benchmark-Experiment-Host-Manager | experiments/clickbench/PgDuckDB/parquet
-- Source: ClickBench pg_duckdb-parquet/create.sql (https://github.com/ClickHouse/ClickBench, commit
--         44da44eb6d8b19a369ef9cf16ef2c12fadd9ca43), by the ClickHouse team and the contributors
--         of ClickBench. Changes: header comments, statements before the view, file of the view.
-- SPDX-FileCopyrightText: ClickHouse team and ClickBench contributors (view definition)
-- SPDX-FileCopyrightText: 2026 Patrick K. Erdelt (adaptation)
-- SPDX-License-Identifier: CC-BY-NC-SA-4.0
-- Unlike the rest of Bexhoma (AGPL-3.0-or-later), this file is licensed under CC BY-NC-SA 4.0,
-- as upstream ClickBench. See LICENSES/CC-BY-NC-SA-4.0.txt for details.
-- Purpose: View hits on the Parquet file, read by DuckDB. The file is in the bucket of the SUT
--          (-xsrc parquet-s3; BEXHOMA_S3_* are set in the pod) or on its volume (-xsrc parquet;
--          CLICKBENCH_ROWS is set in the pod). The file is still missing here: it is loaded after
--          this script.

\set ON_ERROR_STOP on
-- a variable that is not set in the pod keeps its default
\set bucket ''
\set endpoint ''
\set region us-east-1
\set prefix ''
\set path_style true
\set tls_verify true
\set rows ''
\getenv bucket BEXHOMA_S3_BUCKET
\getenv rows CLICKBENCH_ROWS
SELECT :'bucket' <> '' AS from_s3, :'bucket' = '' AND :'rows' = '' AS no_source
\gset
\if :no_source
    DO $$ BEGIN RAISE EXCEPTION 'this SUT has no data source (neither BEXHOMA_S3_BUCKET nor CLICKBENCH_ROWS is set)'; END $$;
\endif

\if :from_s3

\getenv endpoint BEXHOMA_S3_ENDPOINT
\getenv region BEXHOMA_S3_REGION
\getenv prefix BEXHOMA_S3_PREFIX
\getenv path_style BEXHOMA_S3_PATH_STYLE
\getenv tls_verify BEXHOMA_S3_TLS_VERIFY

-- DuckDB always checks the certificate of an https endpoint, with the CAs of the image, and has no
-- server-wide setting to change that. Stop here instead of failing later with a less clear message.
\set ca_secret `test -f /etc/bexhoma-s3-ca/ca.crt && echo true || echo false`
SELECT :'endpoint' LIKE 'https://%' AND (:'tls_verify' = 'false' OR :'ca_secret' = 'true') AS refused
\gset
\if :refused
    DO $$ BEGIN RAISE EXCEPTION 'DuckDB cannot read this object store: its settings tls_verify=False and ca_secret are not supported'; END $$;
\endif

SELECT rtrim(regexp_replace(:'endpoint', '^https?://', ''), '/') AS host,
       (:'endpoint' LIKE 'https://%')::text AS use_ssl,
       CASE WHEN :'path_style' = 'false' THEN 'vhost' ELSE 'path' END AS url_style,
       's3://' || :'bucket' || '/' || CASE WHEN :'prefix' = '' THEN '' ELSE rtrim(:'prefix', '/') || '/' END
           || 'hits.parquet' AS url
\gset

-- DuckDB's extensions for S3, downloaded here (needs internet access) and kept on the volume
SELECT duckdb.install_extension('httpfs');
SELECT duckdb.install_extension('aws');

-- access without keys in the catalog: DuckDB takes them from the environment of the server
CREATE SERVER bexhoma_s3 TYPE 's3' FOREIGN DATA WRAPPER duckdb OPTIONS (
    PROVIDER 'credential_chain', CHAIN 'env',
    REGION :'region', ENDPOINT :'host', URL_STYLE :'url_style', USE_SSL :'use_ssl');

\else

-- copied by initdata-clickbench.sh; outside of PGDATA
\set url /var/lib/postgresql/data/clickbench/hits.parquet

\endif

SELECT :'url' AS file;

CREATE VIEW hits AS
select
    r['WatchID'] AS WatchID,
    r['JavaEnable'] AS JavaEnable,
    r['Title']::text AS Title,
    r['GoodEvent'] AS GoodEvent,
    ('epoch'::timestamp + (r['EventTime'] * interval '1 second'))::timestamp AS EventTime,
    (DATE '1970-01-01' + (r['EventDate'] * interval '1 day'))::date AS EventDate,
    r['CounterID'] AS CounterID,
    r['ClientIP'] AS ClientIP,
    r['RegionID'] AS RegionID,
    r['UserID'] AS UserID,
    r['CounterClass'] AS CounterClass,
    r['OS'] AS OS,
    r['UserAgent'] AS UserAgent,
    r['URL']::text AS URL,
    r['Referer']::text AS Referer,
    r['IsRefresh'] AS IsRefresh,
    r['RefererCategoryID'] AS RefererCategoryID,
    r['RefererRegionID'] AS RefererRegionID,
    r['URLCategoryID'] AS URLCategoryID,
    r['URLRegionID'] AS URLRegionID,
    r['ResolutionWidth'] AS ResolutionWidth,
    r['ResolutionHeight'] AS ResolutionHeight,
    r['ResolutionDepth'] AS ResolutionDepth,
    r['FlashMajor'] AS FlashMajor,
    r['FlashMinor'] AS FlashMinor,
    r['FlashMinor2'] AS FlashMinor2,
    r['NetMajor'] AS NetMajor,
    r['NetMinor'] AS NetMinor,
    r['UserAgentMajor'] AS UserAgentMajor,
    r['UserAgentMinor'] AS UserAgentMinor,
    r['CookieEnable'] AS CookieEnable,
    r['JavascriptEnable'] AS JavascriptEnable,
    r['IsMobile'] AS IsMobile,
    r['MobilePhone'] AS MobilePhone,
    r['MobilePhoneModel'] AS MobilePhoneModel,
    r['Params'] AS Params,
    r['IPNetworkID'] AS IPNetworkID,
    r['TraficSourceID'] AS TraficSourceID,
    r['SearchEngineID'] AS SearchEngineID,
    r['SearchPhrase'] AS SearchPhrase,
    r['AdvEngineID'] AS AdvEngineID,
    r['IsArtifical'] AS IsArtifical,
    r['WindowClientWidth'] AS WindowClientWidth,
    r['WindowClientHeight'] AS WindowClientHeight,
    r['ClientTimeZone'] AS ClientTimeZone,
    ('epoch'::timestamp + (r['ClientEventTime'] * interval '1 second'))::timestamp AS ClientEventTime,
    r['SilverlightVersion1'] AS SilverlightVersion1,
    r['SilverlightVersion2'] AS SilverlightVersion2,
    r['SilverlightVersion3'] AS SilverlightVersion3,
    r['SilverlightVersion4'] AS SilverlightVersion4,
    r['PageCharset'] AS PageCharset,
    r['CodeVersion'] AS CodeVersion,
    r['IsLink'] AS IsLink,
    r['IsDownload'] AS IsDownload,
    r['IsNotBounce'] AS IsNotBounce,
    r['FUniqID'] AS FUniqID,
    r['OriginalURL'] AS OriginalURL,
    r['HID'] AS HID,
    r['IsOldCounter'] AS IsOldCounter,
    r['IsEvent'] AS IsEvent,
    r['IsParameter'] AS IsParameter,
    r['DontCountHits'] AS DontCountHits,
    r['WithHash'] AS WithHash,
    r['HitColor'] AS HitColor,
    ('epoch'::timestamp + (r['LocalEventTime'] * interval '1 second'))::timestamp AS LocalEventTime,
    r['Age'] AS Age,
    r['Sex'] AS Sex,
    r['Income'] AS Income,
    r['Interests'] AS Interests,
    r['Robotness'] AS Robotness,
    r['RemoteIP'] AS RemoteIP,
    r['WindowName'] AS WindowName,
    r['OpenerName'] AS OpenerName,
    r['HistoryLength'] AS HistoryLength,
    r['BrowserLanguage'] AS BrowserLanguage,
    r['BrowserCountry'] AS BrowserCountry,
    r['SocialNetwork'] AS SocialNetwork,
    r['SocialAction'] AS SocialAction,
    r['HTTPError'] AS HTTPError,
    r['SendTiming'] AS SendTiming,
    r['DNSTiming'] AS DNSTiming,
    r['ConnectTiming'] AS ConnectTiming,
    r['ResponseStartTiming'] AS ResponseStartTiming,
    r['ResponseEndTiming'] AS ResponseEndTiming,
    r['FetchTiming'] AS FetchTiming,
    r['SocialSourceNetworkID'] AS SocialSourceNetworkID,
    r['SocialSourcePage'] AS SocialSourcePage,
    r['ParamPrice'] AS ParamPrice,
    r['ParamOrderID'] AS ParamOrderID,
    r['ParamCurrency'] AS ParamCurrency,
    r['ParamCurrencyID'] AS ParamCurrencyID,
    r['OpenstatServiceName'] AS OpenstatServiceName,
    r['OpenstatCampaignID'] AS OpenstatCampaignID,
    r['OpenstatAdID'] AS OpenstatAdID,
    r['OpenstatSourceID'] AS OpenstatSourceID,
    r['UTMSource'] AS UTMSource,
    r['UTMMedium'] AS UTMMedium,
    r['UTMCampaign'] AS UTMCampaign,
    r['UTMContent'] AS UTMContent,
    r['UTMTerm'] AS UTMTerm,
    r['FromTag'] AS FromTag,
    r['HasGCLID'] AS HasGCLID,
    r['RefererHash'] AS RefererHash,
    r['URLHash'] AS URLHash,
    r['CLID'] AS CLID
from read_parquet(:'url', binary_as_string => true) r;
