$ErrorActionPreference='Stop'
$r114Output='C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r114'
$r114Manifest=Join-Path $PSScriptRoot 'lamellar_riding_fast_render.json'
$r114Readback=Join-Path $PSScriptRoot 'lamellar_riding_fast_readback.json'
$r114Deadline=(Get-Date).AddMinutes(100)
while ($true) {
 if ((Get-Date) -gt $r114Deadline) { throw 'First four CPU actions did not finish' }
 try {
  $r114Data=Get-Content -LiteralPath $r114Manifest -Raw | ConvertFrom-Json
  $r114Checks=Get-Content -LiteralPath $r114Readback -Raw | ConvertFrom-Json
  $r114Complete=@($r114Data.images | Group-Object aim | Where-Object { $_.Count -eq 127 } | ForEach-Object { [int]$_.Name })
  if (@(1..4 | Where-Object { $_ -notin $r114Complete }).Count -eq 0 -and @($r114Checks | Where-Object { $_.aim -in 1..4 }).Count -eq 4) { break }
 } catch { }
 Start-Sleep -Seconds 2
}
$r114Snapshot=Join-Path $r114Output 'batch_snapshots/cpu_first4'
if (Test-Path -LiteralPath $r114Snapshot) { throw 'Preserve batch snapshots' }
New-Item -ItemType Directory -Path $r114Snapshot -Force | Out-Null
Copy-Item -LiteralPath $r114Manifest -Destination (Join-Path $r114Snapshot 'render.json')
Copy-Item -LiteralPath $r114Readback -Destination (Join-Path $r114Snapshot 'readback.json')
$r114Owned=Get-CimInstance Win32_Process -Filter "name='blender.exe'" | Where-Object { $_.CommandLine -match 'design_r114[\\/]render_cpu.py' -and $_.CommandLine -match '-- lamellar_riding' }
if (@($r114Owned).Count -gt 1) { throw 'Ambiguous original CPU worker; do not stop' }
$r114Workers=@($r114Owned | Select-Object ProcessId,CommandLine)
foreach ($r114Worker in $r114Owned) { Stop-Process -Id $r114Worker.ProcessId }
[pscustomobject]@{scope='Original CPU batch first4 complete actions frozen; remaining5..7 assigned to separate tail batch. Native PNGs, recipes, partial images and logs preserved. No game/desktop.';render=(Join-Path $r114Snapshot 'render.json');readback=(Join-Path $r114Snapshot 'readback.json');render_sha256=(Get-FileHash -LiteralPath (Join-Path $r114Snapshot 'render.json') -Algorithm SHA256).Hash.ToLower();readback_sha256=(Get-FileHash -LiteralPath (Join-Path $r114Snapshot 'readback.json') -Algorithm SHA256).Hash.ToLower();stopped_workers=$r114Workers} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'cpu_first4_stop.json') -Encoding utf8
'First4 CPU actions preserved; tail worker owns5..7.'
