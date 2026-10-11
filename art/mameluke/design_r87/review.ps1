param([switch]$Quick,[switch]$Resume,[Parameter(Mandatory=$true)][string]$Tag)
$ErrorActionPreference='Stop'
if ($Quick -and $Resume) { throw 'Choose a quick preview or a full resumed review.' }
$taskRepo=[System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$sharedRepo=Join-Path (Split-Path $taskRepo) 'shcde-byzantine-mod'
$taskArgs=@('scene_receipt.json')
if ($Quick) { $taskArgs+='--quick' }
if ($Resume) { $taskArgs+='--resume' }
Push-Location -LiteralPath $sharedRepo
try {
    & './art/varangian/gear/run_blender.ps1' -Script (Join-Path $PSScriptRoot 'render.py') -Tag $Tag -ScriptArgs $taskArgs
    if ($LASTEXITCODE -ne 0) { throw 'Native render failed; do not compose or package.' }
    if (-not $Quick) {
        & 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -X utf8 (Join-Path $PSScriptRoot 'compose.py')
        if ($LASTEXITCODE -ne 0) { throw 'Native media verification failed; do not package.' }
    }
} finally { Pop-Location }
