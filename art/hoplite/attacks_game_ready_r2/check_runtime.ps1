$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$mirror=Join-Path $PSScriptRoot 'out/runtime_snapshot'
$preview=Join-Path $mirror 'runtime/preview'
New-Item -ItemType Directory -Force -Path "$preview/out/units" | Out-Null
function Junction($Path,$Target){
 if(Test-Path -LiteralPath $Path){
  $existing=Get-Item -LiteralPath $Path
  if($existing.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath($existing.Target) -ine [IO.Path]::GetFullPath($Target)){throw "Unexpected check target: $Path"}
 }else{New-Item -ItemType Junction -Path $Path -Target $Target | Out-Null}
}
Junction "$mirror/art" "$root/art"
Junction "$preview/out/audio" "$root/runtime/preview/out/audio"
foreach($unit in Get-ChildItem -LiteralPath "$root/runtime/preview/out/units" -Directory){
 if($unit.Name -ne 'Hoplite'){Junction "$preview/out/units/$($unit.Name)" $unit.FullName}
}
Junction "$preview/out/units/Hoplite" (Join-Path $PSScriptRoot 'out/staged/units/Hoplite')
$game='C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition'
$installed=Join-Path $game 'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
$baselineHash=(Get-FileHash -LiteralPath $installed).Hash
$log=Join-Path $PSScriptRoot 'runtime_checks.log'
& dotnet run --project "$preview/checks/PreviewChecks.csproj" -c Release -- $game $preview *> $log
if($LASTEXITCODE -ne 0){Get-Content -LiteralPath $log -Tail 20;throw 'Complete candidate runtime/package checks failed.'}
if((Get-FileHash -LiteralPath $installed).Hash -cne $baselineHash){throw 'Installed runtime changed during checks.'}
$poses=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'pose_checks.json') -Raw | ConvertFrom-Json
if($poses.status -cne 'sampled export poses pass' -or @($poses.issues).Count){throw 'Export pose check failed.'}
$transitions=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'transition_checks.json') -Raw | ConvertFrom-Json
if($transitions.status -cne 'guard continuity pass' -or @($transitions.transitions).Count -ne 12){throw 'Guard continuity check failed.'}
foreach($p in $transitions.source_sha256.PSObject.Properties){if((Get-FileHash -LiteralPath (Join-Path "$PSScriptRoot/poses" $p.Name)).Hash -ine $p.Value){throw 'Guard continuity source drift.'}}
$proof=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'runtime_source_proof.json') -Raw | ConvertFrom-Json
if($proof.installed_dll_sha256 -cne $baselineHash -or $proof.protected_source_files_identical -ne 37){throw 'Installed-source proof mismatch.'}
foreach($p in $proof.candidate_sources.PSObject.Properties){if((Get-FileHash -LiteralPath (Join-Path "$preview/src" $p.Name)).Hash -ine $p.Value){throw 'Frozen runtime source drift.'}}
$utf8=[Text.UTF8Encoding]::new($false)
$runtimeCommit=(& git -C $root log -1 --format=%H -- runtime/preview/src/HopliteAttackSequence.cs runtime/preview/src/HoplitePlacement.cs runtime/preview/src/HopliteAppearanceArt.cs runtime/preview/src/SpriteSwap.cs).Trim()
if($LASTEXITCODE -ne 0 -or $runtimeCommit -notmatch '^[0-9a-f]{40}$'){throw 'Cannot identify runtime source commit.'}
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'runtime_validation.json'),(@{
 runtimeCommit=$runtimeCommit
 dllSha256=(Get-FileHash -LiteralPath "$preview/bin/Release/net481/ByzantinePreview.dll").Hash
 baselineDllSha256=$baselineHash;hopliteAssetsSha256=(Get-FileHash -LiteralPath "$preview/out/units/Hoplite/assets.sha256").Hash
 checks='ALL CHECKS PASSED';logSha256=(Get-FileHash -LiteralPath $log).Hash
 sourceProofSha256=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'runtime_source_proof.json')).Hash
 poseChecksSha256=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'pose_checks.json')).Hash
 transitionChecksSha256=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'transition_checks.json')).Hash
} | ConvertTo-Json),$utf8)
Get-Content -LiteralPath $log -Tail 3
