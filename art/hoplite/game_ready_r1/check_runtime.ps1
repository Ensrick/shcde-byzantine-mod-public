param([string]$RuntimeRoot='C:/Users/danjo/source/repos/shcde-byzantine-mod',[string]$GamePath='C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $RuntimeRoot).Path
$art=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$mirror=Join-Path $PSScriptRoot 'out/runtime_check_repository'
$preview=Join-Path $mirror 'runtime/preview'
New-Item -ItemType Directory -Force -Path "$preview/bin/Release/net481","$preview/out/units" | Out-Null
function Junction($Path,$Target) {
 if(Test-Path -LiteralPath $Path){
  $existing=Get-Item -LiteralPath $Path
  if($existing.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath($existing.Target) -ine [IO.Path]::GetFullPath($Target)){throw "Unexpected check mirror target: $Path"}
 }else{New-Item -ItemType Junction -Path $Path -Target $Target | Out-Null}
}
Junction "$mirror/art" $art
Junction "$preview/src" "$root/runtime/preview/src"
Junction "$preview/out/audio" "$root/runtime/preview/out/audio"
foreach($unit in Get-ChildItem -LiteralPath "$root/runtime/preview/out/units" -Directory){
 if($unit.Name -eq 'Hoplite'){continue}
 Junction "$preview/out/units/$($unit.Name)" $unit.FullName
}
Junction "$preview/out/units/Hoplite" (Join-Path $PSScriptRoot 'out/package/units/Hoplite')
Copy-Item -LiteralPath "$root/runtime/preview/info.json" -Destination "$preview/info.json" -Force
$dll="$root/runtime/preview/bin/Release/net481/ByzantinePreview.dll"
$build=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'runtime_build.json') -Raw | ConvertFrom-Json
if((Get-FileHash -LiteralPath $dll -Algorithm SHA256).Hash -ine $build.dll_sha256){throw 'Runtime differs from build snapshot.'}
Copy-Item -LiteralPath $dll -Destination "$preview/bin/Release/net481/ByzantinePreview.dll" -Force
$log=Join-Path $PSScriptRoot 'runtime_checks.log'
& dotnet run --project "$root/runtime/preview/checks/PreviewChecks.csproj" -c Release -- $GamePath $preview *> $log
if($LASTEXITCODE -ne 0){Get-Content -LiteralPath $log -Tail 20;throw 'Full-package runtime checks failed.'}
Get-Content -LiteralPath $log -Tail 4
