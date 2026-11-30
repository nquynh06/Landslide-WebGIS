# Run from any directory. All pipeline paths are relative to research/.
$QgisPython = if ($env:LANDSLIDE_QGIS_PYTHON) { $env:LANDSLIDE_QGIS_PYTHON } else { 'C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat' }
$PipelineArgs = $args
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $QgisPython)) {
    throw 'QGIS Python not found; set LANDSLIDE_QGIS_PYTHON to your python-qgis.bat path.'
}
Push-Location $PSScriptRoot
try {
    if ($PipelineArgs.Count -eq 1 -and $PipelineArgs[0] -eq 'setup') {
        & $QgisPython -m pip install --target .deps --no-deps -r requirements-qgis.txt
    } else {
        & $QgisPython run.py @PipelineArgs
    }
    if ($LASTEXITCODE -ne 0) { throw "Pipeline exited with code $LASTEXITCODE" }
} finally {
    Pop-Location
}
