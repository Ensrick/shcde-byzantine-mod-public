"""Reuse the verified art-only installer, with the death atlas scope and receipt."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;HOP=HERE.parent
code=(HOP/'ladder_no_shadow_r5/install.ps1').read_text()
code=code.replace('shadow-free climbing pages','approved death atlases')
code=code.replace('hoplite_ladder_no_shadow_r5_export/1','hoplite_deaths_export/1').replace('$export.frames_checked -ne 1344','$export.frames_checked -ne 5376')
code=code.replace('body_pikeman_ladder','body_pikeman').replace('ladder/inventory','death/inventory')
code=code.replace('Outside ladder scope','Outside death scope')
code=code.replace('(manifest\\.json|page\\d+(_m)?\\.png)','(manifest\\.json|frames\\.tsv|page\\d+(_m)?\\.png)')
code=code.replace('hoplite-ladder-no-shadow-r5','hoplite-deaths-ragdoll-r1').replace('hoplite_ladder_no_shadow_r5_install/1','hoplite_deaths_install/1')
code=code.replace("author='The ladder animation is good; they do not need a shadow while climbing';approvedMotionCommit='7ce88fd';baselineInstallCommit='fe5147f';appearances=14;uniqueFramesChecked=1344;installedFrames=1440;groundShadow=$false;allFrameTablesUnchanged=$true",
 "author='That will do, use that; blood pooling for both, then set in-game';approvedMeleeCommit='271e450';approvedRanged='R2';appearances=14;uniqueFramesChecked=5376;installedDeathSlots=8640;bloodPhase=24;bloodTeamColour=$false;bloodShadow=$false")
start=code.index("checks='All 1,344")
end=code.index('\n        liveNoShadowVerified=$false}',start)
code=code[:start]+"checks='5,376 unique Cycles death frames; 8,640 native death slots including default; every repacked crop read back; 9,716 unrelated variant sprite crops/pivots identical; complete package PNG/mask/inventory and PreviewChecks passed.'"+code[end:]
code=code.replace('liveNoShadowVerified','liveDeathsVerified').replace('hopliteLadderNoShadowR5','hopliteDeathsRagdollR1')
# Stop before writing if any frozen source, check record or candidate drifted.
needle="$changes=@($export.changed)"
guard="""$frozen=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inputs.json') -Raw | ConvertFrom-Json
if((Get-Sha (Join-Path $PSScriptRoot 'inputs.json')) -ine $export.inputs_sha256 -or
   (Get-Sha (Join-Path $PSScriptRoot 'decoded_checks.json')) -ine $export.decoded_checks_sha256 -or
   (Get-Sha (Join-Path $PSScriptRoot 'frame_checks.json')) -ine $export.frame_checks_sha256 -or
   $validation.hopliteAssetsSha256 -ine (Get-Sha (Join-Path $candidate 'assets.sha256'))){throw 'Validation receipt drift.'}
foreach($p in $frozen.inputs.PSObject.Properties){if((Get-Sha (Join-Path $repo $p.Name)) -ine $p.Value){throw "Frozen source drift: $($p.Name)"}}
foreach($p in $frozen.patterns.PSObject.Properties){if((Get-Sha (Join-Path $repo $p.Value.scene)) -ine $p.Value.sha256){throw 'Frozen scene drift.'}}
"""
code=code.replace(needle,guard+needle)
# Smaller deaths fit one atlas page; retain backups of the obsolete second page.
# The package has no new asset paths. Only recorded, scope-checked old pages may be removed.
code=code.replace("$changes=@($export.changed)","""foreach($p in $export.after.PSObject.Properties){if(-not $export.before.PSObject.Properties[$p.Name]){throw 'Unexpected new asset path.'}}
$changes=@($export.changed)""")
code=code.replace("""Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $unit $rel) -Force
        Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $repoUnit $rel) -Force""","""if($export.after.PSObject.Properties[$rel]){
            Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $unit $rel) -Force
            Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination (Join-Path $repoUnit $rel) -Force
        }else{
            if($rel -notmatch '^(variants/[a-z_]+/)?body_pikeman/page[1-9]\\d*(_m)?\\.png$'){throw 'Unexpected removed file.'}
            foreach($rootPath in @($unit,$repoUnit)){
                $absolute=[IO.Path]::GetFullPath((Join-Path $rootPath $rel))
                if(-not $absolute.StartsWith([IO.Path]::GetFullPath($rootPath)+'\\',[StringComparison]::OrdinalIgnoreCase)){throw 'Unsafe removal path.'}
                Remove-Item -LiteralPath $absolute
            }
        }""")
code=code.replace("""$expected=$export.after.PSObject.Properties[$ownRel].Value""","""$prop=$export.after.PSObject.Properties[$ownRel]
            if(-not $prop){
                if((Test-Path -LiteralPath (Join-Path $unit $ownRel)) -or (Test-Path -LiteralPath (Join-Path $repoUnit $ownRel))){throw 'Obsolete page still present.'}
                continue
            }
            $expected=$prop.Value""")
needle='    foreach($f in $record.files){\n        $rel=$f.path.Replace'
code=code.replace(needle,"""    $record.files=@($record.files | Where-Object {
        $relative=$_.path.Replace('\\','/')
        -not $relative.StartsWith('units/Hoplite/') -or [bool]$export.after.PSObject.Properties[$relative.Substring('units/Hoplite/'.Length)]
    })
"""+needle)
code=code.replace('retainedPluginFiles=($record.files.Count-$changes.Count)', 'installedPluginFiles=$record.files.Count;removedUnusedPages=@($export.before.PSObject.Properties | Where-Object {-not $export.after.PSObject.Properties[$_.Name]}).Count')
(HERE/'install.ps1').write_text(code)
(HERE/'check_runtime.ps1').write_text((HOP/'ladder_no_shadow_r5/check_runtime.ps1').read_text().replace('& dotnet run --project','& dotnet run --no-restore --project'))
print('Death-only installer and runtime validation prepared')
