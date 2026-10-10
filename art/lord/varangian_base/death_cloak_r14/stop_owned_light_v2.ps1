$ErrorActionPreference = 'Stop'
$lordChild = Get-CimInstance Win32_Process -Filter 'ProcessId = 58104'
if (-not $lordChild) { throw 'Owned child has already exited; do not stop another process' }
if ($lordChild.CommandLine -notlike '*native_refined_light_v1.py*' -or $lordChild.CommandLine -notlike '*death_cloak_r14/refined_light_v1*') { throw 'Owned child identity mismatch' }
$lordParent = Get-CimInstance Win32_Process -Filter "ProcessId = $($lordChild.ParentProcessId)"
if (-not $lordParent -or $lordParent.CommandLine -notlike '*run_refined_light_v1.ps1*' -or $lordParent.CommandLine -notlike '*death_cloak_r14/refined_light_v1*') { throw 'Owned waiting launcher identity mismatch' }
$lordFolder = 'C:/CodexArtBackups/lord-varangian/death_cloak_r14/refined_light_v1'
$lordLog = Join-Path (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path 'art/varangian/_scratch/logs/lord_death_r14_refined_light_v1.log'
$lordStream = [System.IO.File]::Open($lordLog,[System.IO.FileMode]::Open,[System.IO.FileAccess]::Read,[System.IO.FileShare]::ReadWrite); try { $lordBefore = [Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData($lordStream)) } finally { $lordStream.Dispose() }
Stop-Process -Id $lordChild.ProcessId -ErrorAction Stop
$lordReceipt = @{ state='STOPPED_INCOMPLETE'; nativeProcess=$lordChild.ProcessId; verifiedParent=$lordParent.ProcessId; lastObservedFrame=90; reason='Standing warmup developed712 raw body/gear crossings and109mm clasp drift; no complete death/half-frame/display judgement'; logBeforeStop=$lordBefore; stoppedAtUtc=[DateTime]::UtcNow.ToString('o') }
$lordReceipt | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $lordFolder 'stopped_owned_process.json')
Write-Output 'Stopped only verified owned lower-mass native child; launcher exits on its nonzero result.'
