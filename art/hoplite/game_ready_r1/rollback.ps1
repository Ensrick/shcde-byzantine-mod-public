param([Parameter(Mandatory=$true)][string]$BackupPath)
$ErrorActionPreference='Stop'
if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){throw 'Close the game before rollback.'}
$backup=(Resolve-Path -LiteralPath $BackupPath).Path
$r=Get-Content -LiteralPath (Join-Path $backup 'install.json') -Raw | ConvertFrom-Json
if($r.schema -cne 'hoplite_complete_install/1' -or $r.backup -ine $backup){throw 'Unexpected rollback receipt.'}
$plugin=Join-Path $r.game 'BepInEx/plugins/ByzantinePreview';$unit=Join-Path $plugin 'units/Hoplite';$dll=Join-Path $plugin 'ByzantinePreview.dll'
function Sha([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
if((Sha $r.record) -ine $r.installedReceiptSha256 -or (Sha $dll) -ine $r.dllSha256){throw 'A later install changed this runtime/receipt; do not roll it back over newer work.'}
$current=Get-Content -LiteralPath $r.record -Raw | ConvertFrom-Json
foreach($f in $current.files){if((Sha (Join-Path $plugin $f.path)) -ine $f.sha256){throw 'Current install differs; preserve later work.'}}
$old=Get-Content -LiteralPath (Join-Path $backup 'previous-installed.json') -Raw | ConvertFrom-Json
$priorDll=@($old.files | Where-Object {$_.path -ieq 'ByzantinePreview.dll'})
if($priorDll.Count -ne 1 -or (Sha (Join-Path $backup 'previous-ByzantinePreview.dll')) -ine $priorDll[0].sha256){throw 'Backup runtime differs.'}
foreach($f in $old.files | Where-Object {$_.path.StartsWith('units\Hoplite\',[StringComparison]::OrdinalIgnoreCase)}){
    if((Sha (Join-Path (Join-Path $backup 'previous-Hoplite') $f.path.Substring('units\Hoplite\'.Length))) -ine $f.sha256){throw 'Backup Hoplite differs.'}
}
$target=(Resolve-Path -LiteralPath $unit).Path
if($target -ine [IO.Path]::GetFullPath((Join-Path $plugin 'units/Hoplite'))){throw 'Unexpected rollback unit target.'}
Move-Item -LiteralPath $target -Destination (Join-Path $backup 'rolled-back-Hoplite')
Move-Item -LiteralPath (Join-Path $backup 'previous-Hoplite') -Destination $unit
Copy-Item -LiteralPath (Join-Path $backup 'previous-ByzantinePreview.dll') -Destination $dll -Force
Copy-Item -LiteralPath (Join-Path $backup 'previous-installed.json') -Destination $r.record -Force
Write-Output 'Restored prior Hoplite art, runtime and installed receipt. The game was not started.'
