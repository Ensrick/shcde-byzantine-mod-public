$ErrorActionPreference='Stop'
$lordRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$lordCase='C:/CodexArtBackups/lord-varangian/death_cloak_r14/feasible_contact48_v1'
$lordArchive=Join-Path $lordCase 'stopped_warmup_evidence_v1'
if(Test-Path -LiteralPath $lordArchive){throw 'Preserve prior receipt'}
$lordProcesses=@(Get-CimInstance Win32_Process -Filter "name = 'blender.exe'" | Where-Object {
 $_.ExecutablePath -eq 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -and
 $_.CommandLine.Contains((Join-Path $PSScriptRoot 'native_feasible_contact48_v1.py')) -and
 $_.CommandLine.Contains($lordCase)
})
if($lordProcesses.Count -ne 1){throw 'Exact private native process not unique'}
$lordProgress=Get-Content -Raw -LiteralPath (Join-Path $lordCase 'progress.json') | ConvertFrom-Json
$lordLast=$lordProgress[-1]
if($lordLast.frame -lt 30 -or $lordLast.frame -ge 120){throw 'Unexpected settling phase'}
$lordCount=0
$lordLast.crossings.PSObject.Properties | ForEach-Object {$lordCount += $_.Value}
if($lordCount -lt 800){throw 'Expected reproduced warmup regression absent'}
New-Item -ItemType Directory -Path $lordArchive | Out-Null
$lordItems=@((Join-Path $lordCase 'progress.json'),(Join-Path $lordRepo 'art/varangian/_scratch/logs/lord_death_r14_feasible_contact48_v1.log'),(Join-Path $lordRepo 'art/varangian/_scratch/logs/lord_death_r14_feasible_contact48_v1.err'))
$lordSnapshots=@()
foreach($lordFile in $lordItems){
 $lordBefore=Get-FileHash -LiteralPath $lordFile -Algorithm SHA256
 $lordCopy=Join-Path $lordArchive ([IO.Path]::GetFileName($lordFile))
 Copy-Item -LiteralPath $lordFile -Destination $lordCopy
 $lordAfter=Get-FileHash -LiteralPath $lordFile -Algorithm SHA256
 $lordSnapshots+=@{file=[IO.Path]::GetFileName($lordFile);copiedSha256=(Get-FileHash -LiteralPath $lordCopy -Algorithm SHA256).Hash;sourceStableDuringCopy=($lordBefore.Hash -eq $lordAfter.Hash)}
}
$lordProcess=$lordProcesses[0]
$lordVerify=Get-CimInstance Win32_Process -Filter "ProcessId = $($lordProcess.ProcessId)"
if($lordVerify.CommandLine -ne $lordProcess.CommandLine){throw 'Private process identity changed'}
Stop-Process -Id $lordProcess.ProcessId
@{state='STOPPED_INCOMPLETE';collectedAtUtc=[DateTime]::UtcNow.ToString('o');frame=$lordLast.frame;rawContacts=$lordCount;nativeProcess=$lordProcess.ProcessId;commandLine=$lordProcess.CommandLine;evidence=$lordSnapshots;reason='Contact48 plus43 rigid supports regresses stationary settling:0 contacts at10,59 at20,804 at30. Stopped before displayed action; no full candidate or approval.'} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $lordArchive 'stop_receipt.json')
