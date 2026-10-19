<#
.SYNOPSIS
    Installs the Byzantine units plugin into the local game, or with -DryRun only shows what it would
    copy and where. Never starts the game.

.DESCRIPTION
    0. Takes the plugin's source from the commit, never from the working tree: a clean
       git archive of HEAD (runtime\units, runtime\shared and runtime\preview\src, which the checks
       scan) is unpacked into a new build folder under -WorkRoot, with the release build's
       Directory.Build.props (tools\release\build_release.ps1: no local paths, no debug
       information). Uncommitted files, such as another agent's work in progress, can never reach
       the game, and the installed build is always a commit the release agent can package. When
       this script already runs from such an export (the release build runs it that way), that
       folder is the source. The unit atlases are git-ignored build outputs, so they are read from
       the working tree's runtime\preview\out and verified against their manifests (step 2).
    1. Builds the plugin in Release from scratch (a warning fails) and the offline checks in checks\,
       then runs the checks on the source art under runtime\preview\out: catalog, saved identity
       format, Script Extender and game members, and every atlas's manifest and SHA-256.
    2. Plans the copy: the DLL, info.json, and for each unit whose atlas exists, the pages, masks,
       frames.tsv and manifest.json that the manifest lists, plus button.png. The atlas comes from
       runtime\preview\out\identity_units\<unit>\ when that holds it, else from
       runtime\preview\out\units\<unit>\ (the checks choose and verify it; the dry run names it).
       Every planned atlas file must match its manifest's SHA-256 at planning time. A unit without
       an atlas is reported and skipped; its editor button stays disabled in game. The Varangian
       voice pack (runtime\preview\out\audio\VarangianVoices.dat) is copied to the plugin folder when
       it is built, checked against the SHA-256 in its JSON; without it Varangians keep the Swordsman voice.
       The optional local ArmorOrders.dat likewise comes from the five fixed WAV downloads and is
       copied only when its manifest SHA-256 and clip count pass the offline checks.
       With -DryRun the script stops here. It prints the plan and each unit's block coverage and
       changes nothing in the game folder, in backups\ or in installed.json.
    3. Refuses while the game is running. Moves an earlier install (BepInEx\plugins\ByzantineUnits)
       into backups\<stamp>-install\ (nothing is deleted), copies the plan, checks every copy's
       SHA-256 and the file count, and runs the offline checks again on the installed folder. On any
       failure the new folder is moved aside and the earlier install is moved back.
    4. Checks that no other file under BepInEx\plugins or BepInEx\config changed, and records the
       install in installed.json. BepInEx writes BepInEx\config\ByzantineUnits.cfg itself at the
       first game start.
    Undo with rollback.ps1. Only run without -DryRun when the author has given the go for a deploy.

.PARAMETER GamePath
    The game folder. Default: the Steam install on C:.

.PARAMETER DryRun
    Build, check and print the plan only.

.PARAMETER ArtRoot
    Where the atlases are read from. Default: runtime\preview\out. Another root is for testing the
    plan with -DryRun.

.PARAMETER WorkRoot
    Where build folders are made (one per run, never deleted, a few MB each). Default:
    %TEMP%\shcde-byzantine-units-install.

.EXAMPLE
    pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\units\install.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [string]$GamePath,
    [switch]$DryRun,
    [string]$ArtRoot,
    [string]$WorkRoot
)
$ErrorActionPreference = 'Stop'
throw 'Retired PNG installer: this script cannot deploy native troop DDS. See runtime/preview/DDS_OWNING_BUILD.md for Preview compile-only work and runtime/troop-dds-20261012/release/README.md for authenticated transaction requirements. A complete owning-source producer/cohort remains pending; no build, dry-run plan or installation is supported here.'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$units = $PSScriptRoot # installed.json and backups\ stay here, next to rollback.ps1
$repo = Split-Path (Split-Path $units -Parent) -Parent
$artRoot = if ($ArtRoot) { [IO.Path]::GetFullPath($ArtRoot).TrimEnd('\') } else { Join-Path $repo 'runtime\preview\out' }
if (-not $DryRun -and $artRoot -ne (Join-Path $repo 'runtime\preview\out')) { throw '-ArtRoot is for dry runs only.' }

# 0. The build source: a clean export of HEAD, unless this script already runs from one -----------
$exportPaths = @('runtime/units', 'runtime/shared', 'runtime/preview/src', 'runtime/fire-siphoner-flame/FlamePlan.cs',
    'art/cataphract/lamellar/check_gold_atlases.py',
    'art/cataphract/lamellar/recolor_lamellar.py',
    'art/cataphract/lamellar/render_lamellar_masks.py',
    'art/cataphract/lamellar/material_mask.py')
$exportRoot = $null
$commit = $null
$liveChanges = @()
$top = Invoke-Native 'git' @('-C', $repo, 'rev-parse', '--show-toplevel')
if ($top.ExitCode -eq 0 -and [string]::Equals([IO.Path]::GetFullPath($top.Output.Trim()).TrimEnd('\'), $repo,
        [StringComparison]::OrdinalIgnoreCase)) {
    $head = Invoke-Native 'git' @('-C', $repo, 'rev-parse', '--verify', 'HEAD^{commit}')
    if ($head.ExitCode -ne 0) { throw "Could not read HEAD:`n$($head.Output)" }
    $commit = $head.Output.Trim()
    $status = Invoke-Native 'git' (@('-C', $repo, 'status', '--porcelain', '--') + $exportPaths + @(':!runtime/units/installed.json'))
    $liveChanges = @($status.Output -split "`r?`n" | Where-Object { $_ -and $_ -notlike 'warning:*' })
    if (-not $WorkRoot) { $WorkRoot = Join-Path ([IO.Path]::GetTempPath()) 'shcde-byzantine-units-install' }
    $run = Join-Path ([IO.Path]::GetFullPath($WorkRoot)) ($commit.Substring(0, 10) + '-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    if (Test-Path -LiteralPath $run) { throw "Build folder already exists: $run" }
    $exportRoot = Join-Path $run 'src'
    New-Item -ItemType Directory -Path $exportRoot -Force | Out-Null
    $tar = Join-Path $run 'export.tar'
    $archive = Invoke-Native 'git' (@('-C', $repo, 'archive', '--format=tar', '-o', $tar, $commit, '--') + $exportPaths)
    if ($archive.ExitCode -ne 0) { throw "git archive failed:`n$($archive.Output)" }
    $untar = Invoke-Native 'tar.exe' @('-xf', $tar, '-C', $exportRoot)
    if ($untar.ExitCode -ne 0) { throw "Could not unpack the export:`n$($untar.Output)" }
    [IO.File]::WriteAllText((Join-Path $exportRoot 'Directory.Build.props'), @'
<Project>
  <!-- Written by runtime/units/install.ps1 into its build export only, as tools/release/build_release.ps1
       does for a release: no local paths and no debug information in the DLL. -->
  <PropertyGroup>
    <PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap>
    <DebugType>none</DebugType>
    <DebugSymbols>false</DebugSymbols>
  </PropertyGroup>
</Project>
'@, $Utf8NoBom)
    $source = Join-Path $exportRoot 'runtime\units'
    Write-Host "Build source: commit $commit, a clean git archive of $($exportPaths -join ', ') in $run."
    if ($liveChanges.Count -gt 0) {
        Write-Host ("Uncommitted changes in the working tree are left out:`n  " + ($liveChanges -join "`n  "))
    }
}
else {
    # Already an export: tools\release\build_release.ps1 runs this script from its own git archive.
    $source = $units
    Write-Host "Build source: this folder ($units), which is not the repo's working tree."
}
# Paths in messages and the record: the commit's files as @<commit>:<path>, the repo's by path.
function Show-Path([string]$path) {
    if ($exportRoot -and $path.StartsWith($exportRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        return '@' + $commit.Substring(0, 10) + ':' + $path.Substring($exportRoot.Length + 1)
    }
    if ($path.StartsWith($repo + '\', [StringComparison]::OrdinalIgnoreCase)) { $path.Substring($repo.Length + 1) } else { $path }
}

if (-not $DryRun) { Assert-GameClosed }
$paths = Get-UnitsPaths $GamePath
$extenderInfo = Join-Path $paths.Plugins '000shcdese\info.json'
if (-not (Test-Path -LiteralPath $extenderInfo)) { throw "The Script Extender is not installed: $extenderInfo is missing." }
$extenderVersion = (Get-Content -LiteralPath $extenderInfo -Raw | ConvertFrom-Json).Version

# 1. Build from scratch and run the offline checks ------------------------------------------------
Write-Host 'Building the plugin (Release, warnings are errors)...'
$build = Invoke-Native 'dotnet' @('build', (Join-Path $source 'ByzantineUnits.csproj'), '-c', 'Release', '-nologo',
    '--no-incremental', "-p:GameDir=$($paths.Game)")
if ($build.ExitCode -ne 0) { throw "The plugin build failed:`n$($build.Output)" }
if ($build.Output -notmatch '(?m)^\s*0 Warning\(s\)') { throw "The plugin build reported warnings:`n$($build.Output)" }
Write-Host 'Building and running the offline checks...'
$checksBuild = Invoke-Native 'dotnet' @('build', (Join-Path $source 'checks\UnitsChecks.csproj'), '-c', 'Release', '-nologo', '--no-incremental')
if ($checksBuild.ExitCode -ne 0 -or $checksBuild.Output -notmatch '(?m)^\s*0 Warning\(s\)') {
    throw "The checks build failed or warned:`n$($checksBuild.Output)"
}
$checksDll = Join-Path $source 'checks\bin\Release\net9.0\UnitsChecks.dll'
function Invoke-Checks([string]$root, [string]$layout) {
    $result = Invoke-Native 'dotnet' @($checksDll, $paths.Game, $source, $root, $layout)
    if ($result.ExitCode -ne 0 -or $result.Output -notmatch 'ALL CHECKS PASSED') {
        throw "The offline checks failed ($layout art):`n$($result.Output)"
    }
    $result
}
$checks = Invoke-Checks $artRoot 'source'
$passed = ([regex]::Matches($checks.Output, '(?m)^PASS ')).Count

$info = Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw | ConvertFrom-Json
$pluginVersion = [regex]::Match($checks.Output, 'BepInPlugin\(ByzantineUnits, ([0-9.]+)\)').Groups[1].Value
if ($pluginVersion -ne $info.Version) { throw "Version mismatch: the plugin says '$pluginVersion', info.json says '$($info.Version)'." }

# 2. Plan the files, from the catalog lines the checks print ---------------------------------------
# Each ART line names the source the checks verified: identity_units\<unit> when it holds the atlas,
# else units\<unit> ('-' for none), the button picture's source, and any other source left unused.
$variants = @($checks.Output -split "`r?`n" | Where-Object { $_ -like "ART`t*" } | ForEach-Object {
    $f = $_ -split "`t"
    [pscustomobject]@{ Index = [int]$f[1]; Name = $f[2]; Folder = $f[3]; Source = $f[4]; File = $f[5]; Button = $f[6]; Unused = $f[7] }
})
$cover = @{}
foreach ($line in ($checks.Output -split "`r?`n" | Where-Object { $_ -like "COVER`t*" })) {
    $f = $line -split "`t"
    $cover[[int]$f[1]] = [pscustomobject]@{ Status = $f[3]; Frames = [int]$f[4]; InBetweens = [int]$f[5]; Slots = $f[6]; Blocks = $f[7] }
}
if ($variants.Count -ne 8 -or $cover.Count -ne 8) { throw "Expected 8 catalog lines from the checks, found $($variants.Count) and $($cover.Count)." }

$plan = New-Object System.Collections.Generic.List[object]
function Add-ToPlan([string]$source, [string]$relative, [string]$expected) {
    $sha = Get-Sha $source
    if ($expected -and $sha -ne $expected.ToUpperInvariant()) { throw "$source changed since the checks: it no longer matches its manifest." }
    $plan.Add([pscustomobject]@{ path = $relative; sha256 = $sha; bytes = (Get-Item -LiteralPath $source).Length; source = $source })
}
Add-ToPlan (Join-Path $source 'bin\Release\net481\ByzantineUnits.dll') 'ByzantineUnits.dll' $null
Add-ToPlan (Join-Path $source 'info.json') 'info.json' $null
foreach ($asset in @(Get-ChildItem -LiteralPath (Join-Path $source 'assets') -File -Filter '*.png' | Sort-Object Name)) {
    Add-ToPlan $asset.FullName "assets\$($asset.Name)" $null
}

$unitSummaries = @()
foreach ($v in ($variants | Sort-Object Index)) {
    $c = $cover[$v.Index]
    $installFolder = 'units\' + ($v.Folder -replace '/', '\')
    if ($c.Status -ne 'art' -or $v.Source -eq '-') {
        $folder = $v.Folder -replace '/', '\'
        $unitSummaries += [pscustomobject][ordered]@{ unit = $v.Name; installed = $false
            reason = ('no atlas in {0} or {1}' -f (Show-Path (Join-Path $artRoot "identity_units\$folder\$($v.File)")),
                (Show-Path (Join-Path $artRoot "units\$folder\$($v.File)"))) }
        continue
    }
    $sourceFolder = Join-Path $artRoot ($v.Source -replace '/', '\')
    $atlas = Join-Path $sourceFolder $v.File
    $manifest = Get-Content -LiteralPath (Join-Path $atlas 'manifest.json') -Raw | ConvertFrom-Json
    $first = $plan.Count
    foreach ($page in $manifest.pages) {
        Add-ToPlan (Join-Path $atlas $page.name) "$installFolder\$($v.File)\$($page.name)" $page.sha256
        Add-ToPlan (Join-Path $atlas $page.mask) "$installFolder\$($v.File)\$($page.mask)" $page.maskSha256
    }
    Add-ToPlan (Join-Path $atlas 'frames.tsv') "$installFolder\$($v.File)\frames.tsv" $manifest.framesSha256
    Add-ToPlan (Join-Path $atlas 'manifest.json') "$installFolder\$($v.File)\manifest.json" $null
    $buttonFrom = $null
    if ($v.Button -and $v.Button -ne '-') {
        $buttonFrom = Join-Path $artRoot ($v.Button -replace '/', '\')
        Add-ToPlan $buttonFrom "$installFolder\button.png" $null
    }
    $bytes = ($plan | Select-Object -Skip $first | Measure-Object -Property bytes -Sum).Sum
    $unitSummaries += [pscustomobject][ordered]@{
        unit = $v.Name; installed = $true; file = $v.File; frames = $c.Frames; inBetweens = $c.InBetweens
        slots = $c.Slots; blocks = $c.Blocks; teamColour = $manifest.teamColour
        from = (Show-Path $atlas); to = "BepInEx\plugins\ByzantineUnits\$installFolder\$($v.File)"
        button = $(if ($buttonFrom) { Show-Path $buttonFrom } else { $null })
        unusedSources = @($v.Unused -split ',' | Where-Object { $_ } | ForEach-Object { Show-Path (Join-Path $artRoot (($_ -replace '/', '\') + '\' + $v.File)) })
        files = $plan.Count - $first; megabytes = [math]::Round($bytes / 1MB, 1)
    }
}
$cat = @($variants | Where-Object { $_.Name -ceq 'Cataphract' }) | Select-Object -First 1
if ($cat -and $cover[$cat.Index].Status -eq 'art' -and $cat.Source -ne '-') {
    $catSource = Join-Path $artRoot ($cat.Source -replace '/', '\')
    $base = Join-Path $catSource 'body_knight'
    $baseManifest = Get-Content -LiteralPath (Join-Path $base 'manifest.json') -Raw | ConvertFrom-Json
    $coatRoot = Join-Path $catSource 'coats'
    if (Test-Path -LiteralPath $coatRoot) {
        foreach ($coat in @('Bay','Black','IronGrey','Chestnut')) {
            $atlas = Join-Path $coatRoot "$coat\body_knight"
            if (-not (Test-Path -LiteralPath $atlas)) { throw "Cataphract coat set is incomplete: $coat is missing." }
            $manifest = Get-Content -LiteralPath (Join-Path $atlas 'manifest.json') -Raw | ConvertFrom-Json
            if ($manifest.unit -cne 'Cataphract' -or $manifest.file -cne 'body_knight' -or
                $manifest.horseCoat.name -cne $coat -or
                [int]$manifest.frames -ne [int]$baseManifest.frames -or
                $manifest.framesSha256 -cne $baseManifest.framesSha256 -or
                @($manifest.pages).Count -ne @($baseManifest.pages).Count) {
                throw "Cataphract coat $coat differs from the exact base slot table."
            }
            for ($i = 0; $i -lt @($manifest.pages).Count; $i++) {
                $page = $manifest.pages[$i]
                $basePage = $baseManifest.pages[$i]
                if ([int]$page.width -ne [int]$basePage.width -or [int]$page.height -ne [int]$basePage.height -or
                    $page.maskSha256 -cne $basePage.maskSha256 -or $page.name -cne $basePage.name -or
                    $page.mask -cne $basePage.mask) { throw "Cataphract $coat page $i changed geometry or team mask." }
                Add-ToPlan (Join-Path $atlas $page.name) "units\Cataphract\coats\$coat\body_knight\$($page.name)" $page.sha256
                Add-ToPlan (Join-Path $atlas $page.mask) "units\Cataphract\coats\$coat\body_knight\$($page.mask)" $page.maskSha256
            }
            Add-ToPlan (Join-Path $atlas 'frames.tsv') "units\Cataphract\coats\$coat\body_knight\frames.tsv" $manifest.framesSha256
            Add-ToPlan (Join-Path $atlas 'manifest.json') "units\Cataphract\coats\$coat\body_knight\manifest.json" $null
        }
    }
    $goldRoot = Join-Path $catSource 'gold\coats'
    if (Test-Path -LiteralPath $goldRoot) {
        if (-not (Test-Path -LiteralPath $coatRoot)) { throw 'Cataphract gold art requires the four steel coat atlases.' }
        $recipeRoot = Split-Path (Split-Path $source -Parent) -Parent
        $goldChecker = Join-Path $recipeRoot 'art\cataphract\lamellar\check_gold_atlases.py'
        if (-not (Test-Path -LiteralPath $goldChecker)) { throw "Cataphract gold checker is missing: $goldChecker" }
        $goldCheck = Invoke-Native 'py' @('-3.13', $goldChecker, '--coats', $coatRoot, '--gold', $goldRoot)
        if ($goldCheck.ExitCode -ne 0 -or $goldCheck.Output -notmatch 'GOLD CATAPHRACT ATLAS CHECKS PASSED') {
            throw "Cataphract gold art failed pixel/alpha/source validation:`n$($goldCheck.Output)"
        }
        function Get-RecipeSha([string]$path) {
            [byte[]]$bytes = [IO.File]::ReadAllBytes($path)
            $normal = [IO.MemoryStream]::new($bytes.Length)
            try {
                for ($i = 0; $i -lt $bytes.Length; $i++) {
                    if ($bytes[$i] -eq 13 -and $i + 1 -lt $bytes.Length -and $bytes[$i + 1] -eq 10) { continue }
                    $normal.WriteByte($bytes[$i])
                }
                $sha = [Security.Cryptography.SHA256]::Create()
                try { return ([BitConverter]::ToString($sha.ComputeHash($normal.ToArray()))).Replace('-', '') }
                finally { $sha.Dispose() }
            }
            finally { $normal.Dispose() }
        }
        $goldRecipes = @(
            [pscustomobject]@{ Field = 'materialIdPass'; Path = 'art/cataphract/lamellar/material_mask.py' },
            [pscustomobject]@{ Field = 'maskRenderer'; Path = 'art/cataphract/lamellar/render_lamellar_masks.py' },
            [pscustomobject]@{ Field = 'compositor'; Path = 'art/cataphract/lamellar/recolor_lamellar.py' }
        )
        foreach ($coat in @('Bay','Black','IronGrey','Chestnut')) {
            $atlas = Join-Path $goldRoot "$coat\body_knight"
            if (-not (Test-Path -LiteralPath $atlas)) { throw "Cataphract gold set is incomplete: $coat is missing." }
            $manifest = Get-Content -LiteralPath (Join-Path $atlas 'manifest.json') -Raw | ConvertFrom-Json
            $steelManifest = Join-Path $coatRoot "$coat\body_knight\manifest.json"
            if ($manifest.unit -cne 'Cataphract' -or $manifest.file -cne 'body_knight' -or
                $manifest.horseCoat.name -cne $coat -or
                $manifest.lamellar.finish -cne 'gold' -or
                $manifest.lamellar.sourceAtlasSha256 -cne (Get-Sha $steelManifest) -or
                [int]$manifest.lamellar.changedRgbPixels -le 10000 -or
                [int]$manifest.frames -ne [int]$baseManifest.frames -or
                $manifest.framesSha256 -cne $baseManifest.framesSha256 -or
                @($manifest.pages).Count -ne @($baseManifest.pages).Count) {
                throw "Cataphract gold $coat differs from the exact base slot table."
            }
            foreach ($recipe in $goldRecipes) {
                $field = $recipe.Field
                $hashField = $field + 'Sha256'
                $script = Join-Path $recipeRoot ($recipe.Path -replace '/', '\')
                if ($manifest.lamellar.$field -cne $recipe.Path -or
                    $manifest.lamellar.$hashField -cne (Get-RecipeSha $script)) {
                    throw "Cataphract gold $coat has a stale or missing $field recipe hash."
                }
            }
            for ($i = 0; $i -lt @($manifest.pages).Count; $i++) {
                $page = $manifest.pages[$i]
                $basePage = $baseManifest.pages[$i]
                if ([int]$page.width -ne [int]$basePage.width -or [int]$page.height -ne [int]$basePage.height -or
                    $page.maskSha256 -cne $basePage.maskSha256 -or $page.name -cne $basePage.name -or
                    $page.mask -cne $basePage.mask) { throw "Cataphract gold $coat page $i changed geometry or team mask." }
                Add-ToPlan (Join-Path $atlas $page.name) "units\Cataphract\gold\coats\$coat\body_knight\$($page.name)" $page.sha256
                Add-ToPlan (Join-Path $atlas $page.mask) "units\Cataphract\gold\coats\$coat\body_knight\$($page.mask)" $page.maskSha256
            }
            Add-ToPlan (Join-Path $atlas 'frames.tsv') "units\Cataphract\gold\coats\$coat\body_knight\frames.tsv" $manifest.framesSha256
            Add-ToPlan (Join-Path $atlas 'manifest.json') "units\Cataphract\gold\coats\$coat\body_knight\manifest.json" $null
        }
    }
}
# The Varangian voice pack is a git-ignored build output of art\varangian\audio\build_voice_pack.py and
# is optional: without it Varangians keep the Swordsman voice. The checks above parsed it and compared it
# with its WAV masters; the copy must match the SHA-256 its JSON records.
$voicePack = Join-Path $artRoot 'audio\VarangianVoices.dat'
$voiceState = 'not built; Varangians keep the Swordsman voice'
if (Test-Path -LiteralPath $voicePack) {
    $voiceManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($voicePack, '.json')) -Raw | ConvertFrom-Json
    Add-ToPlan $voicePack 'VarangianVoices.dat' $voiceManifest.containerSHA256
    $voiceState = "$($voiceManifest.clips) recordings from $(Show-Path $voicePack)"
}
$sentinelPack = Join-Path $artRoot 'audio\SentinelVoices.dat'
if (Test-Path -LiteralPath $sentinelPack) {
    $sentinelManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($sentinelPack, '.json')) -Raw | ConvertFrom-Json
    if ([int]$sentinelManifest.clips -notin @(24, 25) -or @($sentinelManifest.entries).Count -ne [int]$sentinelManifest.clips) {
        throw 'Sentinel voice pack manifest is invalid.'
    }
    Add-ToPlan $sentinelPack 'SentinelVoices.dat' $sentinelManifest.containerSHA256
    Write-Host "Sentinel voice pack: $($sentinelManifest.clips) recordings; stock Archer speech retained."
}
$vanguardPack = Join-Path $artRoot 'audio\VanguardVoices.dat'
if (Test-Path -LiteralPath $vanguardPack) {
    $vanguardManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($vanguardPack, '.json')) -Raw | ConvertFrom-Json
    if ([int]$vanguardManifest.clips -notin @(23, 24) -or @($vanguardManifest.entries).Count -ne [int]$vanguardManifest.clips) {
        throw 'Vanguard voice pack manifest is invalid.'
    }
    Add-ToPlan $vanguardPack 'VanguardVoices.dat' $vanguardManifest.containerSHA256
    Write-Host "Vanguard voice pack: $($vanguardManifest.clips) recordings; stock Skirmisher speech retained."
}
$iconBearerPack = Join-Path $artRoot 'audio\IconBearerVoices.dat'
if (Test-Path -LiteralPath $iconBearerPack) {
    $iconBearerManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($iconBearerPack, '.json')) -Raw | ConvertFrom-Json
    if ([int]$iconBearerManifest.clips -notin @(23, 24) -or
        @($iconBearerManifest.entries).Count -ne [int]$iconBearerManifest.clips) {
        throw 'Icon Bearer voice pack manifest is invalid.'
    }
    Add-ToPlan $iconBearerPack 'IconBearerVoices.dat' $iconBearerManifest.containerSHA256
    Write-Host "Icon Bearer voice pack: $($iconBearerManifest.clips) recordings; stock Healer speech retained."
}
$fireSiphonerPack = Join-Path $artRoot 'audio\FireSiphonerVoices.dat'
if (Test-Path -LiteralPath $fireSiphonerPack) {
    $fireSiphonerManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($fireSiphonerPack, '.json')) -Raw | ConvertFrom-Json
    if ([int]$fireSiphonerManifest.clips -notin @(18, 19) -or
        @($fireSiphonerManifest.entries).Count -ne [int]$fireSiphonerManifest.clips) {
        throw 'Fire Siphoner voice pack manifest is invalid.'
    }
    Add-ToPlan $fireSiphonerPack 'FireSiphonerVoices.dat' $fireSiphonerManifest.containerSHA256
    Write-Host "Fire Siphoner voice pack: $($fireSiphonerManifest.clips) recordings; stock Fire Thrower speech retained."
}
$cataphractPack = Join-Path $artRoot 'audio\CataphractVoices.dat'
if (Test-Path -LiteralPath $cataphractPack) {
    $cataphractManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($cataphractPack, '.json')) -Raw | ConvertFrom-Json
    if ([int]$cataphractManifest.clips -notin @(19, 20) -or
        @($cataphractManifest.entries).Count -ne [int]$cataphractManifest.clips) {
        throw 'Cataphract voice pack manifest is invalid.'
    }
    Add-ToPlan $cataphractPack 'CataphractVoices.dat' $cataphractManifest.containerSHA256
    Write-Host "Cataphract voice pack: $($cataphractManifest.clips) recordings; stock Knight speech retained."
}
$armorPack = Join-Path $artRoot 'audio\ArmorOrders.dat'
$armorState = 'not built; native order sounds remain'
if (Test-Path -LiteralPath $armorPack) {
    $armorManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($armorPack, '.json')) -Raw | ConvertFrom-Json
    if ($armorManifest.schema -cne 'byzantine-armor-orders/1' -or [int]$armorManifest.clips -ne 5 -or
        @($armorManifest.entries).Count -ne 5) { throw 'Armor order pack manifest is invalid.' }
    Add-ToPlan $armorPack 'ArmorOrders.dat' $armorManifest.containerSHA256
    $armorState = "5 recordings from $(Show-Path $armorPack)"
}
$totalMegabytes = [math]::Round((($plan | Measure-Object -Property bytes -Sum).Sum) / 1MB, 1)

if ($DryRun) {
    Write-Host ''
    Write-Host "DRY RUN: $($info.Name) $($info.Version) from commit $(if ($commit) { $commit } else { '(export)' }). Build: 0 warnings. Offline checks: $passed passed, 0 failed."
    Write-Host "Would copy $($plan.Count) files ($totalMegabytes MB) into $($paths.Target):"
    foreach ($p in $plan) { Write-Host ("  {0,-62} <- {1}" -f $p.path, (Show-Path $p.source)) }
    Write-Host 'Per unit:'
    foreach ($u in $unitSummaries) {
        if ($u.installed) {
            Write-Host ("  {0}: {1} frames + {2} in-betweens, {3} files, {4} MB, team colour '{5}'" -f $u.unit, $u.frames, $u.inBetweens, $u.files, $u.megabytes, $u.teamColour)
            Write-Host ("    source: {0}" -f $u.from)
            if (@($u.unusedSources).Count -gt 0) { Write-Host ("    also present, not used: {0}" -f (@($u.unusedSources) -join ', ')) }
            Write-Host ("    button: {0}" -f $(if ($u.button) { $u.button } else { 'none; the button shows its name' }))
            Write-Host ("    blocks: {0}" -f $u.blocks)
        }
        else { Write-Host ("  {0}: skipped, {1}; its button stays disabled" -f $u.unit, $u.reason) }
    }
    Write-Host "Varangian voice pack: $voiceState."
    Write-Host "Armor order pack: $armorState."
    if (Test-Path -LiteralPath $paths.Target) { Write-Host "Would move the existing $($paths.Target) into runtime\units\backups\<stamp>-install\ first." }
    else { Write-Host "There is no earlier install at $($paths.Target); nothing would be moved." }
    $configState = if (Test-Path -LiteralPath $paths.ConfigFile) { 'exists and would be left as it is' } else { 'does not exist; BepInEx would write it at the first game start' }
    Write-Host "Config $($paths.ConfigFile): $configState."
    Write-Host 'Nothing was copied, moved or recorded. The game was not started.'
    return
}

# 3. Swap the plugin folder -----------------------------------------------------------------------
Assert-GameClosed
$previous = Read-Record
$hadInstall = Test-Path -LiteralPath $paths.Target
$configExists = Test-Path -LiteralPath $paths.ConfigFile
# The config is ours unless it existed before our first install.
$configExistedBefore = if ($previous -and $previous.installed) { [bool]$previous.config.existedBeforeFirstInstall } else { $configExists }

$before = Get-OthersFingerprint $paths
$backup = New-BackupFolder 'install'
$moved = $null
if ($hadInstall) {
    New-Item -ItemType Directory -Path (Join-Path $backup 'plugins') | Out-Null
    $moved = Join-Path $backup 'plugins\ByzantineUnits'
    Move-Item -LiteralPath $paths.Target -Destination $moved
}
try {
    foreach ($p in $plan) {
        $destination = Join-Path $paths.Target $p.path
        New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
        Copy-Item -LiteralPath $p.source -Destination $destination
        if ((Get-Sha $destination) -ne $p.sha256) { throw "Hash mismatch after copying $($p.path)." }
    }
    $installedCount = @(Get-ChildItem -LiteralPath $paths.Target -Recurse -File).Count
    if ($installedCount -ne $plan.Count) { throw "Expected $($plan.Count) files in the plugin folder, found $installedCount." }
    $installedChecks = Invoke-Checks (Join-Path $paths.Target 'units') 'installed'
    $installedPassed = ([regex]::Matches($installedChecks.Output, '(?m)^PASS ')).Count
}
catch {
    $failure = $_.Exception.Message
    if (Test-Path -LiteralPath $paths.Target) {
        New-Item -ItemType Directory -Path (Join-Path $backup 'failed') -Force | Out-Null
        Move-Item -LiteralPath $paths.Target -Destination (Join-Path $backup 'failed\ByzantineUnits')
    }
    if ($moved) { Move-Item -LiteralPath $moved -Destination $paths.Target }
    throw "Install failed and was undone (the partial copy is in $backup\failed): $failure"
}

# 4. Prove nothing else changed, then record ------------------------------------------------------
$after = Get-OthersFingerprint $paths
$changed = @(Compare-Fingerprint $before $after)
Write-Json (Join-Path $backup 'backup.json') ([ordered]@{
    kind = 'install'; at = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    holds = $(if ($hadInstall) { 'plugins\ByzantineUnits: the install that this install replaced' } else { 'nothing: there was no earlier install' })
    replacedRecord = $previous
})
$record = [ordered]@{
    schema = 'byzantine_units_installed/1'
    installed = $true
    name = $info.Name
    version = $info.Version
    installedAt = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    game = $paths.Game
    scriptExtender = $extenderVersion
    sourceCommit = $commit
    builtFrom = $(if ($exportRoot) { "git archive $commit -- $($exportPaths -join ' ')" } else { 'an export (not the working tree)' })
    buildFolder = $(if ($exportRoot) { Split-Path $exportRoot -Parent } else { $source })
    # The build comes from the commit, so it carries no uncommitted source by construction; working
    # tree changes that existed at install time are listed as left out.
    uncommittedSourceChanges = @()
    workingTreeChangesLeftOut = $liveChanges
    pluginFolder = 'BepInEx\plugins\ByzantineUnits'
    files = @($plan | ForEach-Object { [ordered]@{ path = $_.path; sha256 = $_.sha256; bytes = $_.bytes } })
    units = $unitSummaries
    config = [ordered]@{
        path = 'BepInEx\config\ByzantineUnits.cfg'; existedAtInstall = $configExists
        existedBeforeFirstInstall = $configExistedBefore
    }
    backup = $backup.Substring($repo.Length + 1)
    replacedEarlierInstall = [bool]$hadInstall
    validation = [ordered]@{
        build = '0 warnings, 0 errors (--no-incremental)'
        offlineChecks = "$passed passed on the source art, $installedPassed passed on the installed folder, 0 failed"
        otherFilesCompared = $after.Count; otherFilesChanged = $changed
    }
    gameStarted = $false
}
Write-Json $RecordPath $record

Write-Host ("Installed {0} {1}: {2} files ({3} MB) in BepInEx\plugins\ByzantineUnits." -f $info.Name, $info.Version, $plan.Count, $totalMegabytes)
foreach ($u in $unitSummaries) {
    if ($u.installed) { Write-Host ("  {0}: {1} frames + {2} in-betweens; {3}" -f $u.unit, $u.frames, $u.inBetweens, $u.blocks) }
    else { Write-Host ("  {0}: not installed ({1}); its button stays disabled" -f $u.unit, $u.reason) }
}
Write-Host "Varangian voice pack: $voiceState."
Write-Host "Armor order pack: $armorState."
if ($hadInstall) { Write-Host "The earlier install was moved to $moved." }
Write-Host "Build: 0 warnings. Offline checks: $passed passed on the source art, $installedPassed on the installed folder."
if ($changed.Count -eq 0) { Write-Host "Other plugins and configs: $($after.Count) files compared, none changed." }
else { Write-Warning ("Files outside this plugin changed during the install (not by this script):`n" + ($changed -join "`n")) }
Write-Host ("Installed from commit {0}. Recorded in runtime\units\installed.json. The game was not started. Undo: runtime\units\rollback.ps1" -f $(if ($commit) { $commit } else { '(export)' }))
