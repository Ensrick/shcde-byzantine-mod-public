<# Updates only the tested runtime DLL and spear bank, preserving every atlas/config/voice file. #>
[CmdletBinding()]
param([string]$GamePath,[string]$DllPath,[string]$AudioPath,[switch]$DryRun)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
if(-not $DllPath){$DllPath=Join-Path $PSScriptRoot 'bin/Release/net481/ByzantinePreview.dll'}
if(-not $AudioPath){$AudioPath=Join-Path $PSScriptRoot 'out/audio/SpearImpacts.dat'}
Assert-GameClosed
$paths=Get-PreviewPaths $GamePath
$record=Read-Record
if(-not $record.installed -or $record.schema -cne 'byzantine_preview_installed/1' -or
    [IO.Path]::GetFullPath($record.game).TrimEnd('\') -cne $paths.Game){throw 'Installation receipt/game mismatch.'}
$recordHash=Get-Sha $RecordPath
$replace=@{'ByzantinePreview.dll'=[IO.Path]::GetFullPath($DllPath);'SpearAudio\SpearImpacts.dat'=[IO.Path]::GetFullPath($AudioPath)}
$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach($file in $record.files){
    if([IO.Path]::IsPathRooted($file.path) -or $file.path -match '(^|[\\/])\.\.([\\/]|$)' -or -not $seen.Add($file.path)){throw 'Invalid receipt path.'}
    $target=Join-Path $paths.Target $file.path
    if((Get-Sha $target) -cne $file.sha256 -or (Get-Item -LiteralPath $target).Length -ne $file.bytes){throw "Installed file drift: $($file.path)"}
}
$actual=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force)
if($actual.Count -ne $seen.Count){throw 'Unrecorded/missing installed files.'}
foreach($file in $actual){if(-not $seen.Contains($file.FullName.Substring($paths.Target.Length+1))){throw 'Unrecorded installed file.'}}
$new=@{}
foreach($name in $replace.Keys){
    if(-not $seen.Contains($name) -or $replace[$name].StartsWith($paths.Target+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid replacement source/target.'}
    $new[$name]=@{sha256=(Get-Sha $replace[$name]);bytes=(Get-Item -LiteralPath $replace[$name]).Length}
}
$reader=[IO.BinaryReader]::new([IO.File]::OpenRead($replace['SpearAudio\SpearImpacts.dat']))
try{if([Text.Encoding]::ASCII.GetString($reader.ReadBytes(8)) -cne 'SPRSFX01' -or $reader.ReadInt32() -ne 16){throw 'Expected tested sixteen-hit bank.'}}
finally{$reader.Dispose()}
$configHash=Get-Sha $paths.ConfigFile
Write-Host "Preflight passed: two replacements, $($seen.Count-2) retained files; config retained byte-for-byte."
if($DryRun){Write-Host 'Dry run: no files changed.';return}
Assert-GameClosed
if((Get-Sha $RecordPath) -cne $recordHash){throw 'Receipt changed during preflight.'}
$others=Get-OthersFingerprint $paths
$backup=New-BackupFolder 'hoplite-playback'
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
foreach($name in $replace.Keys){Copy-Item -LiteralPath (Join-Path $paths.Target $name) -Destination (Join-Path $backup ([IO.Path]::GetFileName($name)))}
$temp=Join-Path $PSScriptRoot 'installed.json.hoplite-playback.tmp'
$started=$false
try{
    if((Get-Sha $RecordPath) -cne $recordHash -or (Get-Sha $paths.ConfigFile) -cne $configHash){throw 'Receipt/config changed before update.'}
    $started=$true
    foreach($name in $replace.Keys){
        if((Get-Sha $replace[$name]) -cne $new[$name].sha256){throw 'Candidate changed after checks.'}
        Copy-Item -LiteralPath $replace[$name] -Destination (Join-Path $paths.Target $name) -Force
    }
    foreach($file in $record.files){
        $expected=if($replace.ContainsKey($file.path)){$new[$file.path].sha256}else{$file.sha256}
        if((Get-Sha (Join-Path $paths.Target $file.path)) -cne $expected){throw "Post-install mismatch: $($file.path)"}
    }
    if((Get-Sha $paths.ConfigFile) -cne $configHash -or @(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count){throw 'Config/other plugin changed.'}
    foreach($file in $record.files){if($replace.ContainsKey($file.path)){$file.sha256=$new[$file.path].sha256;$file.bytes=$new[$file.path].bytes}}
    $record.config.sha256=$configHash
    $record.installedAt=(Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    $record | Add-Member -NotePropertyName hoplitePlaybackInstall -NotePropertyValue ([ordered]@{
        at=$record.installedAt;backup=$backup;dllSha256=$new['ByzantinePreview.dll'].sha256
        audioSha256=$new['SpearAudio\SpearImpacts.dat'].sha256;audioClips=16
        checks='Release build, PreviewChecks, bounded PCM checks';spritesChanged=$false;configChanged=$false;gameLaunched=$false
    }) -Force
    Write-Json $temp $record
    Move-Item -LiteralPath $temp -Destination $RecordPath -Force
    Write-Json (Join-Path $backup 'backup.json') ([ordered]@{kind='hoplite-playback';priorReceiptSha256=$recordHash;installed=$record.hoplitePlaybackInstall})
    Write-Json (Join-Path $PSScriptRoot '../../art/hoplite/review/runtime_feedback_20261001/installation_r2.json') $record.hoplitePlaybackInstall
    Write-Host "Installed runtime and 16-hit spear bank. Rollback files: $backup. Game not started."
}
catch{
    if($started){foreach($name in $replace.Keys){Copy-Item -LiteralPath (Join-Path $backup ([IO.Path]::GetFileName($name))) -Destination (Join-Path $paths.Target $name) -Force};Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force}
    throw
}
finally{if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp}}
