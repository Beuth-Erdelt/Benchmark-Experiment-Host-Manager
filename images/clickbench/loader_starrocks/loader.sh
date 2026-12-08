#!/bin/bash
# Loader of ClickBench into StarRocks: Stream Load (HTTP PUT, curl) of the unpacked hits.tsv,
# as upstream starrocks/load. The rows go from stdin (chunked transfer), one Stream Load per
# batch (-xbatch), each a transaction of its own. A single Stream Load is capped in size
# (streaming_load_max_mb of the BE, 10 GB by default): all rows (about 75 GB) need -xbatch,
# a batch of 10,000,000 rows is about 7.5 GB.
# With several pods, each loads its part of the lines (split -n l/<child>/<pods>).
#
# Authors: Patrick K. Erdelt
# Copyright (C) 2026 Patrick K. Erdelt
# SPDX-License-Identifier: AGPL-3.0-or-later
# See LICENSE for details.

######################## Start timing ########################
DATEANDTIME=$(date '+%d.%m.%Y %H:%M:%S');
echo "NOW: $DATEANDTIME"
SECONDS_START_SCRIPT=$SECONDS

######################## Show general parameters ########################
# BEXHOMA_PORT is the MySQL port of the SUT service (JDBC); Stream Load uses HTTP
echo "STARROCKS_HTTP_PORT:$STARROCKS_HTTP_PORT"
echo "STARROCKS_LOAD_TIMEOUT:$STARROCKS_LOAD_TIMEOUT"
echo "BEXHOMA_CONNECTION:$BEXHOMA_CONNECTION"
echo "BEXHOMA_DATABASE:$BEXHOMA_DATABASE"
echo "BEXHOMA_EXPERIMENT_RUN:$BEXHOMA_EXPERIMENT_RUN"
echo "BEXHOMA_CONFIGURATION:$BEXHOMA_CONFIGURATION"
echo "BEXHOMA_CLIENT:$BEXHOMA_CLIENT"
echo "CLICKBENCH_ROWS:$CLICKBENCH_ROWS"
echo "CLICKBENCH_BATCH:$CLICKBENCH_BATCH"
BEXHOMA_CHILD=$(cat /tmp/clickbench/BEXHOMA_CHILD )
echo "BEXHOMA_CHILD:$BEXHOMA_CHILD"
echo "BEXHOMA_NUM_PODS:$BEXHOMA_NUM_PODS"
BEXHOMA_DATA_JOB="${BEXHOMA_DATA_JOB:-1}"

######################## Source file and this pod's part ########################
. /tmp/loader-common.sh
clickbench_source

######################## Wait until all pods of job and round are ready ########################
clickbench_barriers

######################## Start measurement of time ########################
bexhoma_start_epoch=$(date -u +%s)
SECONDS_START=$SECONDS
echo "Start $SECONDS_START seconds"

######################## Execute loading ###################
# columns of hits.tsv in file order (as upstream starrocks/load): the table has the key columns first
export STARROCKS_COLUMNS="WatchID,JavaEnable,Title,GoodEvent,EventTime,EventDate,CounterID,ClientIP,RegionID,UserID,CounterClass,OS,UserAgent,URL,Referer,IsRefresh,RefererCategoryID,RefererRegionID,URLCategoryID,URLRegionID,ResolutionWidth,ResolutionHeight,ResolutionDepth,FlashMajor,FlashMinor,FlashMinor2,NetMajor,NetMinor,UserAgentMajor,UserAgentMinor,CookieEnable,JavascriptEnable,IsMobile,MobilePhone,MobilePhoneModel,Params,IPNetworkID,TraficSourceID,SearchEngineID,SearchPhrase,AdvEngineID,IsArtifical,WindowClientWidth,WindowClientHeight,ClientTimeZone,ClientEventTime,SilverlightVersion1,SilverlightVersion2,SilverlightVersion3,SilverlightVersion4,PageCharset,CodeVersion,IsLink,IsDownload,IsNotBounce,FUniqID,OriginalURL,HID,IsOldCounter,IsEvent,IsParameter,DontCountHits,WithHash,HitColor,LocalEventTime,Age,Sex,Income,Interests,Robotness,RemoteIP,WindowName,OpenerName,HistoryLength,BrowserLanguage,BrowserCountry,SocialNetwork,SocialAction,HTTPError,SendTiming,DNSTiming,ConnectTiming,ResponseStartTiming,ResponseEndTiming,FetchTiming,SocialSourceNetworkID,SocialSourcePage,ParamPrice,ParamOrderID,ParamCurrency,ParamCurrencyID,OpenstatServiceName,OpenstatCampaignID,OpenstatAdID,OpenstatSourceID,UTMSource,UTMMedium,UTMCampaign,UTMContent,UTMTerm,FromTag,HasGCLID,RefererHash,URLHash,CLID"
export STARROCKS_URL="http://$BEXHOMA_HOST:$STARROCKS_HTTP_PORT/api/$BEXHOMA_DATABASE/hits/_stream_load"
export BEXHOMA_USER BEXHOMA_PASSWORD STARROCKS_LOAD_TIMEOUT
clickbench_load_part() {
    # one Stream Load of the lines of stdin, a single transaction (all rows or none); tab-separated
    # (the default of Stream Load). A frontend answers with a redirect to a backend before the
    # body is sent (Expect: 100-continue), which curl follows with the credentials
    # (--location-trusted); max_filter_ratio 0 (default) fails the load on one bad row.
    # The answer is JSON with Status and NumberLoadedRows; the batch fails unless all of its
    # BATCH_LINES rows are loaded.
    local answer status loaded code
    answer=$(curl --location-trusted -sS -u "$BEXHOMA_USER:$BEXHOMA_PASSWORD" -XPUT \
        -H "Expect:100-continue" -H "timeout:$STARROCKS_LOAD_TIMEOUT" \
        -H "columns: $STARROCKS_COLUMNS" \
        -T - "$STARROCKS_URL" 2>&1)
    code=$?
    echo "$answer"
    status=$(echo "$answer" | jq -r '.Status // empty' 2>/dev/null)
    loaded=$(echo "$answer" | jq -r '.NumberLoadedRows // empty' 2>/dev/null)
    # Publish Timeout: committed, visible a moment later
    if test $code -eq 0 && { [ "$status" = "Success" ] || [ "$status" = "Publish Timeout" ]; } && [ "$loaded" = "$BATCH_LINES" ]
    then
        echo "BATCH_LOADED:$loaded"
        return 0
    fi
    # not counted: a failed Stream Load is rolled back, whatever NumberLoadedRows says
    echo "Stream Load failed (curl exit code $code, status '$status', $loaded of $BATCH_LINES rows, rolled back)"
    return 1
}
echo "============================"
echo "Stream Load into $BEXHOMA_DATABASE.hits ($lines lines of $source_file, part $BEXHOMA_CHILD of $BEXHOMA_NUM_PODS)"
time clickbench_load clickbench_load_part
EXITCODE=$?
cat /tmp/OUTPUT.txt
# loaded rows: sum over the committed Stream Loads; all rows of the part must be loaded
FAILED=0
loaded=$(grep -oE '^BATCH_LOADED:[0-9]+$' /tmp/OUTPUT.txt | awk -F: '{ s += $2 } END { print s + 0 }')
if test $EXITCODE -eq 0 && test "$loaded" -eq "$lines"
then
    echo "Import ok"
    echo "BEXHOMA_INGEST:$part_name:$lines:$loaded:ok"
else
    # no retry: the failed batch is rolled back, but the batches before it are committed
    echo "Import failed (expected $lines rows, Stream Load reported $loaded)"
    echo "BEXHOMA_INGEST:$part_name:$lines:$loaded:failed"
    FAILED=1
fi

######################## End ###################
clickbench_finish $FAILED
