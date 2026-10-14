param(
    [Parameter(Mandatory)][string]$Stage,
    [Parameter(Mandatory)][string]$Scope,
    [Parameter(Mandatory)][ValidateSet('cloak_0','mantle_0','cloak_1')][string]$PassName,
    [Parameter(Mandatory)][string]$Out,
    [string]$GoalsDir,
    [string]$Previous
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$script = Join-Path $PSScriptRoot 'dense_native_bake.py'
$log = "$Out`_console.log"
$receipt = "$Out`_process.json"
$record = [ordered]@{
    state = 'RUNNING'; wrapper_pid = $PID; pass_name = $PassName
    started_utc = [DateTime]::UtcNow.ToString('o'); stage = $Stage; scope = $Scope
    script_sha256 = (Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash.ToLowerInvariant()
    log = $log; out = $Out; native_exit_code = $null
}
$record | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $receipt -Encoding utf8
$arguments = @('-b','--python-exit-code','1','--python',$script,'--',
    '--stage',$Stage,'--scope',$Scope,'--pass-name',$PassName,'--out',$Out)
if ($GoalsDir) { $arguments += @('--goals-dir',$GoalsDir) }
if ($Previous) { $arguments += @('--previous',$Previous) }
try {
    Set-Location -LiteralPath $repo
    & $blender @arguments *> $log
    $record.native_exit_code = $LASTEXITCODE
    $record.state = if ($LASTEXITCODE -eq 0) { 'FINISHED' } else { 'FAILED' }
} catch {
    $record.state = 'EXECUTION_ERROR'
    $record.error = $_.Exception.Message
    $record.native_exit_code = -1
} finally {
    $record.finished_utc = [DateTime]::UtcNow.ToString('o')
    $record | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $receipt -Encoding utf8
}
exit $record.native_exit_code
