<# Install only the approved private ladder tracks and their unit inventory. #>
[CmdletBinding()]param([switch]$DryRun)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$preview=Join-Path $repo 'runtime/preview'
. (Join-Path $preview 'common.ps1')
Assert-GameClosed
$paths=Get-PreviewPaths $DefaultGamePath
$record=Read-Record;$recordHash=Get-Sha $RecordPath
$export=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'receipt.json') -Raw | ConvertFrom-Json
if($export.schema -cne 'hoplite_ladder_r3_export/1' -or $export.unique_new_frames -ne 1344){throw 'Unexpected export receipt.'}
$validation=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'runtime_validation.json') -Raw | ConvertFrom-Json
if($validation.checks -cne 'ALL CHECKS PASSED' -or $validation.dllSha256 -cne (Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll'))){throw 'Runtime differs from validation.'}
$unit=Join-Path $paths.Target 'units/Hoplite'
$repoUnit=Join-Path $preview 'out/units/Hoplite'
$candidate=Join-Path $PSScriptRoot 'out/staged/units/Hoplite'
foreach($f in $record.files){
    if([IO.Path]::IsPathRooted($f.path) -or $f.path -match '(^|[\\/])\.\.([\\/]|$)'){throw 'Unsafe recorded path.'}
    $p=Join-Path $paths.Target $f.path
    if((Get-Sha $p) -ine $f.sha256 -or (Get-Item -LiteralPath $p).Length -ne $f.bytes){throw "Installed drift: $($f.path)"}
}
foreach($property in $export.before.PSObject.Properties){
    if((Get-Sha (Join-Path $unit $property.Name)) -ine $property.Value -or
       (Get-Sha (Join-Path $repoUnit $property.Name)) -ine $property.Value){throw 'Hoplite staging baseline drift.'}
}
foreach($property in $export.after.PSObject.Properties){
    if((Get-Sha (Join-Path $candidate $property.Name)) -ine $property.Value){throw 'Candidate drift.'}
}
$changes=@($export.changed)
foreach($rel in $changes){
    if($rel -ne 'assets.sha256' -and $rel -notmatch '^(variants/[a-z_]+/)?body_pikeman_ladder/(manifest\.json|frames\.tsv|page\d+(_m)?\.png)$'){throw "Outside ladder scope: $rel"}
}
$configHash=Get-Sha $paths.ConfigFile
$dllHash=Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')
$others=Get-OthersFingerprint $paths
if($DryRun){Write-Output "DRY RUN PASSED: $($changes.Count) ladder/inventory files; art-only update.";return}
$backup=New-BackupFolder 'hoplite-ladder-art-r3'
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
Copy-Item -LiteralPath $paths.ConfigFile -Destination (Join-Path $backup 'ByzantinePreview.cfg')
Copy-Item -LiteralPath (Join-Path $paths.Target 'ByzantinePreview.dll') -Destination (Join-Path $backup 'ByzantinePreview.dll')
foreach($rel in $changes){
    foreach($pair in @(@($unit,'game'),@($repoUnit,'repo'))){
        $saved=Join-Path (Join-Path $backup $pair[1]) $rel
        New-Item -ItemType Directory -Force -Path (Split-Path $saved) | Out-Null
        Copy-Item -LiteralPath (Join-Path $pair[0] $rel) -Destination $saved
    }
}
Assert-GameClosed
if((Get-Sha $RecordPath) -cne $recordHash){throw 'Receipt changed during preflight.'}
$started=$false
try{
    $started=$true
    foreach($rel in $changes){
        Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $unit $rel) -Force
        Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $repoUnit $rel) -Force
    }
    foreach($f in $record.files){
        $expected=$f.sha256
        $relative=$f.path.Replace('\','/')
        if($relative.StartsWith('units/Hoplite/')){
            $ownRel=$relative.Substring('units/Hoplite/'.Length)
            $expected=$export.after.PSObject.Properties[$ownRel].Value
        }
        if((Get-Sha (Join-Path $paths.Target $f.path)) -ine $expected){throw "Post-install mismatch: $($f.path)"}
    }
    foreach($property in $export.after.PSObject.Properties){
        if((Get-Sha (Join-Path $repoUnit $property.Name)) -ine $property.Value){throw 'Repository mirror mismatch.'}
    }
    if((Get-Sha $paths.ConfigFile) -cne $configHash -or (Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')) -cne $dllHash -or
       @(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count){throw 'Unrelated config/plugin drift.'}
    foreach($f in $record.files){
        $rel=$f.path.Replace('\','/')
        if($rel.StartsWith('units/Hoplite/')){$f.sha256=$export.after.PSObject.Properties[$rel.Substring('units/Hoplite/'.Length)].Value;$f.bytes=(Get-Item -LiteralPath (Join-Path $paths.Target $f.path)).Length}
    }
    $receipt=[ordered]@{schema='hoplite_ladder_art_r3_install/1';at=(Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz');backup=$backup
        author='That looks right, get it in-game';approvedReviewCommit='7ce88fd';appearances=14;newUniqueFrames=1344
        changedFiles=$changes.Count;retainedPluginFiles=($record.files.Count-$changes.Count);otherPluginConfigFilesVerified=$others.Count
        configSha256=$configHash;dllSha256=$dllHash;exportReceiptSha256=(Get-Sha (Join-Path $PSScriptRoot 'receipt.json'))
        artOnly=$true;configChanged=$false;audioChanged=$false;runtimeChanged=$false;gameLaunched=$false
        checks='Native rung offsets/ascent/descent all eight directions; complete 29,540-frame package decoded; slots/masks/hash/pixel round-trip/pivots verified; PreviewChecks passed.'
        liveAlignmentVerified=$false}
    $record.installedAt=$receipt.at
    $record | Add-Member -NotePropertyName hopliteLadderArtR3 -NotePropertyValue $receipt -Force
    Write-Json $RecordPath $record
    Write-Json (Join-Path $PSScriptRoot 'installation.json') $receipt
    Write-Json (Join-Path $backup 'installation.json') $receipt
    $receipt | ConvertTo-Json -Depth 8
}catch{
    if($started){
        foreach($rel in $changes){
            Copy-Item -LiteralPath (Join-Path (Join-Path $backup 'game') $rel) -Destination (Join-Path $unit $rel) -Force
            Copy-Item -LiteralPath (Join-Path (Join-Path $backup 'repo') $rel) -Destination (Join-Path $repoUnit $rel) -Force
        }
        Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    }
    throw
}
