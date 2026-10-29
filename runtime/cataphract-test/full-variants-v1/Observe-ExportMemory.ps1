param([Parameter(Mandatory=$true)][string]$Bank,[Parameter(Mandatory=$true)][string]$OutputDirectory,[int]$Seconds=1200)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$owned=[IO.Path]::GetFullPath((Join-Path $repo '_work\cataphract-full-variants-20261028')).TrimEnd('\')+'\'
$bankPath=[IO.Path]::GetFullPath($Bank);$outPath=[IO.Path]::GetFullPath($OutputDirectory)
if(-not $bankPath.StartsWith($owned,[StringComparison]::OrdinalIgnoreCase) -or -not $outPath.StartsWith($owned,[StringComparison]::OrdinalIgnoreCase)) { throw 'Use owned Cataphract bank/evidence directories' }
if($Seconds -lt 10 -or $Seconds -gt 7200) { throw 'Observer duration must be bounded' }
New-Item -ItemType Directory -Path $outPath -ErrorAction Stop | Out-Null
$trace=Join-Path $outPath 'samples.jsonl';$summary=Join-Path $outPath 'summary.json'
$rows=[Collections.Generic.List[object]]::new();$started=[DateTime]::UtcNow;$lastGpu=$null;$iteration=0
function Publish-Summary {
 $active=@($rows | Where-Object { $_.Processes.Count -gt 0 })
 $byRole=@($active | ForEach-Object { $_.Processes } | Group-Object Role | ForEach-Object {
  [pscustomobject]@{Role=$_.Name;PeakWorkingSetGiB=(($_.Group.WorkingSetBytes | Measure-Object -Maximum).Maximum/1GB);PeakPrivateGiB=(($_.Group.PrivateBytes | Measure-Object -Maximum).Maximum/1GB)}
 })
 [pscustomobject]@{StartedUtc=$started.ToString('o');ObservedUtc=[DateTime]::UtcNow.ToString('o');Samples=$rows.Count;FirstPhase=($active | Select-Object -First 1).Phase;LatestPhase=($active | Select-Object -Last 1).Phase;MinimumFreePhysicalGiB=($rows.FreePhysicalGiB | Measure-Object -Minimum).Minimum;MinimumFreeVirtualGiB=($rows.FreeVirtualGiB | Measure-Object -Minimum).Minimum;Processes=$byRole;Limits='Read-only sampled process attribution; GPU metric is whole-device. Does not establish a leak or native pixel/whole-bank acceptance.'} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $summary -Encoding utf8
}
try {
 while(([DateTime]::UtcNow-$started).TotalSeconds -lt $Seconds) {
  $job=Get-Content -LiteralPath (Join-Path $bankPath 'JOB.json') -Raw | ConvertFrom-Json
  $system=Get-CimInstance Win32_OperatingSystem;$processes=@();$phase=$null;$action=$null
  if(-not $job.finished -and $job.pid) {
   $identity=Get-CimInstance Win32_Process -Filter "ProcessId = $($job.pid)"
   if($identity -and $identity.Name -eq 'blender.exe' -and $identity.CommandLine -and $identity.CommandLine.Contains('--producer 826179ba507e59334417179da7214797dd2d8a75')) {
    $items=@([pscustomobject]@{Id=[int]$job.pid;Role='Blender'})
    $items+=@(Get-CimInstance Win32_Process -Filter "ParentProcessId = $($job.pid)" | Where-Object { $_.CommandLine -like '*shadow_worker.py*' } | ForEach-Object { [pscustomobject]@{Id=$_.ProcessId;Role='ShadowWorker'} })
    foreach($item in $items) {
     $proc=Get-Process -Id $item.Id -ErrorAction SilentlyContinue
     if($null -ne $proc) { $processes+=[pscustomobject]@{Id=$item.Id;Role=$item.Role;WorkingSetBytes=$proc.WorkingSet64;PrivateBytes=$proc.PrivateMemorySize64;CPUSeconds=$proc.CPU;Handles=$proc.HandleCount;Threads=$proc.Threads.Count} }
    }
    $actionIndex=[Array]::IndexOf($job.command,'--action');$action=$job.command[$actionIndex+1]
    $progressPath=Join-Path $bankPath "$action\progress.json"
    if(Test-Path -LiteralPath $progressPath) { $phase=(Get-Content -LiteralPath $progressPath -Raw | ConvertFrom-Json).phases_done }
   }
  }
  if($iteration%6 -eq 0) { $lastGpu=(& nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader) -join '; ' }
  $row=[pscustomobject]@{Utc=[DateTime]::UtcNow.ToString('o');Action=$action;Phase=$phase;FreePhysicalGiB=($system.FreePhysicalMemory*1024/1GB);FreeVirtualGiB=($system.FreeVirtualMemory*1024/1GB);Processes=$processes;WholeGpu=$lastGpu}
  $rows.Add($row);$row | ConvertTo-Json -Depth 5 -Compress | Add-Content -LiteralPath $trace -Encoding utf8
  if($iteration%6 -eq 0) { Publish-Summary }
  $iteration++;Start-Sleep -Seconds 5
 }
} finally { Publish-Summary }
