<# Install the complete Hoplite package and its runtime, preserving all other units/audio/config.
   No game launch. -DryRun performs read-only package and installed-receipt checks. #>
[CmdletBinding()]
param(
    [string]$PackagePath=(Join-Path $PSScriptRoot 'out/package'),
    [string]$GamePath='C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition',
    [string]$RecordPath=(Join-Path $PSScriptRoot '../../../runtime/preview/installed.json'),
    [string]$Python='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',
    [switch]$DryRun
)
$ErrorActionPreference='Stop'
if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){throw 'Close the game before installing.'}
$package=(Resolve-Path -LiteralPath $PackagePath).Path
$game=(Resolve-Path -LiteralPath $GamePath).Path
$plugin=Join-Path $game 'BepInEx/plugins/ByzantinePreview'
$unit=Join-Path $plugin 'units/Hoplite';$dll=Join-Path $plugin 'ByzantinePreview.dll'
$recordFile=(Resolve-Path -LiteralPath $RecordPath).Path
$receipt=Get-Content -LiteralPath "$package/receipt.json" -Raw | ConvertFrom-Json
if($receipt.schema -cne 'hoplite_game_ready_receipt/1' -or $receipt.total_frames -ne 29540){throw 'Unexpected package receipt.'}
function Sha([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
if((Sha "$package/ByzantinePreview.dll") -ine $receipt.dll_sha256){throw 'Package runtime hash differs.'}
if($receipt.runtime_checks -cne 'ALL CHECKS PASSED'){throw 'Package has no passing runtime-check receipt.'}
& $Python (Join-Path $PSScriptRoot 'check.py') --package $package
if($LASTEXITCODE -ne 0){throw 'Package validation failed.'}
$old=Get-Content -LiteralPath $recordFile -Raw | ConvertFrom-Json
if(-not $old.installed -or [IO.Path]::GetFullPath($old.game).TrimEnd('\') -ine $game.TrimEnd('\')){throw 'Installed receipt belongs to another game.'}
foreach($f in $old.files){
    $p=[IO.Path]::GetFullPath((Join-Path $plugin $f.path))
    if(-not $p.StartsWith($plugin+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Installed receipt path escapes plugin.'}
    if((Sha $p) -ine $f.sha256){throw "Installed file differs from receipt: $($f.path)"}
}
$recordHash=Sha $recordFile
function Others {
    $lines=@()
    foreach($f in Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx') -File -Recurse){
        if($f.FullName.StartsWith($unit+'\',[StringComparison]::OrdinalIgnoreCase) -or $f.FullName -ieq $dll){continue}
        $lines+=($f.FullName+'|'+(Sha $f.FullName))
    }
    ($lines | Sort-Object) -join "`n"
}
$others=Others
if($DryRun){Write-Output 'DRY RUN PASSED: package, DLL, installed files and receipt verified; no files written.';return}
$backupRoot=Join-Path (Split-Path $recordFile) 'backups'
$backup=Join-Path $backupRoot ((Get-Date -Format 'yyyyMMdd-HHmmss')+'-hoplite-complete')
if([IO.Path]::GetPathRoot($backup) -ine [IO.Path]::GetPathRoot($unit)){throw 'Backup and game must be on the same drive.'}
New-Item -ItemType Directory -Path $backup | Out-Null
$staged=Join-Path $backup 'new-Hoplite';$previous=Join-Path $backup 'previous-Hoplite'
Copy-Item -LiteralPath "$package/units/Hoplite" -Destination $staged -Recurse
Copy-Item -LiteralPath $dll -Destination (Join-Path $backup 'previous-ByzantinePreview.dll')
Copy-Item -LiteralPath $recordFile -Destination (Join-Path $backup 'previous-installed.json')
Copy-Item -LiteralPath "$package/receipt.json" -Destination (Join-Path $backup 'package-receipt.json')
$moved=$false
try {
    if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){throw 'Game started during staging.'}
    if((Sha $recordFile) -cne $recordHash -or (Others) -cne $others){throw 'Installed state changed during staging.'}
    foreach($f in $old.files){if((Sha (Join-Path $plugin $f.path)) -ine $f.sha256){throw 'Installed assets changed during staging.'}}
    $resolvedUnit=(Resolve-Path -LiteralPath $unit).Path
    if($resolvedUnit -ine [IO.Path]::GetFullPath((Join-Path $plugin 'units/Hoplite'))){throw 'Unexpected Hoplite target.'}
    Move-Item -LiteralPath $resolvedUnit -Destination $previous;$moved=$true
    Move-Item -LiteralPath $staged -Destination $unit
    Copy-Item -LiteralPath "$package/ByzantinePreview.dll" -Destination $dll -Force
    foreach($f in $receipt.assets.PSObject.Properties){if((Sha (Join-Path $unit $f.Name)) -ine $f.Value){throw 'Installed Hoplite hash differs.'}}
    if((Sha $dll) -ine $receipt.dll_sha256 -or (Others) -cne $others){throw 'Installed runtime or unrelated files differ.'}
    $old.files=@($old.files | Where-Object {$_.path -ine 'ByzantinePreview.dll' -and -not $_.path.StartsWith('units\Hoplite\',[StringComparison]::OrdinalIgnoreCase)})
    foreach($f in @(Get-Item -LiteralPath $dll)+(Get-ChildItem -LiteralPath $unit -File -Recurse)){
        $old.files+=@{path=$f.FullName.Substring($plugin.Length+1);sha256=(Sha $f.FullName);bytes=$f.Length}
    }
    $detail=@{schema='hoplite_complete_install/1';installedAt=(Get-Date -Format o);game=$game;backup=$backup;record=$recordFile;packageReceiptSha256=(Sha "$package/receipt.json");dllSha256=(Sha $dll);appearances=14;frames=29540;otherFilesUnchanged=$true;gameLaunched=$false;ladderMode='Existing config retained; Off remains default pending angled ladder QA.'}
    $old | Add-Member -NotePropertyName hopliteCompleteInstall -NotePropertyValue $detail -Force
    $utf8=[Text.UTF8Encoding]::new($false)
    [IO.File]::WriteAllText($recordFile,($old | ConvertTo-Json -Depth 20),$utf8)
    $detail.installedReceiptSha256=Sha $recordFile
    [IO.File]::WriteAllText((Join-Path $backup 'install.json'),($detail | ConvertTo-Json -Depth 10),$utf8)
    Write-Output "INSTALLED: all fourteen Hoplite appearances. Receipt and rollback backup: $backup"
} catch {
    $failure=$_.Exception.Message
    if($moved){
        if(Test-Path -LiteralPath $unit){Move-Item -LiteralPath $unit -Destination (Join-Path $backup 'failed-Hoplite')}
        Move-Item -LiteralPath $previous -Destination $unit
        Copy-Item -LiteralPath (Join-Path $backup 'previous-ByzantinePreview.dll') -Destination $dll -Force
        Copy-Item -LiteralPath (Join-Path $backup 'previous-installed.json') -Destination $recordFile -Force
    }
    throw "Hoplite install failed; previous files restored: $failure"
}
