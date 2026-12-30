# Pushes README.md files to Docker Hub repository descriptions.
#
# Usage:
#   .\scripts\push_dockerhub_descriptions.ps1 -Username bexhoma -Password YOUR_PASSWORD
#
# The script authenticates once, then PATCHes the full_description of every
# bexhoma/* repository that has a corresponding README.md in the images/ tree.

param(
    [Parameter(Mandatory)][string]$Username,
    [Parameter(Mandatory)][string]$Password
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Map: Docker Hub repository slug -> relative path to README.md
$images = [ordered]@{
    'evaluator_dbmsbenchmarker'  = 'images\evaluator_dbmsbenchmarker\README.md'
    'benchmarker_dbmsbenchmarker'= 'images\benchmarker_dbmsbenchmarker\README.md'
    'monitoring'                 = 'images\monitoring\README.md'
    'benchmarker_hammerdb'       = 'images\hammerdb\benchmarker\README.md'
    'generator_hammerdb'         = 'images\hammerdb\generator\README.md'
    'benchmarker_ycsb'           = 'images\ycsb\benchmarker\README.md'
    'generator_ycsb'             = 'images\ycsb\generator\README.md'
    'generator_benchbase'        = 'images\benchbase\README.md'
    'benchmarker_benchbase'      = 'images\benchbase\README.md'
    'generator_tpch'             = 'images\tpch\generator\README.md'
    'loader_tpch_postgresql'     = 'images\tpch\loader_postgresql\README.md'
    'loader_tpch_mysql'          = 'images\tpch\loader_mysql\README.md'
    'loader_tpch_mariadb'        = 'images\tpch\loader_mariadb\README.md'
    'loader_tpch_monetdb'        = 'images\tpch\loader_monetdb\README.md'
    'loader_tpch_clickhouse'     = 'images\tpch\loader_clickhouse\README.md'
    'loader_tpch_db2'            = 'images\tpch\loader_db2\README.md'
    'loader_tpch_oracle'         = 'images\tpch\loader_oracle\README.md'
    'loader_tpch_sqlserver'      = 'images\tpch\loader_sqlserver\README.md'
    'loader_tpch_starrocks'      = 'images\tpch\loader_starrocks\README.md'
    'loader_tpch_doris'          = 'images\tpch\loader_doris\README.md'
    'loader_tpch_trino'          = 'images\tpch\loader_trino\README.md'
    'generator_tpch_refresh'           = 'images\tpch_refresh\generator\README.md'
    'loader_tpch_refresh_postgresql'   = 'images\tpch_refresh\loader_postgresql\README.md'
    'loader_tpch_refresh_mysql'        = 'images\tpch_refresh\loader_mysql\README.md'
    'loader_tpch_refresh_mariadb'      = 'images\tpch_refresh\loader_mariadb\README.md'
    'loader_tpch_refresh_monetdb'      = 'images\tpch_refresh\loader_monetdb\README.md'
    'loader_tpch_refresh_clickhouse'   = 'images\tpch_refresh\loader_clickhouse\README.md'
    'loader_tpch_refresh_db2'          = 'images\tpch_refresh\loader_db2\README.md'
    'loader_tpch_refresh_oracle'       = 'images\tpch_refresh\loader_oracle\README.md'
    'loader_tpch_refresh_sqlserver'    = 'images\tpch_refresh\loader_sqlserver\README.md'
    'loader_tpch_refresh_starrocks'    = 'images\tpch_refresh\loader_starrocks\README.md'
    'loader_tpch_refresh_doris'        = 'images\tpch_refresh\loader_doris\README.md'
    'loader_tpch_refresh_trino'        = 'images\tpch_refresh\loader_trino\README.md'
    'generator_tpcds'            = 'images\tpcds\generator\README.md'
    'loader_tpcds_postgresql'    = 'images\tpcds\loader_postgresql\README.md'
    'loader_tpcds_mysql'         = 'images\tpcds\loader_mysql\README.md'
    'loader_tpcds_mariadb'       = 'images\tpcds\loader_mariadb\README.md'
    'loader_tpcds_monetdb'       = 'images\tpcds\loader_monetdb\README.md'
    'loader_tpcds_clickhouse'    = 'images\tpcds\loader_clickhouse\README.md'
    'loader_tpcds_db2'           = 'images\tpcds\loader_db2\README.md'
    'loader_tpcds_starrocks'     = 'images\tpcds\loader_starrocks\README.md'
    'loader_tpcds_doris'         = 'images\tpcds\loader_doris\README.md'
    'loader_tpcds_trino'         = 'images\tpcds\loader_trino\README.md'
    'generator_ssb'              = 'images\ssb\generator\README.md'
    'loader_ssb_postgresql'      = 'images\ssb\loader_postgresql\README.md'
    'loader_ssb_mysql'           = 'images\ssb\loader_mysql\README.md'
    'loader_ssb_mariadb'         = 'images\ssb\loader_mariadb\README.md'
    'loader_ssb_monetdb'         = 'images\ssb\loader_monetdb\README.md'
    'loader_ssb_clickhouse'      = 'images\ssb\loader_clickhouse\README.md'
    'loader_ssb_starrocks'       = 'images\ssb\loader_starrocks\README.md'
    'loader_ssb_doris'           = 'images\ssb\loader_doris\README.md'
    'generator_clickbench'             = 'images\clickbench\README.md'
    'loader_clickbench_postgresql'     = 'images\clickbench\README.md'
    'loader_clickbench_clickhouse'     = 'images\clickbench\README.md'
    'loader_clickbench_monetdb'        = 'images\clickbench\README.md'
    'loader_clickbench_mariadb'        = 'images\clickbench\README.md'
    'loader_clickbench_starrocks'      = 'images\clickbench\README.md'
    'loader_clickbench_doris'          = 'images\clickbench\README.md'
    'loader_clickbench_s3'             = 'images\clickbench\README.md'
    'benchmarker_hardware'       = 'images\hardware\benchmarker\README.md'
    'sut_hardware'               = 'images\hardware\sut\README.md'
}

# Authenticate
Write-Host "Authenticating as $Username ..."
$loginBody = "{`"username`":`"$Username`",`"password`":`"$Password`"}"
$loginResponse = Invoke-RestMethod -Method Post `
    -Uri 'https://hub.docker.com/v2/users/login/' `
    -ContentType 'application/json' `
    -Body $loginBody
$token = $loginResponse.token
if ($token) {
    Write-Host "Authentication successful (token: $($token.Substring(0,8))...)"
} else {
    Write-Host "Authentication failed - no token returned."
    exit 1
}

Add-Type -AssemblyName System.Web.Extensions
$serializer = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$serializer.MaxJsonLength = [int]::MaxValue

$projectRoot = Split-Path $PSScriptRoot -Parent

Write-Host "PSScriptRoot : $PSScriptRoot"
Write-Host "Project root : $projectRoot"
Write-Host "Image count  : $($images.Count)"

$ok = 0
$failed = @()

foreach ($entry in $images.GetEnumerator()) {
    $repo = $entry.Key
    $readmePath = Join-Path $projectRoot $entry.Value
    Write-Host "  -> $repo  ($readmePath)"
    if (-not (Test-Path $readmePath)) {
        Write-Host "  SKIP $repo - README not found at $readmePath"
        continue
    }
    $readme = Get-Content $readmePath -Raw -Encoding UTF8
    # Relative links resolve against hub.docker.com and break there; use GitHub URLs
    $relative = [regex]::Matches($readme, '\]\((?!https?://|#|mailto:)[^)]*\)')
    if ($relative.Count -gt 0) {
        Write-Host "  FAIL $repo - relative link(s), use https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/...: $(($relative | ForEach-Object { $_.Value }) -join ', ')"
        $failed += $repo
        continue
    }
    $body = $serializer.Serialize(@{ full_description = [string]$readme })
    # PowerShell 5.1 encodes a string -Body as ISO-8859-1, turning non-Latin-1
    # characters (box drawing, em dash, arrows) into '?'; send UTF-8 bytes instead
    $body = [System.Text.Encoding]::UTF8.GetBytes($body)
    $uri = "https://hub.docker.com/v2/repositories/bexhoma/$repo/"
    try {
        Invoke-RestMethod -Method Patch `
            -Uri $uri `
            -Headers @{ Authorization = "Bearer $token" } `
            -ContentType 'application/json; charset=utf-8' `
            -Body $body | Out-Null
        Write-Host "  OK  $repo"
        $ok++
    } catch {
        Write-Host "  FAIL $repo - $($_.Exception.Message)"
        $failed += $repo
    }
}

Write-Host ""
Write-Host "$ok updated, $($failed.Count) failed."
if ($failed.Count -gt 0) {
    Write-Host "Failed repositories:"
    $failed | ForEach-Object { Write-Host "  $_" }
    exit 1
}
