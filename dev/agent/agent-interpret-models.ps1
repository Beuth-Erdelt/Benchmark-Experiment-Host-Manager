<#
.SYNOPSIS
Interpret finished agent investigations with several models, N replicas each.

.DESCRIPTION
Runs `bexhoma agent lifecycle --interpret <ids> --replicas N` once per model,
one model after another. Each call copies every investigation to the next free
<id>-<n> and interprets the result once per copy (dry run: a follow-up is only
designed and validated). The served model is recorded in each copy's
trajectory (meta event), study.yml and agent_summary.yml.

The model server is run as 'bundled' here, so each call stops its server at the
end and the next manifest can start. A model that fails does not stop the
others; the summary at the end lists every exit code.

.EXAMPLE
.\dev\agent\agent-interpret-models.ps1
.\dev\agent\agent-interpret-models.ps1 -Replicas 5 -Ids 20261216T194224727453
#>
param(
    [string[]]$Ids = @(
        '20261216T191006595140',
        '20261216T194224727453',
        '20261216T200540849575'
    ),
    [int]$Replicas = 10,
    [int]$Followups = 2,
    [int]$MaxTokens = 65536,
    [int]$Attempts = 10
)

# Label (only for readability; the served model is recorded from the server)
# and manifest, in the order they run.
$models = @(
    @{ Label = 'qwen3.8-27b';        Manifest = 'agent/k8s/vllm-qwen38-27b.yml' },
    @{ Label = 'ornith-1.5-35b-a3b'; Manifest = 'agent/k8s/vllm-ornith-15-35b-a3b.yml' },
    @{ Label = 'glm-4.7-flash-30b';  Manifest = 'agent/k8s/vllm-glm47-flash-30b.yml' },
    @{ Label = 'muse-glimmer-30b';   Manifest = 'agent/k8s/vllm-muse-glimmer-30b.yml' }
)

$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repo

foreach ($model in $models) {
    if (-not (Test-Path $model.Manifest)) {
        Write-Error "manifest not found: $($model.Manifest)"
        exit 2
    }
}

# Bundled: the server starts at the beginning of each call and stops at its
# end. Shared (the .env default) would leave it running, and the next manifest
# would then be refused.
$env:AGENT_MODEL_SERVER = 'bundled'

$idList = $Ids -join ','
$results = @()
foreach ($model in $models) {
    $started = Get-Date
    Write-Host ""
    Write-Host "=== $($model.Label): $Replicas replicas of $idList ($started)" -ForegroundColor Cyan
    & bexhoma agent lifecycle `
        --interpret $idList `
        --replicas $Replicas `
        --model $model.Label `
        --model-server-manifest $model.Manifest `
        --followups $Followups `
        --max-tokens $MaxTokens `
        --attempts $Attempts `
        --enable-thinking
    $code = $LASTEXITCODE
    $results += [pscustomobject]@{
        Model    = $model.Label
        ExitCode = $code
        Started  = $started
        Minutes  = [math]::Round(((Get-Date) - $started).TotalMinutes, 1)
    }
    # 2 means the arguments or the investigations were refused before anything
    # ran (e.g. a result has no report yet); every other model would fail alike.
    if ($code -eq 2) {
        Write-Host "refused before running; stopping here" -ForegroundColor Red
        break
    }
}

Write-Host ""
Write-Host "=== summary" -ForegroundColor Cyan
$results | Format-Table -AutoSize
if ($results | Where-Object { $_.ExitCode -ne 0 }) { exit 1 }
exit 0
