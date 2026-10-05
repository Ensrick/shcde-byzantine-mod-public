[CmdletBinding()]
param(
    [string]$GamePath='C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [string]$ArtPath='D:\CodexArtScratch\hospitaller-game-test-r1\pack',
    [Parameter(Mandatory=$true)][string]$VoicePath,
    [switch]$DryRun
)
$ErrorActionPreference='Stop'
$GamePath=[IO.Path]::GetFullPath($GamePath).TrimEnd('\')
$plugins=Join-Path $GamePath 'BepInEx\plugins'
$target=Join-Path $plugins 'HospitallerTest'
$repo=(git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if($LASTEXITCODE) { throw 'Source repository unavailable.' }
$scope='runtime/hospitaller-test'
$dirty=git -C $repo status --porcelain -- $scope ':!runtime/hospitaller-test/installed.json'
if($dirty) { throw 'Commit the isolated Hospitaller source before installing; other work is not affected.' }
$sourceCommit=(git -C $repo rev-parse HEAD).Trim()
$buildRoot=Join-Path 'D:\CodexArtScratch\hospitaller-test-builds' ([guid]::NewGuid().ToString('N'))
$receiptPath=Join-Path $PSScriptRoot 'installed.json'
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Assert-Closed {
    if (Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) {
        throw 'Close Stronghold Crusader Definitive Edition before installing; no process was stopped.'
    }
}
function Assert-Hash([string]$path,[string]$hash) {
    if(-not (Test-Path -LiteralPath $path -PathType Leaf) -or (Sha $path) -cne $hash) { throw "Hash mismatch: $path" }
}
Assert-Closed
$native=Join-Path $GamePath 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'
Assert-Hash $native 'fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
if(-not (Test-Path -LiteralPath (Join-Path $plugins '000shcdese\SHCDESE.dll'))) { throw 'Installed Script Extender missing.' }
[void](New-Item -ItemType Directory -Path $buildRoot -Force)
$archive=Join-Path $buildRoot 'source.zip'
git -C $repo archive --format=zip --output=$archive $sourceCommit $scope
if($LASTEXITCODE) { throw 'Committed source export failed.' }
Expand-Archive -LiteralPath $archive -DestinationPath $buildRoot
$sourceRoot=Join-Path $buildRoot $scope
dotnet build (Join-Path $sourceRoot 'HospitallerTest.csproj') -c Release "-p:GameDir=$GamePath" "-p:PathMap=$buildRoot=/_/"
if($LASTEXITCODE) { throw 'Committed isolated runtime build failed.' }
$dll=Join-Path $sourceRoot 'bin\Release\net481\HospitallerTest.dll'
$export=Get-Content -LiteralPath 'D:\CodexArtScratch\hospitaller-game-test-r1\export-receipt.json' -Raw | ConvertFrom-Json
$visual=Get-Content -LiteralPath 'D:\CodexArtScratch\hospitaller-game-test-r1\visual-review.json' -Raw | ConvertFrom-Json
if(-not $visual.reviewComplete -or $visual.atlasSha -cne $export.atlas_sha256) { throw 'Visual review missing or belongs to a different atlas.' }
$verification=Get-Content -LiteralPath 'D:\CodexArtScratch\hospitaller-game-test-r1\verification.json' -Raw | ConvertFrom-Json
if($verification.atlas_sha256 -cne $export.atlas_sha256 -or $verification.frames -ne 7760 -or
    -not $verification.rgba_roundtrip_exact -or -not $verification.mask_roundtrip_exact -or
    -not $verification.all_pivots_exact -or -not $verification.all_cutaway_rows_exact) {
    throw 'Atlas round-trip, pivot or cutaway verification missing or stale.'
}
Assert-Hash (Join-Path $ArtPath 'atlas.json') $export.atlas_sha256
$atlas=Get-Content -LiteralPath (Join-Path $ArtPath 'atlas.json') -Raw | ConvertFrom-Json
if($atlas.schema -ne 1 -or @($atlas.clips).Count -ne 14 -or $export.frames -ne 7760) { throw 'Incomplete fourteen-action export.' }
$plan=[Collections.Generic.List[object]]::new()
$plan.Add([pscustomobject]@{source=$dll;path='HospitallerTest.dll';sha256=(Sha $dll)})
$info=Join-Path $sourceRoot 'info.json'
$version=(Get-Content -LiteralPath $info -Raw | ConvertFrom-Json).Version
$plan.Add([pscustomobject]@{source=$info;path='info.json';sha256=(Sha $info)})
$plan.Add([pscustomobject]@{source=(Join-Path $ArtPath 'atlas.json');path='art\atlas.json';sha256=$export.atlas_sha256})
foreach($page in $atlas.pages) {
    foreach($pair in @(@($page.image,$page.imageSha),@($page.mask,$page.maskSha))) {
        $name=[string]$pair[0]; $hash=[string]$pair[1]
        if([IO.Path]::GetFileName($name) -cne $name) { throw 'Unsafe atlas page name.' }
        $source=Join-Path $ArtPath $name; Assert-Hash $source $hash
        $plan.Add([pscustomobject]@{source=$source;path=('art\'+$name);sha256=$hash})
    }
}
foreach($name in @('menu_hospitaller.png','tab_1.png','tab_2.png','tab_3.png','tab_4.png')) {
    $source=Join-Path $ArtPath $name
    $plan.Add([pscustomobject]@{source=$source;path=('art\'+$name);sha256=(Sha $source)})
}
foreach($clip in $atlas.clips) {
    if(@($clip.cells).Count -ne [int]$clip.count*8) { throw "Incomplete directions: $($clip.key)" }
}
$voiceManifest=Join-Path $VoicePath 'voices.json'
$voice=Get-Content -LiteralPath $voiceManifest -Raw | ConvertFrom-Json
$required=@('Knight_Recruit1.wav','Knight_s1.wav','Knight_s2.wav','Knight_s3.wav','Knight_s4.wav','Knight_s5.wav','Knight_s6.wav',
    'Knight_Foot_m1.wav','Knight_Foot_m2.wav','Knight_Foot_m3.wav','Knight_Foot_m4.wav','Knight_Foot_m5.wav',
    'Knight_Foot_ATKW2.wav','Knight_Foot_ATKW3.wav','Knight_Foot_ATKW4.wav','Knight_Moat1.wav','Knight_Disband1.wav')
if($voice.schema -ne 1 -or $voice.mountedIncluded -ne $false -or @($voice.clips).Count -ne 17 -or
    @($voice.clips.name | Select-Object -Unique).Count -ne 17 -or
    @(Compare-Object ($required | Sort-Object) ($voice.clips.name | Sort-Object) -CaseSensitive).Count) { throw 'Not the closed foot-only voice set.' }
$plan.Add([pscustomobject]@{source=$voiceManifest;path='voices\voices.json';sha256=(Sha $voiceManifest)})
foreach($clip in $voice.clips) {
    $source=Join-Path $VoicePath $clip.name; Assert-Hash $source $clip.sha256
    $plan.Add([pscustomobject]@{source=$source;path=('voices\'+$clip.name);sha256=$clip.sha256})
}
dotnet build (Join-Path $sourceRoot 'tests\PolicyTests.csproj') -c Release --framework net481
if($LASTEXITCODE) { throw 'Committed offline tests failed to build.' }
& (Join-Path $sourceRoot 'tests\bin\Release\net481\PolicyTests.exe') (Join-Path $ArtPath 'atlas.json') $voiceManifest
if($LASTEXITCODE) { throw 'Actual atlas or voice set failed offline validation.' }
# Only this named plug-in directory can be replaced; all other installed DLLs are read-only witnesses.
$protected=@(Get-ChildItem -LiteralPath $plugins -Recurse -File -Filter '*.dll' | Where-Object {
    -not $_.FullName.StartsWith($target+'\',[StringComparison]::OrdinalIgnoreCase)
} | ForEach-Object { [pscustomobject]@{path=$_.FullName;sha256=(Sha $_.FullName)} })
if(Test-Path -LiteralPath $target) {
    if(-not (Test-Path -LiteralPath $receiptPath)) { throw 'Existing test folder has no ownership receipt; refusing to replace it.' }
    $old=Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
    if($old.target -ine $target) { throw 'Previous receipt target mismatch.' }
    foreach($file in $old.files) { Assert-Hash (Join-Path $target $file.path) $file.sha256 }
    if(@(Get-ChildItem -LiteralPath $target -Recurse -File).Count -ne @($old.files).Count) { throw 'Unreceipted files in test folder.' }
}
if($DryRun) { Write-Output "DRY RUN: committed $sourceCommit; $($plan.Count) files, 7760 frames, fourteen clips, seventeen foot voice recordings. Existing plug-ins unchanged. Game not launched."; return }
$stage=Join-Path $plugins ('HospitallerTest.stage-'+[guid]::NewGuid().ToString('N'))
if(-not [IO.Path]::GetFullPath($stage).StartsWith($plugins+'\HospitallerTest.stage-',[StringComparison]::OrdinalIgnoreCase)) { throw 'Stage outside owned plug-in scope.' }
$backup=$null
try {
    [void](New-Item -ItemType Directory -Path $stage)
    foreach($file in $plan) {
        $destination=Join-Path $stage $file.path
        [void](New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force)
        Copy-Item -LiteralPath $file.source -Destination $destination
        Assert-Hash $destination $file.sha256
    }
    Assert-Closed
    if(Test-Path -LiteralPath $target) {
        $backup=Join-Path 'D:\CodexArtScratch\hospitaller-test-backups' ([guid]::NewGuid().ToString('N'))
        [void](New-Item -ItemType Directory -Path (Split-Path $backup -Parent) -Force)
        if([IO.Path]::GetFullPath($target) -ine (Join-Path $plugins 'HospitallerTest')) { throw 'Replacement outside exact test scope.' }
        Move-Item -LiteralPath $target -Destination $backup
    }
    Move-Item -LiteralPath $stage -Destination $target
    foreach($file in $plan) { Assert-Hash (Join-Path $target $file.path) $file.sha256 }
    $externalChanges=@($protected | Where-Object {
        -not (Test-Path -LiteralPath $_.path) -or (Sha $_.path) -cne $_.sha256
    })
    if($externalChanges.Count) { Write-Warning 'Other installed DLLs changed concurrently; this installer wrote only the HospitallerTest folder. See receipt.' }
    $receipt=[ordered]@{schema=1;version=$version;sourceCommit=$sourceCommit;buildExport=$buildRoot;installed=(Get-Date).ToString('o');target=$target;backup=$backup;
        stats='2x exact spawned Swordsman HP and outgoing melee damage; native movement/cadence/armour';
        frames=7760;actions=14;gameLaunched=$false;liveAcceptance='pending author';atlasSha=$export.atlas_sha256;
        footVoiceRecordings=17;mountedVoicesInstalled=$false;voiceManifestSha=(Sha $voiceManifest);
        files=@($plan|ForEach-Object { [ordered]@{path=$_.path;sha256=$_.sha256} });protectedDlls=$protected;concurrentExternalChanges=$externalChanges}
    $receipt | ConvertTo-Json -Depth 9 | Set-Content -LiteralPath $receiptPath -Encoding utf8
    Write-Output "INSTALLED HospitallerTest ${version}: $($plan.Count) hashed files, 7760 frames, fourteen clips, seventeen foot voice recordings; mounted excluded. Game not launched."
} catch {
    # Preserve the failed package for inspection instead of recursively deleting anything.
    if(Test-Path -LiteralPath $stage) {
        $failed=Join-Path 'D:\CodexArtScratch\hospitaller-test-backups' ('failed-'+[guid]::NewGuid().ToString('N'))
        [void](New-Item -ItemType Directory -Path (Split-Path $failed -Parent) -Force)
        if([IO.Path]::GetFullPath($stage).StartsWith($plugins+'\HospitallerTest.stage-',[StringComparison]::OrdinalIgnoreCase)) {
            Move-Item -LiteralPath $stage -Destination $failed
        }
    }
    if($backup -and (Test-Path -LiteralPath $backup) -and -not (Test-Path -LiteralPath $target)) {
        Move-Item -LiteralPath $backup -Destination $target
    }
    throw
}
