<# Install only the approved death atlases and their unit inventory. #>
[CmdletBinding()]param([switch]$DryRun)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$preview=Join-Path $repo 'runtime/preview'
. (Join-Path $preview 'common.ps1')
Assert-GameClosed
$paths=Get-PreviewPaths $DefaultGamePath
$record=Read-Record;$recordHash=Get-Sha $RecordPath
$export=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'receipt.json') -Raw | ConvertFrom-Json
if($export.schema -cne 'hoplite_deaths_export/1' -or $export.frames_checked -ne 5376){throw 'Unexpected export receipt.'}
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
$frozen=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inputs.json') -Raw | ConvertFrom-Json
if((Get-Sha (Join-Path $PSScriptRoot 'inputs.json')) -ine $export.inputs_sha256 -or
   (Get-Sha (Join-Path $PSScriptRoot 'decoded_checks.json')) -ine $export.decoded_checks_sha256 -or
   (Get-Sha (Join-Path $PSScriptRoot 'frame_checks.json')) -ine $export.frame_checks_sha256 -or
   $validation.hopliteAssetsSha256 -ine (Get-Sha (Join-Path $candidate 'assets.sha256'))){throw 'Validation receipt drift.'}
foreach($p in $frozen.inputs.PSObject.Properties){if((Get-Sha (Join-Path $repo $p.Name)) -ine $p.Value){throw "Frozen source drift: $($p.Name)"}}
foreach($p in $frozen.patterns.PSObject.Properties){if((Get-Sha (Join-Path $repo $p.Value.scene)) -ine $p.Value.sha256){throw 'Frozen scene drift.'}}
foreach($p in $export.after.PSObject.Properties){if(-not $export.before.PSObject.Properties[$p.Name]){throw 'Unexpected new asset path.'}}
$changes=@($export.changed)
foreach($rel in $changes){
    if($rel -ne 'assets.sha256' -and $rel -notmatch '^(variants/[a-z_]+/)?body_pikeman/(manifest\.json|frames\.tsv|page\d+(_m)?\.png)$'){throw "Outside death scope: $rel"}
}
$configHash=Get-Sha $paths.ConfigFile
$dllHash=Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')
$others=Get-OthersFingerprint $paths
if($DryRun){Write-Output "DRY RUN PASSED: $($changes.Count) death/inventory files; art-only update.";return}
$backup=New-BackupFolder 'hoplite-deaths-ragdoll-r1'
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
        if($export.after.PSObject.Properties[$rel]){
            Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $unit $rel) -Force
            Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $repoUnit $rel) -Force
        }else{
            if($rel -notmatch '^(variants/[a-z_]+/)?body_pikeman/page[1-9]\d*(_m)?\.png$'){throw 'Unexpected removed file.'}
            foreach($rootPath in @($unit,$repoUnit)){
                $absolute=[IO.Path]::GetFullPath((Join-Path $rootPath $rel))
                if(-not $absolute.StartsWith([IO.Path]::GetFullPath($rootPath)+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Unsafe removal path.'}
                Remove-Item -LiteralPath $absolute
            }
        }
    }
    foreach($f in $record.files){
        $expected=$f.sha256
        $relative=$f.path.Replace('\','/')
        if($relative.StartsWith('units/Hoplite/')){
            $ownRel=$relative.Substring('units/Hoplite/'.Length)
            $prop=$export.after.PSObject.Properties[$ownRel]
            if(-not $prop){
                if((Test-Path -LiteralPath (Join-Path $unit $ownRel)) -or (Test-Path -LiteralPath (Join-Path $repoUnit $ownRel))){throw 'Obsolete page still present.'}
                continue
            }
            $expected=$prop.Value
        }
        if((Get-Sha (Join-Path $paths.Target $f.path)) -ine $expected){throw "Post-install mismatch: $($f.path)"}
    }
    foreach($property in $export.after.PSObject.Properties){
        if((Get-Sha (Join-Path $repoUnit $property.Name)) -ine $property.Value){throw 'Repository mirror mismatch.'}
    }
    if((Get-Sha $paths.ConfigFile) -cne $configHash -or (Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')) -cne $dllHash -or
       @(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count){throw 'Unrelated config/plugin drift.'}
    $record.files=@($record.files | Where-Object {
        $relative=$_.path.Replace('\','/')
        -not $relative.StartsWith('units/Hoplite/') -or [bool]$export.after.PSObject.Properties[$relative.Substring('units/Hoplite/'.Length)]
    })
    foreach($f in $record.files){
        $rel=$f.path.Replace('\','/')
        if($rel.StartsWith('units/Hoplite/')){$f.sha256=$export.after.PSObject.Properties[$rel.Substring('units/Hoplite/'.Length)].Value;$f.bytes=(Get-Item -LiteralPath (Join-Path $paths.Target $f.path)).Length}
    }
    $receipt=[ordered]@{schema='hoplite_deaths_install/1';at=(Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz');backup=$backup
        author='That will do, use that; blood pooling for both, then set in-game';approvedMeleeCommit='271e450';approvedRanged='R2';appearances=14;uniqueFramesChecked=5376;installedDeathSlots=8640;bloodPhase=24;bloodTeamColour=$false;bloodShadow=$false
        changedFiles=$changes.Count;installedPluginFiles=$record.files.Count;removedUnusedPages=@($export.before.PSObject.Properties | Where-Object {-not $export.after.PSObject.Properties[$_.Name]}).Count;otherPluginConfigFilesVerified=$others.Count
        configSha256=$configHash;dllSha256=$dllHash;exportReceiptSha256=(Get-Sha (Join-Path $PSScriptRoot 'receipt.json'))
        artOnly=$true;configChanged=$false;audioChanged=$false;runtimeChanged=$false;gameLaunched=$false
        checks='5,376 unique Cycles death frames; 8,640 native death slots including default; every repacked crop read back; 9,716 unrelated variant sprite crops/pivots identical; complete package PNG/mask/inventory and PreviewChecks passed.'
        liveDeathsVerified=$false}
    $record.installedAt=$receipt.at
    $record | Add-Member -NotePropertyName hopliteDeathsRagdollR1 -NotePropertyValue $receipt -Force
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
