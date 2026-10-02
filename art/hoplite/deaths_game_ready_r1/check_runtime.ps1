$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$mirror=Join-Path $PSScriptRoot 'out/runtime_check_repository'
$preview=Join-Path $mirror 'runtime/preview'
New-Item -ItemType Directory -Force -Path "$preview/bin/Release/net481","$preview/out/units" | Out-Null
function Junction($Path,$Target){
 if(Test-Path -LiteralPath $Path){
  $existing=Get-Item -LiteralPath $Path
  if($existing.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath($existing.Target) -ine [IO.Path]::GetFullPath($Target)){throw "Unexpected check target: $Path"}
 }else{New-Item -ItemType Junction -Path $Path -Target $Target | Out-Null}
}
Junction "$mirror/art" "$root/art"
Junction "$preview/src" "$root/runtime/preview/src"
Junction "$preview/out/audio" "$root/runtime/preview/out/audio"
foreach($unit in Get-ChildItem -LiteralPath "$root/runtime/preview/out/units" -Directory){
 if($unit.Name -ne 'Hoplite'){Junction "$preview/out/units/$($unit.Name)" $unit.FullName}
}
Junction "$preview/out/units/Hoplite" (Join-Path $PSScriptRoot 'out/staged/units/Hoplite')
Copy-Item -LiteralPath "$root/runtime/preview/info.json" -Destination "$preview/info.json" -Force
$game='C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition'
$dll=Join-Path $game 'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
$dllHash=(Get-FileHash -LiteralPath $dll).Hash
Copy-Item -LiteralPath $dll -Destination "$preview/bin/Release/net481/ByzantinePreview.dll" -Force
$log=Join-Path $PSScriptRoot 'runtime_checks.log'
& dotnet run --no-restore --project "$root/runtime/preview/checks/PreviewChecks.csproj" -c Release -- $game $preview *> $log
if($LASTEXITCODE -ne 0){Get-Content -LiteralPath $log -Tail 20;throw 'Full-package runtime checks failed.'}
if((Get-FileHash -LiteralPath $dll).Hash -cne $dllHash){throw 'Installed runtime changed during validation.'}
$utf8=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'runtime_validation.json'),(@{dllSha256=$dllHash;hopliteAssetsSha256=(Get-FileHash -LiteralPath "$preview/out/units/Hoplite/assets.sha256").Hash;checks='ALL CHECKS PASSED';logSha256=(Get-FileHash -LiteralPath $log).Hash} | ConvertTo-Json),$utf8)
Get-Content -LiteralPath $log -Tail 3
