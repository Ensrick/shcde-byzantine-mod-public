$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$taskSnapshot=Join-Path $PSScriptRoot 'out/snapshot'
$taskGame='C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition'
& dotnet build "$taskSnapshot/runtime/hoplite-balance/ByzantineHopliteBalance.csproj" -c Release *> "$PSScriptRoot/build.log"
if($LASTEXITCODE){Get-Content "$PSScriptRoot/build.log" -Tail 12;throw 'Movement build failed'}
& dotnet run --project "$taskSnapshot/runtime/hoplite-balance/checks/Checks.csproj" -c Release -- $taskGame *> "$PSScriptRoot/movement_checks.log"
if($LASTEXITCODE){Get-Content "$PSScriptRoot/movement_checks.log" -Tail 12;throw 'Movement checks failed'}
function TaskJunction($path,$target){
 if(-not(Test-Path -LiteralPath $path)){New-Item -ItemType Junction -Path $path -Target $target | Out-Null}
 else{ $taskLink=Get-Item -LiteralPath $path;if($taskLink.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath([string]$taskLink.Target) -ine [IO.Path]::GetFullPath($target)){throw 'Unexpected junction'} }
}
$taskPreview=Join-Path $taskSnapshot 'runtime/preview'
New-Item -ItemType Directory -Force -Path "$taskPreview/out/units" | Out-Null
TaskJunction "$taskSnapshot/art" "$taskRepo/art"
TaskJunction "$taskPreview/out/audio" "$taskRepo/runtime/preview/out/audio"
foreach($taskUnit in Get-ChildItem "$taskRepo/runtime/preview/out/units" -Directory){
 if($taskUnit.Name -ne 'Hoplite'){TaskJunction "$taskPreview/out/units/$($taskUnit.Name)" $taskUnit.FullName}
}
TaskJunction "$taskPreview/out/units/Hoplite" "$PSScriptRoot/out/staged/units/Hoplite"
& dotnet run --project "$taskPreview/checks/PreviewChecks.csproj" -c Release -- $taskGame $taskPreview *> "$PSScriptRoot/art_checks.log"
if($LASTEXITCODE){Get-Content "$PSScriptRoot/art_checks.log" -Tail 12;throw 'Complete art checks failed'}
$taskDll="$taskSnapshot/runtime/hoplite-balance/bin/Release/net481/ByzantineHopliteBalance.dll"
$taskResult=[ordered]@{status='ALL CHECKS PASSED';candidateDllSha256=(Get-FileHash $taskDll).Hash;sourceProofSha256=(Get-FileHash "$PSScriptRoot/source_proof.json").Hash;artReceiptSha256=(Get-FileHash "$PSScriptRoot/art_receipt.json").Hash;movementLogSha256=(Get-FileHash "$PSScriptRoot/movement_checks.log").Hash;artLogSha256=(Get-FileHash "$PSScriptRoot/art_checks.log").Hash;liveRaceVerified=$false;gameLaunched=$false}
[IO.File]::WriteAllText("$PSScriptRoot/validation.json",($taskResult|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
Get-Content "$PSScriptRoot/movement_checks.log" -Tail 3
Get-Content "$PSScriptRoot/art_checks.log" -Tail 1
