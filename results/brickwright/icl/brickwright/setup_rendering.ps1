param(
    [string]$Archive,
    [string]$PythonPath = 'E:\anaconda3\envs\brick\python.exe',
    [switch]$NoOpen
)

$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Install the dependencies first by running run_deepseek.ps1.'
}
$libraryPath = $env:LDRAW_LIBRARY_PATH
$libraryReady = $libraryPath -and
    (Test-Path -LiteralPath (Join-Path $libraryPath 'parts\3001.dat')) -and
    (Test-Path -LiteralPath (Join-Path $libraryPath 'p\stud.dat')) -and
    (Test-Path -LiteralPath (Join-Path $libraryPath 'LDConfig.ldr'))
if (-not $libraryReady) {
    $installArgs = @('-X', 'utf8', (Join-Path $PSScriptRoot 'scripts\setup_ldraw.py'))
    if ($Archive) { $installArgs += @('--archive', $Archive) }
    & $pythonPath @installArgs
    if ($LASTEXITCODE -ne 0) { throw 'Complete LDraw library installation failed.' }
    $libraryPath = Join-Path $PSScriptRoot 'ldraw-library'
}
$env:LDRAW_LIBRARY_PATH = $libraryPath
Write-Host "LDraw configured: $libraryPath"
& $pythonPath -X utf8 (Join-Path $PSScriptRoot 'scripts\check_rendering.py')
if ($LASTEXITCODE -ne 0) { throw 'Rendering check failed; no model generation was started.' }
if (-not $NoOpen) {
    $latest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'output\render-check\latest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Invoke-Item -LiteralPath $latest.image
}
