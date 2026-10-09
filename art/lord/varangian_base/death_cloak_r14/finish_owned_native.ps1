param([Parameter(Mandatory=$true)][int]$LordProcessId)
# Rescue only this exact R14 native run from the ordinary15-minute launcher.
# Attach its process handle first, verify its parent command, then retire ONLY
# the waiting parent. The Blender child continues with its original inputs.
$ErrorActionPreference = 'Stop'
$lordNative = Get-CimInstance Win32_Process -Filter "ProcessId=$LordProcessId"
if (-not $lordNative -or $lordNative.Name -ne 'blender.exe' -or
    $lordNative.CommandLine -notlike '*death_cloak_r14/native_unified_rear_pins.py*' -or
    $lordNative.CommandLine -notlike '*death_cloak_r14/unified_v4*') { throw 'Not this owned native run' }
$lordParent = Get-CimInstance Win32_Process -Filter "ProcessId=$($lordNative.ParentProcessId)"
if (-not $lordParent -or $lordParent.CommandLine -notlike '*-Tag*lord_death_r14_unified_v4*' -or
    $lordParent.CommandLine -notlike '*art/lord/animation_review/run_review.ps1*') { throw 'Not this owned waiting launcher' }
$lordHandle = Get-Process -Id $LordProcessId
$null = $lordHandle.Handle
$lordElapsed = ((Get-Date) - $lordNative.CreationDate).TotalMilliseconds
$lordRemaining = [int][Math]::Max(1,1800000-$lordElapsed)
$lordReceipt = 'C:/CodexArtBackups/lord-varangian/death_cloak_r14/unified_v4/process_waiter.json'
@{ state='Attached'; nativeProcess=$LordProcessId; retiredWaitingParent=$lordNative.ParentProcessId; totalBoundMilliseconds=1800000; elapsedAtAttach=$lordElapsed } | ConvertTo-Json | Set-Content -LiteralPath $lordReceipt
Stop-Process -Id $lordNative.ParentProcessId -ErrorAction Stop
if (-not $lordHandle.WaitForExit($lordRemaining)) { $lordHandle.Kill(); throw 'Owned native run exceeded30-minute total bound' }
if ($lordHandle.ExitCode -ne 0) { throw "Owned native Blender failed with exit code $($lordHandle.ExitCode)" }
@{ state='Complete'; nativeProcess=$LordProcessId; exitCode=$lordHandle.ExitCode; totalBoundMilliseconds=1800000 } | ConvertTo-Json | Set-Content -LiteralPath $lordReceipt
Write-Output '## Owned native Blender completed with exit0'
