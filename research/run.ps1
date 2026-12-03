# Run from any directory. All pipeline paths are relative to research/.
$PipelineArgs = @($args)
$ErrorActionPreference = 'Stop'
$UseWorkflow = $PipelineArgs.Count -gt 0 -and $PipelineArgs[0] -eq 'workflow'
$QgisPython = if ($env:LANDSLIDE_QGIS_PYTHON) {
    $env:LANDSLIDE_QGIS_PYTHON
} elseif ($UseWorkflow) {
    $WorkflowConfigPath = Join-Path $PSScriptRoot 'configs/workflow.json'
    $WorkflowConfig = Get-Content -LiteralPath $WorkflowConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $WorkflowConfig.runtime.qgis_python) { throw 'Missing runtime.qgis_python in configs/workflow.json.' }
    $WorkflowConfig.runtime.qgis_python
} else {
    'C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat'
}
if ($UseWorkflow -and -not [IO.Path]::IsPathRooted($QgisPython)) {
    $QgisPython = Join-Path $PSScriptRoot $QgisPython
}
if (-not (Test-Path -LiteralPath $QgisPython)) {
    if ($UseWorkflow) { throw 'QGIS Python not found; edit runtime.qgis_python in research/configs/workflow.json.' }
    throw 'QGIS Python not found; set LANDSLIDE_QGIS_PYTHON to your python-qgis.bat path.'
}
Push-Location $PSScriptRoot
try {
    if ($PipelineArgs.Count -eq 1 -and $PipelineArgs[0] -eq 'setup') {
        & $QgisPython -m pip install --target .deps --no-deps -r requirements-qgis.txt
    } elseif ($UseWorkflow) {
        $env:PYTHONUTF8 = '1'
        $env:PYTHONIOENCODING = 'utf-8'
        $WorkflowArgs = @($PipelineArgs | Select-Object -Skip 1)
        & $QgisPython -B workflow.py @WorkflowArgs
    } else {
        & $QgisPython run.py @PipelineArgs
    }
    if ($LASTEXITCODE -ne 0) { throw "Pipeline exited with code $LASTEXITCODE" }
} finally {
    Pop-Location
}
