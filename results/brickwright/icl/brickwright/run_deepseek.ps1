param(
    [string]$Prompt = 'A small red LEGO lighthouse on a square gray base, with a white stripe and a yellow lamp. Use at most 40 parts. Validate and finalize the build.',
    [string]$ApiBase = $(if ($env:DS_API_BASE) { $env:DS_API_BASE } else { 'https://api.deepseek.com' }),
    [string]$Model = 'deepseek-v4-flash',
    [string]$PythonPath = 'E:\anaconda3\envs\brick\python.exe',
    [switch]$CheckOnly,
    [switch]$SkipInstall,
    [switch]$NoOpen
)

$ErrorActionPreference = 'Stop'
if (-not $env:DS_API) {
    throw 'DS_API is missing in this process. Set it in your terminal before running this script.'
}

# Only the request reads the key; never print it or save it in a file.
$baseUrl = $ApiBase.TrimEnd('/')
Write-Host "Checking $Model at $baseUrl ..."
try {
    $catalog = Invoke-RestMethod -Uri "$baseUrl/models" -Headers @{
        Authorization = 'Bearer ' + $env:DS_API
    } -TimeoutSec 30
} catch {
    throw ('DeepSeek API check failed: ' + $_.Exception.Message)
}
if ($Model -notin @($catalog.data.id) -and -not (
    $Model -eq 'deepseek-v4-flash' -and 'deepseek-flash' -in @($catalog.data.id)
)) {
    $available = $catalog.data.id -join ', '
    throw "This endpoint does not list $Model. Available models: $available"
}
Write-Host 'API authentication and model availability passed.'
if ($CheckOnly) { return }

Push-Location $PSScriptRoot
$envNames = @('TEMP', 'TMP', 'DS_API_BASE', 'PYTHONUTF8', 'LDRAW_LIBRARY_PATH')
$previousEnv = @{}
foreach ($envName in $envNames) {
    $previousEnv[$envName] = [Environment]::GetEnvironmentVariable($envName, 'Process')
}
try {
    $tempPath = Join-Path $PSScriptRoot 'temp'
    New-Item -ItemType Directory -Path $tempPath -Force | Out-Null
    $env:TEMP = $tempPath
    $env:TMP = $tempPath
    $env:DS_API_BASE = $baseUrl
    # Apply UTF-8 to the agent and inherited Python build subprocesses.
    $env:PYTHONUTF8 = '1'
    if (-not (Test-Path -LiteralPath $PythonPath)) {
        throw 'Conda environment brick is missing. Create it with Python 3.12 first.'
    }
    if (-not $SkipInstall) {
        & $PythonPath -m pip install --cache-dir (Join-Path $tempPath 'pip-cache') `
            -c constraints-brick.txt -e packages/bricklayer -e packages/brickwright
        if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    }
    # Require the complete rendering pipeline before making paid model calls.
    & (Join-Path $PSScriptRoot 'setup_rendering.ps1') -PythonPath $PythonPath -NoOpen
    if ($baseUrl -in @('https://api.deepseek.com', 'https://api.deepseek.com/v1')) {
        Write-Host 'Budget uses estimated peak, uncached pricing; actual provider charges may be lower.'
    }
    & $PythonPath -X utf8 -m brickwright generate $Prompt --model $Model `
        --effort none --max-turns 40 --max-validations 10 --max-cost 1 `
        --request-timeout 120 --render-timeout 180 --no-use-subagents --records-dir output/deepseek
    if ($LASTEXITCODE -ne 0) { throw 'BrickWright generation failed. Inspect the record and transcript.' }
    Write-Host "Generation completed. Results: $PSScriptRoot\output\deepseek"
    if (-not $NoOpen) { & (Join-Path $PSScriptRoot 'view_results.ps1') }
} finally {
    foreach ($envName in $envNames) {
        [Environment]::SetEnvironmentVariable($envName, $previousEnv[$envName], 'Process')
    }
    Pop-Location
}
