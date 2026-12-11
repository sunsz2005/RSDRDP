param(
    [Parameter(Mandatory=$true)][string]$Python,
    [Parameter(Mandatory=$true)][string]$LogDir
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$failed = @()
foreach ($suite in @('validate', 'cost', 'scale')) {
    $start = Get-Date -Format o
    Add-Content -LiteralPath (Join-Path $LogDir 'queue.log') -Value "$start START $suite"
    & $Python -u run.py $suite --profile full 1> (Join-Path $LogDir "$suite.stdout.log") 2> (Join-Path $LogDir "$suite.stderr.log")
    $code = $LASTEXITCODE
    $end = Get-Date -Format o
    Add-Content -LiteralPath (Join-Path $LogDir 'queue.log') -Value "$end END $suite exit=$code"
    if ($code -ne 0) { $failed += $suite }
}
if ($failed.Count -gt 0) { exit 1 }
