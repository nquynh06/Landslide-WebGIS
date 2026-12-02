param([switch]$Check)
$ErrorActionPreference = 'Stop'
$Config = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
function Resolve-FinalPath([string]$Value) {
    if ([string]::IsNullOrWhiteSpace($Value)) { throw 'Empty path in final/config.json.' }
    if ([IO.Path]::IsPathRooted($Value)) { return [IO.Path]::GetFullPath($Value) }
    return [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $Value))
}
$Python = Resolve-FinalPath $Config.qgis_python
$Arguments = @('-B', (Join-Path $PSScriptRoot 'code/region_experiment.py'), 'predict',
    '--model', (Join-Path $PSScriptRoot 'weights/model.joblib'),
    '--input', (Resolve-FinalPath $Config.input),
    '--output', (Resolve-FinalPath $Config.output),
    '--gis-dir', (Resolve-FinalPath $Config.gis_directory), '--aoi', $Config.aoi)
if ($Check) {
    Write-Output $Python
    Write-Output $Arguments
    exit 0
}
if (-not (Test-Path -LiteralPath $Python)) { throw 'Edit qgis_python in final/config.json.' }
$PreviousPythonPath = $env:PYTHONPATH
$PreviousUtf8 = $env:PYTHONUTF8
$PreviousEncoding = $env:PYTHONIOENCODING
try {
    $env:PYTHONPATH = (@((Join-Path $PSScriptRoot '.deps'), (Join-Path $PSScriptRoot '../.deps')) + @($PreviousPythonPath) | Where-Object { $_ }) -join [IO.Path]::PathSeparator
    $env:PYTHONUTF8 = '1'
    $env:PYTHONIOENCODING = 'utf-8'
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Final LR prediction failed: exit $LASTEXITCODE" }
} finally {
    $env:PYTHONPATH = $PreviousPythonPath
    $env:PYTHONUTF8 = $PreviousUtf8
    $env:PYTHONIOENCODING = $PreviousEncoding
}
