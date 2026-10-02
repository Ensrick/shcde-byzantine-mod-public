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
(HERE/'install.ps1').write_text(code)
(HERE/'check_runtime.ps1').write_bytes((HOP/'ladder_no_shadow_r5/check_runtime.ps1').read_bytes())
print('Death-only installer and runtime validation prepared')
