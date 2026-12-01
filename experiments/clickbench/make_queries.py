"""
Generate the ClickBench query files of this folder (queries-clickbench.config and
queries-clickbench-empty.config) from the 43 queries below.

The queries and their dialect variants are taken from upstream ClickBench,
https://github.com/ClickHouse/ClickBench, commit UPSTREAM_COMMIT (files
<system>/queries.sql). Upstream numbers the queries Q0 to Q42; here they are
Q1 to Q43 (DBMSBenchmarker counts from 1), the title names both.

Upstream ClickBench is licensed under CC BY-NC-SA 4.0, see README.md of this folder.

usage (from the repository root): python experiments/clickbench/make_queries.py [output folder]

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))

#: Upstream commit the queries are taken from (2026-11-30).
UPSTREAM_COMMIT = '44da44eb6d8b19a369ef9cf16ef2c12fadd9ca43'

#: Runs per query, as upstream: run 1, then two runs for the hot run.
NUM_RUNS = 3

#: Upstream postgresql/queries.sql; clickhouse, monetdb and pg_duckdb use the same text.
QUERIES = [
    "SELECT COUNT(*) FROM hits;",
    "SELECT COUNT(*) FROM hits WHERE AdvEngineID <> 0;",
    "SELECT SUM(AdvEngineID), COUNT(*), AVG(ResolutionWidth) FROM hits;",
    "SELECT AVG(UserID) FROM hits;",
    "SELECT COUNT(DISTINCT UserID) FROM hits;",
    "SELECT COUNT(DISTINCT SearchPhrase) FROM hits;",
    "SELECT MIN(EventDate), MAX(EventDate) FROM hits;",
    "SELECT AdvEngineID, COUNT(*) FROM hits WHERE AdvEngineID <> 0 GROUP BY AdvEngineID ORDER BY COUNT(*) DESC;",
    "SELECT RegionID, COUNT(DISTINCT UserID) AS u FROM hits GROUP BY RegionID ORDER BY u DESC LIMIT 10;",
    "SELECT RegionID, SUM(AdvEngineID), COUNT(*) AS c, AVG(ResolutionWidth), COUNT(DISTINCT UserID) FROM hits GROUP BY RegionID ORDER BY c DESC LIMIT 10;",
    "SELECT MobilePhoneModel, COUNT(DISTINCT UserID) AS u FROM hits WHERE MobilePhoneModel <> '' GROUP BY MobilePhoneModel ORDER BY u DESC LIMIT 10;",
    "SELECT MobilePhone, MobilePhoneModel, COUNT(DISTINCT UserID) AS u FROM hits WHERE MobilePhoneModel <> '' GROUP BY MobilePhone, MobilePhoneModel ORDER BY u DESC LIMIT 10;",
    "SELECT SearchPhrase, COUNT(*) AS c FROM hits WHERE SearchPhrase <> '' GROUP BY SearchPhrase ORDER BY c DESC LIMIT 10;",
    "SELECT SearchPhrase, COUNT(DISTINCT UserID) AS u FROM hits WHERE SearchPhrase <> '' GROUP BY SearchPhrase ORDER BY u DESC LIMIT 10;",
    "SELECT SearchEngineID, SearchPhrase, COUNT(*) AS c FROM hits WHERE SearchPhrase <> '' GROUP BY SearchEngineID, SearchPhrase ORDER BY c DESC LIMIT 10;",
    "SELECT UserID, COUNT(*) FROM hits GROUP BY UserID ORDER BY COUNT(*) DESC LIMIT 10;",
    "SELECT UserID, SearchPhrase, COUNT(*) FROM hits GROUP BY UserID, SearchPhrase ORDER BY COUNT(*) DESC LIMIT 10;",
    "SELECT UserID, SearchPhrase, COUNT(*) FROM hits GROUP BY UserID, SearchPhrase LIMIT 10;",
    "SELECT UserID, extract(minute FROM EventTime) AS m, SearchPhrase, COUNT(*) FROM hits GROUP BY UserID, m, SearchPhrase ORDER BY COUNT(*) DESC LIMIT 10;",
    "SELECT UserID FROM hits WHERE UserID = 435090932899640449;",
    "SELECT COUNT(*) FROM hits WHERE URL LIKE '%google%';",
    "SELECT SearchPhrase, MIN(URL), COUNT(*) AS c FROM hits WHERE URL LIKE '%google%' AND SearchPhrase <> '' GROUP BY SearchPhrase ORDER BY c DESC LIMIT 10;",
    "SELECT SearchPhrase, MIN(URL), MIN(Title), COUNT(*) AS c, COUNT(DISTINCT UserID) FROM hits WHERE Title LIKE '%Google%' AND URL NOT LIKE '%.google.%' AND SearchPhrase <> '' GROUP BY SearchPhrase ORDER BY c DESC LIMIT 10;",
    "SELECT * FROM hits WHERE URL LIKE '%google%' ORDER BY EventTime LIMIT 10;",
    "SELECT SearchPhrase FROM hits WHERE SearchPhrase <> '' ORDER BY EventTime LIMIT 10;",
    "SELECT SearchPhrase FROM hits WHERE SearchPhrase <> '' ORDER BY SearchPhrase LIMIT 10;",
    "SELECT SearchPhrase FROM hits WHERE SearchPhrase <> '' ORDER BY EventTime, SearchPhrase LIMIT 10;",
    "SELECT CounterID, AVG(length(URL)) AS l, COUNT(*) AS c FROM hits WHERE URL <> '' GROUP BY CounterID HAVING COUNT(*) > 100000 ORDER BY l DESC LIMIT 25;",
    "SELECT REGEXP_REPLACE(Referer, '^https?://(?:www\\.)?([^/]+)/.*$', '\\1') AS k, AVG(length(Referer)) AS l, COUNT(*) AS c, MIN(Referer) FROM hits WHERE Referer <> '' GROUP BY k HAVING COUNT(*) > 100000 ORDER BY l DESC LIMIT 25;",
    "SELECT " + ", ".join(["SUM(ResolutionWidth)"] + [f"SUM(ResolutionWidth + {i})" for i in range(1, 90)]) + " FROM hits;",
    "SELECT SearchEngineID, ClientIP, COUNT(*) AS c, SUM(IsRefresh), AVG(ResolutionWidth) FROM hits WHERE SearchPhrase <> '' GROUP BY SearchEngineID, ClientIP ORDER BY c DESC LIMIT 10;",
    "SELECT WatchID, ClientIP, COUNT(*) AS c, SUM(IsRefresh), AVG(ResolutionWidth) FROM hits WHERE SearchPhrase <> '' GROUP BY WatchID, ClientIP ORDER BY c DESC LIMIT 10;",
    "SELECT WatchID, ClientIP, COUNT(*) AS c, SUM(IsRefresh), AVG(ResolutionWidth) FROM hits GROUP BY WatchID, ClientIP ORDER BY c DESC LIMIT 10;",
    "SELECT URL, COUNT(*) AS c FROM hits GROUP BY URL ORDER BY c DESC LIMIT 10;",
    "SELECT 1, URL, COUNT(*) AS c FROM hits GROUP BY 1, URL ORDER BY c DESC LIMIT 10;",
    "SELECT ClientIP, ClientIP - 1, ClientIP - 2, ClientIP - 3, COUNT(*) AS c FROM hits GROUP BY ClientIP, ClientIP - 1, ClientIP - 2, ClientIP - 3 ORDER BY c DESC LIMIT 10;",
    "SELECT URL, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-01' AND EventDate <= '2013-07-31' AND DontCountHits = 0 AND IsRefresh = 0 AND URL <> '' GROUP BY URL ORDER BY PageViews DESC LIMIT 10;",
    "SELECT Title, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-01' AND EventDate <= '2013-07-31' AND DontCountHits = 0 AND IsRefresh = 0 AND Title <> '' GROUP BY Title ORDER BY PageViews DESC LIMIT 10;",
    "SELECT URL, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-01' AND EventDate <= '2013-07-31' AND IsRefresh = 0 AND IsLink <> 0 AND IsDownload = 0 GROUP BY URL ORDER BY PageViews DESC LIMIT 10 OFFSET 1000;",
    "SELECT TraficSourceID, SearchEngineID, AdvEngineID, CASE WHEN (SearchEngineID = 0 AND AdvEngineID = 0) THEN Referer ELSE '' END AS Src, URL AS Dst, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-01' AND EventDate <= '2013-07-31' AND IsRefresh = 0 GROUP BY TraficSourceID, SearchEngineID, AdvEngineID, Src, Dst ORDER BY PageViews DESC LIMIT 10 OFFSET 1000;",
    "SELECT URLHash, EventDate, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-01' AND EventDate <= '2013-07-31' AND IsRefresh = 0 AND TraficSourceID IN (-1, 6) AND RefererHash = 3594120000172545465 GROUP BY URLHash, EventDate ORDER BY PageViews DESC LIMIT 10 OFFSET 100;",
    "SELECT WindowClientWidth, WindowClientHeight, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-01' AND EventDate <= '2013-07-31' AND IsRefresh = 0 AND DontCountHits = 0 AND URLHash = 2868770270353813622 GROUP BY WindowClientWidth, WindowClientHeight ORDER BY PageViews DESC LIMIT 10 OFFSET 10000;",
    "SELECT DATE_TRUNC('minute', EventTime) AS M, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-14' AND EventDate <= '2013-07-15' AND IsRefresh = 0 AND DontCountHits = 0 GROUP BY DATE_TRUNC('minute', EventTime) ORDER BY DATE_TRUNC('minute', EventTime) LIMIT 10 OFFSET 1000;",
]

#: Dialect variants (key = ``dialect`` of the DBMS in cluster.config), by 1-based query number:
#: upstream mariadb-columnstore/queries.sql (MySQL) and cedardb/queries.sql (CedarDB).
VARIANTS = {
    29: {
        'MySQL': "SELECT SUBSTRING_INDEX(SUBSTRING_INDEX(REPLACE(Referer, '://www.', '://'), '://', -1), '/', 1) AS k, AVG(length(Referer)) AS l, COUNT(*) AS c, MIN(Referer) FROM hits WHERE Referer <> '' GROUP BY k HAVING COUNT(*) > 100000 ORDER BY l DESC LIMIT 25;",
        'CedarDB': "SELECT REGEXP_REPLACE(Referer, '^https?://(?:www\\.)?([^/]+)/.*$', '\\1') AS k, AVG(octet_length(Referer)) AS l, COUNT(*) AS c, MIN(Referer) FROM hits WHERE Referer <> '' GROUP BY k HAVING COUNT(*) > 100000 ORDER BY l DESC LIMIT 25;",
    },
    28: {
        'CedarDB': "SELECT CounterID, AVG(octet_length(URL)) AS l, COUNT(*) AS c FROM hits WHERE URL <> '' GROUP BY CounterID HAVING COUNT(*) > 100000 ORDER BY l DESC LIMIT 25;",
    },
    30: {
        'CedarDB': "SELECT " + ", ".join(["SUM(ResolutionWidth::bigint)"] + [f"SUM(ResolutionWidth::bigint + {i})" for i in range(1, 90)]) + " FROM hits;",
    },
    43: {
        'MySQL': "SELECT DATE_FORMAT(EventTime, '%Y-%m-%d %H:00:00') AS M, COUNT(*) AS PageViews FROM hits WHERE CounterID = 62 AND EventDate >= '2013-07-14' AND EventDate <= '2013-07-15' AND IsRefresh = 0 AND DontCountHits = 0 GROUP BY DATE_FORMAT(EventTime, '%Y-%m-%d %H:00:00') ORDER BY DATE_FORMAT(EventTime, '%Y-%m-%d %H:00:00') LIMIT 10 OFFSET 1000;",
    },
}

#: Queries whose result is not determined by the query (LIMIT without a total order), so
#: results of different DBMS are not compared.
UNORDERED = {18}

HEADER = """{{
	'name': {name!r},
	'intro': {intro!r},
	'factor': 'mean',
	'connectionmanagement': {{
		'timeout': 1800,
		'numProcesses': 1,
		'runsPerConnection': 0,
		'singleConnection': True
	}},
	'queries':
	[
"""


def strip(query: str) -> str:
    """Query without the trailing semicolon (JDBC)."""
    return query.strip().rstrip(';')


def entry(title: str, query: str, variants: dict, num_run: int, compare: bool) -> str:
    """One query of the config file, as Python literal."""
    s = "\t\t{\n"
    s += f"\t\t\t'title': {title!r},\n"
    s += f"\t\t\t'query': {query!r},\n"
    if variants:
        s += "\t\t\t'DBMS': {\n"
        for key, text in variants.items():
            s += f"\t\t\t\t{key!r}: {text!r},\n"
        s += "\t\t\t},\n"
    s += "\t\t\t'active': True,\n"
    s += "\t\t\t'numWarmup': 0,\n"
    s += "\t\t\t'numCooldown': 0,\n"
    s += f"\t\t\t'numRun': {num_run},\n"
    s += "\t\t\t'timer':\n\t\t\t{\n"
    s += "\t\t\t\t'datatransfer':\n\t\t\t\t{\n"
    s += "\t\t\t\t\t'active': True,\n"
    s += "\t\t\t\t\t'sorted': True,\n"
    s += f"\t\t\t\t\t'compare': {'result' if compare else False!r},\n"
    s += "\t\t\t\t\t'store': [],\n"
    s += "\t\t\t\t\t'precision': 0,\n"
    s += "\t\t\t\t},\n"
    s += "\t\t\t\t'connection':\n\t\t\t\t{\n\t\t\t\t\t'active': True,\n\t\t\t\t}\n"
    s += "\t\t\t}\n"
    s += "\t\t},\n"
    return s


def render_fixed() -> str:
    """queries-clickbench.config"""
    s = "# Generated by experiments/clickbench/make_queries.py - do not edit.\n"
    s += f"# Queries of upstream ClickBench (https://github.com/ClickHouse/ClickBench, commit {UPSTREAM_COMMIT}), CC BY-NC-SA 4.0.\n"
    s += HEADER.format(
        name='The ClickBench Queries',
        intro=('This includes the 43 queries of ClickBench (https://github.com/ClickHouse/ClickBench) '
               'on the table hits, with the constants of upstream ClickBench. Each query runs three times: '
               'run 1, and the hot run = the smaller of runs 2 and 3.'))
    for number, query in enumerate(QUERIES, start=1):
        variants = {key: strip(text) for key, text in VARIANTS.get(number, {}).items()}
        s += entry(f"Q{number} (ClickBench Q{number - 1})", strip(query), variants, NUM_RUNS,
                   compare=number not in UNORDERED)
    s += "\t]\n}\n"
    return s


def render_empty() -> str:
    """queries-clickbench-empty.config"""
    s = "# Generated by experiments/clickbench/make_queries.py - do not edit.\n"
    s += HEADER.format(name='The ClickBench Dummy Queries', intro='This only includes a dummy query.')
    s += entry('Select constant 1 (Q1)', 'select 1', {}, 1, compare=True)
    s += "\t]\n}\n"
    return s


#: File name -> content.
FILES = {
    'queries-clickbench.config': render_fixed,
    'queries-clickbench-empty.config': render_empty,
}

if __name__ == '__main__':
    assert len(QUERIES) == 43
    for filename, render in FILES.items():
        with open(os.path.join(OUT, filename), 'w', encoding='utf-8', newline='\n') as f:
            f.write(render())
