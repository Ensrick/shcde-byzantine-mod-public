param([Parameter(Mandatory=$true)][string]$Output,[string[]]$SourceNames=@())
$ErrorActionPreference='Stop'
$taskBlender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$taskRecipe=Join-Path $PSScriptRoot 'sample_sources.py'
$taskJob=[System.IO.Path]::GetFullPath($Output)
if(Test-Path -LiteralPath $taskJob){throw 'Fresh sample directory required'}
$taskParent=Split-Path -Parent $taskJob
New-Item -ItemType Directory -Path $taskParent -Force | Out-Null
$taskVersion=Split-Path -Leaf $taskJob
$taskScriptSnapshot=Join-Path $taskParent ($taskVersion+'_frozen.py')
if(Test-Path -LiteralPath $taskScriptSnapshot){throw 'Frozen recipe already exists'}
[System.IO.File]::WriteAllBytes($taskScriptSnapshot,[System.IO.File]::ReadAllBytes($taskRecipe))
$taskLog=Join-Path $taskParent ($taskVersion+'_stdout.log')
$taskErr=Join-Path $taskParent ($taskVersion+'_stderr.log')
$taskArgs=@('--background','--factory-startup','--threads','2','--python-exit-code','1','--python',('"'+$taskScriptSnapshot+'"'),'--',('"'+$taskJob+'"'))+$SourceNames
$taskChild=Start-Process -FilePath $taskBlender -ArgumentList $taskArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr
$taskStarted=[DateTime]::UtcNow
$taskPeak=0L
$taskReceipt=Join-Path $taskParent ($taskVersion+'_PROCESS.json')
@{pid=$taskChild.Id;blender=$taskBlender;arguments=$taskArgs;started_utc=$taskStarted.ToString('o');recipe=$taskScriptSnapshot;recipe_sha256=(Get-FileHash -LiteralPath $taskScriptSnapshot -Algorithm SHA256).Hash.ToLower();walltime_limit_seconds=600;status='RUNNING'} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $taskReceipt -Encoding utf8
while(-not $taskChild.HasExited){
    Start-Sleep -Seconds 2
    $taskChild.Refresh()
    if(-not $taskChild.HasExited){$taskPeak=[Math]::Max($taskPeak,$taskChild.WorkingSet64)}
    if(([DateTime]::UtcNow-$taskStarted).TotalSeconds -gt 600){
        $taskLive=Get-Process -Id $taskChild.Id
        if($taskLive.Path -ne $taskBlender){throw 'Owned PID path changed; refusing to stop'}
        Stop-Process -Id $taskChild.Id
        throw 'Owned source sampler exceeded600-second walltime'
    }
}
$taskChild.Refresh()
$taskResult=Get-Content -LiteralPath $taskReceipt -Raw | ConvertFrom-Json
$taskResult.status='EXITED'
$taskResult | Add-Member -NotePropertyName exit_code -NotePropertyValue $taskChild.ExitCode
$taskResult | Add-Member -NotePropertyName peak_observed_rss_bytes -NotePropertyValue $taskPeak
$taskResult | Add-Member -NotePropertyName elapsed_seconds -NotePropertyValue ([DateTime]::UtcNow-$taskStarted).TotalSeconds
$taskResult | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $taskReceipt -Encoding utf8
Get-Content -LiteralPath $taskLog -Tail 15
if($taskChild.ExitCode -ne 0){Get-Content -LiteralPath $taskErr -Tail 15;throw 'Sampler failed'}
$taskCapture=Get-Content -LiteralPath (Join-Path $taskJob 'RECEIPT.json') -Raw | ConvertFrom-Json
if($taskCapture.status -ne 'COMPLETE read-only exact-source capture'){throw 'Missing complete capture receipt'}
