<#
.SYNOPSIS
    Builds the dev package for volunteer testers (one zip for the public, builds-only repo
    Ensrick/shcde-byzantine-mod-builds) from one commit of this repo. Never writes to the game
    folder, never starts the game, never deletes anything.

.DESCRIPTION
    1. Exports -Commit with git archive into a new run folder under -WorkRoot (runtime\, the
       repo-root CREDITS.md and the art files the installers and offline checks read), and, when
       -PreviewCommit names another commit, exports that one as well for ByzantinePreview (for
       example to keep a published ByzantinePreview while HEAD has a newer one). The unit
       atlases, the Hoplite voice pack and the Border Rider's editor picture are git-ignored build
       outputs, so they are copied from this working tree's runtime\preview\out. The Border Rider
       and Lord atlases are tracked, so they come from the commit. Left out on purpose: the
       spear-impact pack (no recorded source or licence) and the Border Rider coats. The
       Varangian voice pack is copied only when the ByzantinePreview being built has the voice
       bridge (src\ByzantineVoiceBridge.cs), because only that bridge plays it.
    2. Applies pins.json: files taken byte for byte from an earlier published release (its zip's
       SHA-256 is checked), for example a loadout whose new gear is not cleared yet. Then every
       atlas in the export must match its manifest's SHA-256.
    3. Adds a Directory.Build.props to each export only (PathMap, no debug information), so the
       DLLs carry no local paths and no PDB is produced.
    4. Makes a staging game root in the run folder with copies of the game's managed assemblies,
       BepInEx core and the Script Extender's top-level files (read from -GamePath, never
       shipped), then runs each plugin's own install.ps1 against it. That builds the plugin
       (a warning fails), runs its offline checks and lays out BepInEx\plugins\<Plugin>\ exactly
       as it would in the game.
    5. Copies the two plugin folders (no config files) into package\ and gates them:
       - every picture and sound must be in approved_art.json (an atlas through its manifest),
         so the tab and menu art stays the reviewed set and nothing unreviewed ships;
       - every third-party model those files contain must be 'verified' in
         third_party_models.json and credited in the repo-root CREDITS.md with its licence and,
         where it has one, its list of our changes.
    6. Adds the tester README and CREDITS.md, audits every file (file types, so no model files;
       local paths, personal data, debug data, PNG text chunks), counts each atlas's team-colour
       pixels, and zips it with fixed timestamps into out\, next to README.md and CREDITS.md (the
       public repo's files), RELEASE_NOTES.md, FILES.txt and build-info.json.

    StrongholdStaticPreview (the Imperial Garrison add-on) is not packaged: it is not in git,
    its arch sprites come from an image-to-3D model of an unrecorded third-party image, and the
    current Garrison sprite was edited with a stock game screenshot as an input image.

.PARAMETER Version
    Release version without the leading v; the tag is v<Version>.

.PARAMETER Commit
    The commit to build. Default HEAD.

.PARAMETER PreviewCommit
    The commit ByzantinePreview is built from. Default: -Commit.

.PARAMETER GamePath
    The installed game, read only: reference assemblies and the Script Extender version.

.PARAMETER WorkRoot
    Where run folders are made. Default: %TEMP%\shcde-byzantine-release.

.PARAMETER PinZip
    A local copy of the release zip the pins name; without it the zip is downloaded into the
    run folder. Either way its SHA-256 must match.

.PARAMETER PinsFile
    The pins to apply. Default: pins.json beside this script. Another file tries a different set
    of pins without touching the committed one.

.PARAMETER HopliteTracks
    Optional Hoplite tracks passed to ByzantinePreview's installer (Alert, Rest, Dig). The
    default, Alert, matches the author's QA install.

.PARAMETER ReadmeName
    File name of the tester README inside the zip (it lands in the game folder).

.PARAMETER CreditsName
    File name of the credits inside the zip (it lands in the game folder).

.EXAMPLE
    pwsh -NoProfile -ExecutionPolicy Bypass -File tools\release\build_release.ps1 -Version 0.1.0-dev.2
#>
[CmdletBinding()]
param(
    [string]$Version = '0.1.0-dev.2',
    [string]$Commit = 'HEAD',
    [string]$PreviewCommit,
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [string]$WorkRoot = (Join-Path ([IO.Path]::GetTempPath()) 'shcde-byzantine-release'),
    [string]$PinZip,
    [string]$PinsFile = (Join-Path $PSScriptRoot 'pins.json'),
    [ValidateSet('Alert', 'Rest', 'Dig')][string[]]$HopliteTracks = @('Alert'),
    [string]$ReadmeName = 'Byzantine-mod-README.md',
    [string]$CreditsName = 'Byzantine-mod-CREDITS.md'
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$tag = "v$Version"
$zipName = "shcde-byzantine-mod-dev-$tag.zip"
$buildsRepo = 'Ensrick/shcde-byzantine-mod-builds'
$managedRel = 'Stronghold Crusader Definitive Edition_Data\Managed'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem

function Get-Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
function Get-Relative([string]$root, [string]$path) { $path.Substring($root.TrimEnd('\').Length + 1) }
function Write-Text([string]$path, [string]$text) { [IO.File]::WriteAllText($path, $text, $Utf8NoBom) }
function Read-Json([string]$path) { Get-Content -LiteralPath $path -Raw | ConvertFrom-Json }
function Invoke-Git([string[]]$arguments) {
    $output = & git -C $repo @arguments
    if ($LASTEXITCODE -ne 0) { throw "git $($arguments -join ' ') failed." }
    $output
}
function Copy-Tree([string]$from, [string]$to, [switch]$Verify, [string[]]$Skip = @()) {
    foreach ($file in (Get-ChildItem -LiteralPath $from -Recurse -File)) {
        if ($Skip | Where-Object { $file.FullName.StartsWith($_, [StringComparison]::OrdinalIgnoreCase) }) { continue }
        $destination = Join-Path $to (Get-Relative $from $file.FullName)
        New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
        Copy-Item -LiteralPath $file.FullName -Destination $destination
        if ($Verify -and (Get-Sha $file.FullName) -ne (Get-Sha $destination)) { throw "$($file.FullName) changed while it was copied." }
    }
}

# Pixels with red above zero in a mask PNG: the same count as runtime\units\checks\TeamMaskChecks.cs
# (8-bit RGBA or RGB, no interlace, as build_preview_assets.py writes the masks).
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.IO.Compression;
using System.Text;
public static class ReleaseTeamMask
{
    public static long CountRed(string path)
    {
        byte[] png = File.ReadAllBytes(path);
        if (png.Length < 33 || png[0] != 0x89 || png[1] != (byte)'P' || png[2] != (byte)'N' || png[3] != (byte)'G')
            throw new InvalidDataException("not a PNG: " + path);
        int width = 0, height = 0, channels = 0, at = 8;
        var idat = new MemoryStream();
        while (at + 8 <= png.Length)
        {
            int length = png[at] << 24 | png[at + 1] << 16 | png[at + 2] << 8 | png[at + 3];
            string type = Encoding.ASCII.GetString(png, at + 4, 4);
            int data = at + 8;
            if (length < 0 || data + length > png.Length) throw new InvalidDataException("truncated PNG chunk: " + path);
            if (type == "IHDR")
            {
                width = png[data] << 24 | png[data + 1] << 16 | png[data + 2] << 8 | png[data + 3];
                height = png[data + 4] << 24 | png[data + 5] << 16 | png[data + 6] << 8 | png[data + 7];
                if (png[data + 8] != 8 || png[data + 12] != 0 || (png[data + 9] != 6 && png[data + 9] != 2))
                    throw new InvalidDataException("unsupported mask PNG: " + path);
                channels = png[data + 9] == 6 ? 4 : 3;
            }
            else if (type == "IDAT") idat.Write(png, data, length);
            else if (type == "IEND") break;
            at = data + length + 4;
        }
        if (width <= 0 || height <= 0) throw new InvalidDataException("PNG without IHDR: " + path);
        int stride = width * channels;
        var previous = new byte[stride];
        var current = new byte[stride];
        long red = 0;
        idat.Position = 0;
        using (var inflate = new ZLibStream(idat, CompressionMode.Decompress))
        {
            for (int y = 0; y < height; y++)
            {
                int filter = inflate.ReadByte();
                if (filter < 0) throw new InvalidDataException("truncated PNG image data: " + path);
                inflate.ReadExactly(current, 0, stride);
                for (int i = 0; i < stride; i++)
                {
                    int a = i >= channels ? current[i - channels] : 0, b = previous[i], c = i >= channels ? previous[i - channels] : 0;
                    switch (filter)
                    {
                        case 0: break;
                        case 1: current[i] += (byte)a; break;
                        case 2: current[i] += (byte)b; break;
                        case 3: current[i] += (byte)((a + b) >> 1); break;
                        case 4:
                            int p = a + b - c, pa = Math.Abs(p - a), pb = Math.Abs(p - b), pc = Math.Abs(p - c);
                            current[i] += (byte)(pa <= pb && pa <= pc ? a : pb <= pc ? b : c);
                            break;
                        default: throw new InvalidDataException("bad PNG filter in " + path);
                    }
                }
                for (int x = 0; x < stride; x += channels)
                    if (current[x] != 0) red++;
                byte[] swap = previous; previous = current; current = swap;
            }
        }
        return red;
    }
}
'@

# 0. Resolve inputs --------------------------------------------------------------------------------
$game = [IO.Path]::GetFullPath($GamePath).TrimEnd('\')
$extenderInfo = Join-Path $game 'BepInEx\plugins\000shcdese\info.json'
if (-not (Test-Path -LiteralPath $extenderInfo)) { throw "No Script Extender in $game." }
$seVersion = (Read-Json $extenderInfo).Version
$bepInExVersion = (Get-Item -LiteralPath (Join-Path $game 'BepInEx\core\BepInEx.dll')).VersionInfo.FileVersion
function Resolve-Commit([string]$name) { (Invoke-Git @('rev-parse', '--verify', "$name^{commit}") | Select-Object -First 1).Trim() }
$commitHash = Resolve-Commit $Commit
$previewHash = if ($PreviewCommit) { Resolve-Commit $PreviewCommit } else { $commitHash }
$commitDate = [DateTimeOffset]::Parse((Invoke-Git @('show', '-s', '--format=%cI', $commitHash) | Select-Object -First 1).Trim())
$run = Join-Path ([IO.Path]::GetFullPath($WorkRoot)) ("$tag-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
if ($run.StartsWith($game + '\', [StringComparison]::OrdinalIgnoreCase)) { throw '-WorkRoot must be outside the game folder.' }
if (Test-Path -LiteralPath $run) { throw "Run folder already exists: $run" }
$src = Join-Path $run 'src'
$srcPreview = if ($previewHash -eq $commitHash) { $src } else { Join-Path $run 'src-preview' }
$stage = Join-Path $run 'game'
$package = Join-Path $run 'package'
$out = Join-Path $run 'out'
New-Item -ItemType Directory -Path $src, $stage, $package, $out -Force | Out-Null
Write-Host "Release $tag from $commitHash ($($commitDate.ToString('yyyy-MM-dd HH:mm zzz'))) in $run"
if ($previewHash -ne $commitHash) { Write-Host "ByzantinePreview from $previewHash." }

# 1. Exports: each commit's files, the git-ignored art from this working tree, the pins -----------
$exportPaths = @('runtime', 'CREDITS.md', 'art/hoplite/audio', 'art/hoplite/actions/b4/alert.json',
    'art/hoplite/actions/b4_rest_shield/rest.json', 'art/hoplite/actions/b4_dig/dig.json')
# ByzantineUnits' installer checks the Cataphract's gold atlases with these scripts. Each joins an
# export only where its commit has it, so older commits (and ByzantinePreview's) still export.
$helperPaths = @('art/cataphract/lamellar/check_gold_atlases.py',
    'art/cataphract/lamellar/recolor_lamellar.py',
    'art/cataphract/lamellar/render_lamellar_masks.py',
    'art/cataphract/lamellar/material_mask.py')
$outRel = 'runtime\preview\out'
$liveOut = Join-Path $repo $outRel
$pinSet = Read-Json $PinsFile
$pins = @($pinSet.pins)
# A folder pin replaces the whole folder, so nothing of the live one is copied.
$skipLive = @($pins | Where-Object { $_.export.EndsWith('/') } | ForEach-Object { Join-Path $repo ($_.export -replace '/', '\') })
# Hoplite tracks this build does not install stay out of both exports too: the offline checks read
# every unit folder, and an unused track may already be rebuilt for a newer ByzantinePreview.
$hopliteTrackFolders = @{ Alert = 'body_pikeman_alert'; Rest = 'body_pikeman_rest'; Dig = 'body_pikeman_dig' }
$skipLive += @($hopliteTrackFolders.Keys | Where-Object { $HopliteTracks -cnotcontains $_ } |
    ForEach-Object { Join-Path $liveOut "units\Hoplite\$($hopliteTrackFolders[$_])\" })
$snapshotSources = @((Join-Path $liveOut 'identity_units')) + @(Get-ChildItem -LiteralPath (Join-Path $liveOut 'units') -Directory |
    Where-Object { $_.Name -cnotin @('BorderRider', 'Lord') } | ForEach-Object { $_.FullName })
if ($pins.Count -gt 0) {
    if (-not $PinZip) {
        $PinZip = Join-Path $run ([IO.Path]::GetFileName(([Uri]$pinSet.zipUrl).AbsolutePath))
        Write-Host "Downloading $($pinSet.release) for its pins..."
        Invoke-WebRequest -Uri $pinSet.zipUrl -OutFile $PinZip -UseBasicParsing
    }
    if ((Get-Sha $PinZip) -ne $pinSet.zipSha256) { throw "$PinZip is not the published $($pinSet.release) zip (SHA-256 differs)." }
}

function Copy-LiveFile([string]$root, [string]$name) {
    $from = Join-Path $liveOut $name
    $to = Join-Path $root "$outRel\$name"
    New-Item -ItemType Directory -Path (Split-Path $to -Parent) -Force | Out-Null
    Copy-Item -LiteralPath $from -Destination $to
    if ((Get-Sha $from) -ne (Get-Sha $to)) { throw "$name changed while it was copied." }
    "$outRel\$name"
}

function New-Export([string]$commit, [string]$root, [string[]]$paths) {
    New-Item -ItemType Directory -Path $root -Force | Out-Null
    $present = @(Invoke-Git (@('ls-tree', '--name-only', $commit, '--') + $helperPaths))
    $paths = @($paths) + @($helperPaths | Where-Object { $present -ccontains $_ })
    $tar = Join-Path $run ('export-' + $commit.Substring(0, 10) + '.tar')
    Invoke-Git (@('archive', '--format=tar', '-o', $tar, $commit, '--') + $paths) | Out-Null
    & tar.exe -xf $tar -C $root
    if ($LASTEXITCODE -ne 0) { throw 'Could not unpack the export.' }
    $copied = New-Object System.Collections.Generic.List[string]
    foreach ($folder in $snapshotSources) {
        Copy-Tree $folder (Join-Path $root (Get-Relative $repo $folder)) -Verify -Skip $skipLive
        $copied.Add((Get-Relative $repo $folder))
    }
    # Loose git-ignored files: the Hoplite voice pack (ByzantinePreview's installer checks it
    # against the committed WAVs) and the Border Rider's editor picture (a crop of our own render).
    foreach ($name in 'audio\HopliteVoices.dat', 'audio\HopliteVoices.json', 'units\BorderRider\button.png') { $copied.Add((Copy-LiveFile $root $name)) }
    # The Border Rider's horse coats, when the commit does not carry them and every coat was made
    # from the commit's base horse atlas (its manifest's SHA-256); otherwise they stay out.
    $coats = Join-Path $liveOut 'units\BorderRider\coats'
    $base = Join-Path $root "$outRel\units\BorderRider\body_horse_archer\manifest.json"
    if ((Test-Path -LiteralPath $coats) -and (Test-Path -LiteralPath $base) -and
        -not (Test-Path -LiteralPath (Join-Path $root "$outRel\units\BorderRider\coats"))) {
        $baseSha = Get-Sha $base
        $made = @(Get-ChildItem -LiteralPath $coats -Recurse -File -Filter 'manifest.json' |
            ForEach-Object { [string](Read-Json $_.FullName).horseCoat.sourceAtlasSha256 })
        if ($made.Count -gt 0 -and -not ($made | Where-Object { $_.ToUpperInvariant() -ne $baseSha })) {
            Copy-Tree $coats (Join-Path $root "$outRel\units\BorderRider\coats") -Verify
            $copied.Add("$outRel\units\BorderRider\coats")
        }
        else { Write-Host "Border Rider coats left out of the $($commit.Substring(0, 10)) export: they were made from another base horse atlas." }
    }

    # Pins: files from an earlier published release, byte for byte.
    $pinned = New-Object System.Collections.Generic.List[string]
    if ($pins.Count -gt 0) {
        $pinArchive = [IO.Compression.ZipFile]::OpenRead($PinZip)
        try {
            foreach ($pin in $pins) {
                $target = Join-Path $root ($pin.export -replace '/', '\')
                $isFolder = $pin.zip.EndsWith('/')
                if ($isFolder -and (Test-Path -LiteralPath $target)) { throw "Pinned folder $($pin.export) already holds files in the export." }
                $entries = @($pinArchive.Entries | Where-Object {
                    if ($isFolder) { $_.FullName.StartsWith($pin.zip, [StringComparison]::Ordinal) -and $_.Name } else { $_.FullName -ceq $pin.zip } })
                if ($entries.Count -eq 0) { throw "$($pinSet.release) has nothing at $($pin.zip)." }
                foreach ($entry in $entries) {
                    $to = if ($isFolder) { Join-Path $target ($entry.FullName.Substring($pin.zip.Length) -replace '/', '\') } else { $target }
                    New-Item -ItemType Directory -Path (Split-Path $to -Parent) -Force | Out-Null
                    [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $to, $true)
                    $pinned.Add(($pin.export.TrimEnd('/') + $(if ($isFolder) { '/' + $entry.FullName.Substring($pin.zip.Length) } else { '' })))
                }
                if ($root -eq $src) { Write-Host "Pinned from $($pinSet.release): $($pin.export) ($($entries.Count) files). $($pin.reason)" }
            }
        }
        finally { $pinArchive.Dispose() }
    }

    # Every atlas in the export must match its own manifest; a torn copy of an atlas that another
    # agent is rewriting fails here.
    $atlases = 0
    foreach ($manifestFile in (Get-ChildItem -LiteralPath (Join-Path $root $outRel) -Recurse -File -Filter 'manifest.json')) {
        $folder = $manifestFile.DirectoryName
        $m = Read-Json $manifestFile.FullName
        if (-not $m.pages) { continue }
        $label = Get-Relative $root $folder
        foreach ($page in $m.pages) {
            if ((Get-Sha (Join-Path $folder $page.name)) -ne $page.sha256.ToUpperInvariant()) { throw "$label\$($page.name) does not match its manifest." }
            if ($page.mask -and (Get-Sha (Join-Path $folder $page.mask)) -ne $page.maskSha256.ToUpperInvariant()) { throw "$label\$($page.mask) does not match its manifest." }
        }
        if ($m.framesSha256 -and (Get-Sha (Join-Path $folder 'frames.tsv')) -ne $m.framesSha256.ToUpperInvariant()) { throw "$label\frames.tsv does not match its manifest." }
        $atlases++
    }
    Write-Text (Join-Path $root 'Directory.Build.props') @'
<Project>
  <!-- Written by tools/release/build_release.ps1 into the release export only: no local paths
       and no debug information in the shipped DLLs. -->
  <PropertyGroup>
    <PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap>
    <DebugType>none</DebugType>
    <DebugSymbols>false</DebugSymbols>
  </PropertyGroup>
</Project>
'@
    Write-Host "Exported $($commit.Substring(0, 10)): $($paths -join ', '); $($copied.Count) git-ignored art sources; $($pinned.Count) pinned files; $atlases atlases match their manifests."
    [pscustomobject]@{ Copied = $copied; Pinned = $pinned; Atlases = $atlases }
}
$export = New-Export $commitHash $src $exportPaths
if ($srcPreview -ne $src) { $null = New-Export $previewHash $srcPreview @($exportPaths | Where-Object { $_ -ne 'CREDITS.md' }) }

# The Varangian voice pack plays only through ByzantinePreview's voice bridge, so it ships only
# when the ByzantinePreview being built has it.
$voiceBridge = Test-Path -LiteralPath (Join-Path $srcPreview 'runtime\preview\src\ByzantineVoiceBridge.cs')
$varangianVoices = $voiceBridge -and (Test-Path -LiteralPath (Join-Path $liveOut 'audio\VarangianVoices.dat'))
if ($varangianVoices) {
    foreach ($name in 'audio\VarangianVoices.dat', 'audio\VarangianVoices.json') { $export.Copied.Add((Copy-LiveFile $src $name)) }
    Write-Host 'Varangian voices: included; the ByzantinePreview being built has the voice bridge.'
}
elseif ($voiceBridge) { Write-Host 'Varangian voices: left out; there is no VarangianVoices.dat in runtime\preview\out\audio.' }
else { Write-Host 'Varangian voices: left out; the ByzantinePreview being built has no voice bridge.' }

# Additional approved exact-unit voices, only when the selected source has their route.
$sentinelVoices = $voiceBridge -and (Test-Path -LiteralPath (Join-Path $src 'runtime\units\src\SentinelVoices.cs')) -and
    (Test-Path -LiteralPath (Join-Path $liveOut 'audio\SentinelVoices.dat'))
$iconBearerVoices = $voiceBridge -and (Test-Path -LiteralPath (Join-Path $src 'runtime\units\src\IconBearerVoices.cs')) -and
    (Test-Path -LiteralPath (Join-Path $liveOut 'audio\IconBearerVoices.dat'))
$fireSiphonerVoices = $voiceBridge -and (Test-Path -LiteralPath (Join-Path $src 'runtime\units\src\FireSiphonerVoices.cs')) -and
    (Test-Path -LiteralPath (Join-Path $liveOut 'audio\FireSiphonerVoices.dat'))
$cataphractVoices = $voiceBridge -and (Test-Path -LiteralPath (Join-Path $src 'runtime\units\src\CataphractVoices.cs')) -and
    (Test-Path -LiteralPath (Join-Path $liveOut 'audio\CataphractVoices.dat'))
$vanguardVoices = $voiceBridge -and (Test-Path -LiteralPath (Join-Path $src 'runtime\units\src\VanguardVoices.cs')) -and
    (Test-Path -LiteralPath (Join-Path $liveOut 'audio\VanguardVoices.dat'))
$borderRiderVoices = $voiceBridge -and (Test-Path -LiteralPath (Join-Path $srcPreview 'runtime\preview\src\BorderRiderVoices.cs')) -and
    (Test-Path -LiteralPath (Join-Path $liveOut 'audio\BorderRiderVoices.dat'))
foreach ($bank in @(@{Name='Sentinel';Enabled=$sentinelVoices;Root=$src}, @{Name='Vanguard';Enabled=$vanguardVoices;Root=$src},
    @{Name='BorderRider';Enabled=$borderRiderVoices;Root=$srcPreview}, @{Name='IconBearer';Enabled=$iconBearerVoices;Root=$src},
    @{Name='FireSiphoner';Enabled=$fireSiphonerVoices;Root=$src}, @{Name='Cataphract';Enabled=$cataphractVoices;Root=$src})) {
    if ($bank.Enabled) {
        foreach ($ext in @('dat', 'json')) { $export.Copied.Add((Copy-LiveFile $bank.Root ("audio\" + $bank.Name + "Voices." + $ext))) }
    }
}

# 3. Staging game root: copies of what the builds and checks read, never shipped ------------------
Copy-Tree (Join-Path $game $managedRel) (Join-Path $stage $managedRel)
Copy-Tree (Join-Path $game 'BepInEx\core') (Join-Path $stage 'BepInEx\core')
$stageExtender = Join-Path $stage 'BepInEx\plugins\000shcdese'
New-Item -ItemType Directory -Path $stageExtender, (Join-Path $stage 'BepInEx\config') -Force | Out-Null
Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx\plugins\000shcdese') -File |
    Where-Object { $_.Extension -eq '.dll' -or $_.Name -eq 'info.json' } |
    ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stageExtender $_.Name) }

# 4. Each plugin's own installer, against the staging root --------------------------------------
& (Join-Path $src 'runtime\units\install.ps1') -GamePath $stage
& (Join-Path $srcPreview 'runtime\preview\install.ps1') -GamePath $stage -Units @('Hoplite', 'BorderRider') -HopliteTracks $HopliteTracks

$plugins = @(
    [pscustomobject]@{ Name = 'ByzantineUnits'; Record = Join-Path $src 'runtime\units\installed.json'; Dir = 'runtime/units'; Commit = $commitHash },
    [pscustomobject]@{ Name = 'ByzantinePreview'; Record = Join-Path $srcPreview 'runtime\preview\installed.json'; Dir = 'runtime/preview'; Commit = $previewHash }
)
foreach ($p in $plugins) {
    $record = Read-Json $p.Record
    $from = Join-Path $stage "BepInEx\plugins\$($p.Name)"
    $to = Join-Path $package "BepInEx\plugins\$($p.Name)"
    Copy-Tree $from $to
    $files = @(Get-ChildItem -LiteralPath $to -Recurse -File)
    if ($files.Count -ne @($record.files).Count) { throw "$($p.Name): $($files.Count) files packaged, the installer recorded $(@($record.files).Count)." }
    foreach ($f in $record.files) {
        if ((Get-Sha (Join-Path $to $f.path)) -ne $f.sha256) { throw "$($p.Name)\$($f.path) differs from the installer's record." }
    }
    $p | Add-Member -NotePropertyName Version -NotePropertyValue $record.version
    $p | Add-Member -NotePropertyName Files -NotePropertyValue $files.Count
    $p | Add-Member -NotePropertyName Checks -NotePropertyValue $record.validation.offlineChecks
    $p | Add-Member -NotePropertyName LastChange -NotePropertyValue ((Invoke-Git @('log', '-1', '--format=%H', $p.Commit, '--', $p.Dir)) | Select-Object -First 1)
}
$unitsPlugin = $plugins[0]
$previewPlugin = $plugins[1]
$pluginsRoot = Join-Path $package 'BepInEx\plugins'
$catCoats = Test-Path -LiteralPath (Join-Path $pluginsRoot 'ByzantineUnits\units\Cataphract\coats')
$riderCoats = Test-Path -LiteralPath (Join-Path $pluginsRoot 'ByzantinePreview\units\BorderRider\coats')
$alertTrack = Test-Path -LiteralPath (Join-Path $pluginsRoot 'ByzantinePreview\units\Hoplite\body_pikeman_alert')

# 5. Gates: only reviewed art, only verified and credited models ---------------------------------
# Every picture and sound must be in approved_art.json: an atlas through its manifest.json (whose
# SHA-256 pins its pages, masks and frames.tsv), everything else by its own SHA-256.
$approved = (Read-Json (Join-Path $PSScriptRoot 'approved_art.json')).files
$registry = (Read-Json (Join-Path $PSScriptRoot 'third_party_models.json')).models
$problems = New-Object System.Collections.Generic.List[string]
$modelUse = @{}
$art = @(Get-ChildItem -LiteralPath $pluginsRoot -Recurse -File | Where-Object { $_.Extension -ne '.dll' -and $_.Name -ne 'info.json' })
# The identity renderer records the prepared third-party gear each atlas shows in its sources.json
# ("gear", one level above the atlas folder). The source atlas is found by its manifest's hash; a
# horse coat, a recolour, shows its base atlas's gear. Each gear file maps to a registry model by
# its prepared path, else by its recorded registry key, else by its key.
$sourceAtlases = @{}
foreach ($root in @($src, $srcPreview) | Select-Object -Unique) {
    foreach ($manifestFile in (Get-ChildItem -LiteralPath (Join-Path $root $outRel) -Recurse -File -Filter 'manifest.json')) {
        $sourceAtlases[(Get-Sha $manifestFile.FullName)] = $manifestFile.DirectoryName
    }
}
function Get-RecordedGear([string]$manifestPath) {
    $hash = Get-Sha $manifestPath
    $base = (Read-Json $manifestPath).horseCoat.sourceAtlasSha256
    if ($base) { $hash = $base.ToUpperInvariant() }
    $sourceFolder = $sourceAtlases[$hash]
    if (-not $sourceFolder) { return @() }
    $sources = @((Join-Path $sourceFolder 'sources.json'), (Join-Path (Split-Path $sourceFolder -Parent) 'sources.json')) |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $sources) { return @() }
    @(foreach ($gear in @((Read-Json $sources).gear | Where-Object { $_ })) {
        $model = $registry.PSObject.Properties | Where-Object { @($_.Value.prepared) -contains $gear.path } | Select-Object -First 1
        [pscustomobject]@{ Path = $gear.path; Model = $(if ($model) { $model.Name } elseif ($gear.registry) { $gear.registry } else { $gear.key }) }
    })
}
$atlasFolders = @{}
foreach ($file in ($art | Where-Object { $_.Name -eq 'manifest.json' })) {
    $m = Read-Json $file.FullName
    $members = @('manifest.json', 'frames.tsv') + @($m.pages | ForEach-Object { $_.name; $_.mask })
    foreach ($page in $m.pages) {
        if ((Get-Sha (Join-Path $file.DirectoryName $page.name)) -ne $page.sha256.ToUpperInvariant() -or
            (Get-Sha (Join-Path $file.DirectoryName $page.mask)) -ne $page.maskSha256.ToUpperInvariant()) {
            $problems.Add("$(Get-Relative $pluginsRoot $file.DirectoryName): a page differs from its manifest")
        }
    }
    if ((Get-Sha (Join-Path $file.DirectoryName 'frames.tsv')) -ne $m.framesSha256.ToUpperInvariant()) {
        $problems.Add("$(Get-Relative $pluginsRoot $file.DirectoryName): frames.tsv differs from its manifest")
    }
    $atlasFolders[$file.DirectoryName] = $members
}
foreach ($file in $art) {
    $key = (Get-Relative $pluginsRoot $file.FullName) -replace '\\', '/'
    $members = $atlasFolders[$file.DirectoryName]
    if ($members -and $file.Name -ne 'manifest.json') {
        if ($members -notcontains $file.Name) { $problems.Add("$key is not listed by its atlas's manifest") }
        continue
    }
    $entry = $approved.PSObject.Properties[$key]
    $sha = Get-Sha $file.FullName
    $gear = if ($file.Name -eq 'manifest.json') { @(Get-RecordedGear $file.FullName) } else { @() }
    $shows = if ($gear) { "; its sources.json records gear: " + (($gear | ForEach-Object { "$($_.Model) ($($_.Path))" }) -join ', ') } else { '' }
    if (-not $entry) { $problems.Add("$key is not reviewed (SHA-256 $sha$shows); record its provenance in approved_art.json"); continue }
    if ($sha -ne $entry.Value.sha256) { $problems.Add("$key differs from its reviewed version (SHA-256 now $sha$shows)"); continue }
    # A review may name the lowest plugin version that can load the file (for example an atlas
    # with slots an older plugin rejects).
    foreach ($need in @($entry.Value.requires.PSObject.Properties | Where-Object { $_ })) {
        $infoPath = Join-Path $pluginsRoot "$($need.Name)\info.json"
        $have = if (Test-Path -LiteralPath $infoPath) { [string](Read-Json $infoPath).Version } else { $null }
        if (-not $have -or [version]$have -lt [version]$need.Value) {
            $problems.Add("$key needs $($need.Name) $($need.Value) or later; this package has $(if ($have) { $have } else { 'none' })")
        }
    }
    # A review must list every model the renderer recorded for the atlas.
    foreach ($g in $gear) {
        if (-not $registry.PSObject.Properties[$g.Model]) { $problems.Add("$key shows gear $($g.Path) ($($g.Model)), which third_party_models.json does not know") }
        elseif (@($entry.Value.models) -notcontains $g.Model) { $problems.Add("$key shows '$($g.Model)' ($($g.Path)), but its review in approved_art.json does not list it") }
    }
    foreach ($model in @($entry.Value.models)) { if (-not $modelUse[$model]) { $modelUse[$model] = @() }; $modelUse[$model] += $key }
}
foreach ($name in @($approved.PSObject.Properties.Name | Where-Object { $_ -like 'ByzantineUnits/assets/*' })) {
    if (-not (Test-Path -LiteralPath (Join-Path $pluginsRoot ($name -replace '/', '\')))) { $problems.Add("$name (reviewed editor art) is missing") }
}
# The Varangian voice pack plays only through ByzantinePreview's voice bridge.
$shippedVoices = @(Get-ChildItem -LiteralPath $pluginsRoot -Recurse -File | Where-Object { $_.Name -in @('VarangianVoices.dat', 'SentinelVoices.dat', 'VanguardVoices.dat', 'BorderRiderVoices.dat', 'IconBearerVoices.dat', 'FireSiphonerVoices.dat', 'CataphractVoices.dat') })
$bridgeInDll = [IO.File]::ReadAllText((Join-Path $pluginsRoot 'ByzantinePreview\ByzantinePreview.dll'),
    [Text.Encoding]::GetEncoding(28591)).Contains('ByzantineVoiceBridge')
if ($shippedVoices -and -not $bridgeInDll) { $problems.Add('Recorded troop voices would ship, but the packaged ByzantinePreview has no voice bridge to play them') }
# Each model in a shipped file: verified, and credited in the canonical CREDITS.md with its licence
# and, where it has one, the list of our changes (CC BY requires both).
$credits = (Get-Content -LiteralPath (Join-Path $src 'CREDITS.md') -Raw) -replace "`r`n", "`n"
$creditLines = $credits -split "`n"
foreach ($model in ($modelUse.Keys | Sort-Object)) {
    $info = $registry.PSObject.Properties[$model]
    $where = "(in $(@($modelUse[$model]).Count) shipped files, e.g. $(@($modelUse[$model])[0]))"
    if (-not $info) { $problems.Add("model '$model' is not in third_party_models.json $where"); continue }
    $info = $info.Value
    if ($info.status -ne 'verified') { $problems.Add("model '$model' ($($info.title)) is $($info.status); its renders must not ship $where"); continue }
    foreach ($row in @($info.creditsRows)) {
        if (-not ($creditLines | Where-Object { $line = $_; $line.StartsWith('|') -and -not (@($row) | Where-Object { -not $line.Contains($_) }) })) {
            $problems.Add("CREDITS.md has no row for '$model' with: $(@($row) -join ' / ')")
        }
    }
    foreach ($text in @($info.creditsText)) { if ($text -and -not $credits.Contains($text)) { $problems.Add("CREDITS.md does not say '$text' for '$model'") } }
    if ($info.changes) {
        $at = [Array]::IndexOf($creditLines, $info.changes)
        if ($at -lt 0 -or $at + 1 -ge $creditLines.Count -or -not $creditLines[$at + 1].StartsWith('- ')) {
            $problems.Add("CREDITS.md has no '$($info.changes)' list for '$model'")
        }
    }
}
if ($problems.Count -gt 0) { throw "Release gates failed:`n  " + ($problems -join "`n  ") }
Write-Host ("Gates passed: {0} art files reviewed ({1} atlases); models {2}: verified and credited." -f $art.Count, $atlasFolders.Count, (($modelUse.Keys | Sort-Object) -join ', '))

# Team colour: mask pixels with red above zero, per atlas (TeamMaskChecks' count).
$names = @{ FireSiphoner = 'Fire Siphoner'; IconBearer = 'Icon Bearer'; BorderRider = 'Border Rider'
    danish_axe = 'Danish axe'; sword_shield = 'sword and shield'; one_hand_axe = 'one-hand axe' }
$teamColour = @(foreach ($folder in ($atlasFolders.Keys | Sort-Object)) {
    $m = Read-Json (Join-Path $folder 'manifest.json')
    $red = 0L
    foreach ($page in $m.pages) { $red += [ReleaseTeamMask]::CountRed((Join-Path $folder $page.mask)) }
    $rel = (Get-Relative $pluginsRoot $folder) -replace '\\', '/'
    $parts = $rel -split '/'
    $unit = $names[$parts[2]] ?? $parts[2]
    if ($parts[2] -eq 'Varangian') { $unit = "Varangian ($($names[$parts[3]]))" }
    [pscustomobject]@{ Atlas = $rel; Unit = $unit; Red = $red; Claimed = $m.teamMaskRedPixels; Manifest = $m.teamColour }
})
$byUnit = $teamColour | Group-Object Unit | ForEach-Object { [pscustomobject]@{ Unit = $_.Name; Red = ($_.Group | Measure-Object Red -Sum).Sum } }
function Join-Units($list) {
    $list = @($list)
    $varangian = @($list | Where-Object { $_ -like 'Varangian (*' })
    if ($varangian.Count -eq 3) { $list = @($list | Where-Object { $_ -notlike 'Varangian (*' }) + 'Varangian' }
    if ($list.Count -le 1) { return $list -join '' }
    ($list[0..($list.Count - 2)] -join ', ') + ' and ' + $list[-1]
}
$withColour = @($byUnit | Where-Object Red -gt 0 | ForEach-Object Unit)
$withoutColour = @($byUnit | Where-Object Red -eq 0 | ForEach-Object Unit)
$teamNote = if ($withoutColour.Count -eq 0) { 'Every unit shows team colour; check that it reads clearly at a glance.' }
    elseif ($withColour.Count -eq 0) { 'No unit shows team colour yet, so it is hard to tell whose they are.' }
    else { "$(Join-Units $withoutColour) show no team colour yet, so it is hard to tell whose they are. $(Join-Units $withColour) have team colour." }

# 6. README and credits, audit, zip --------------------------------------------------------------
$thirdParty = @($modelUse.Keys | Where-Object { $_ -ne 'quaternius' })
$extraSteps = @()
if ($catCoats -and $riderCoats) {
    $extraSteps += "9. Cataphracts and Border Riders come in four horse colours (bay, black, iron grey and chestnut).`n" +
        '   For each of the two units, every four a player gets use each colour once, in a shuffled order.'
}
elseif ($catCoats -or $riderCoats) {
    $who = if ($catCoats) { 'Cataphracts' } else { 'Border Riders' }
    $extraSteps += "9. $who come in four horse colours (bay, black, iron grey and chestnut). Every four`n" +
        "   $who a player gets use each colour once, in a shuffled order."
}
if ($alertTrack) { $extraSteps += "$(9 + $extraSteps.Count). Idle Hoplites should look to the right and then to the left (their alert idle)." }
# Log lines that read like faults but are expected: each when its plugin's DLL has the message (a
# UTF-16 string literal) and the optional file it reports is not in the package.
$bytesAsText = [Text.Encoding]::GetEncoding(28591)
$dllText = @{}
foreach ($name in 'ByzantineUnits', 'ByzantinePreview') {
    $dllText[$name] = $bytesAsText.GetString([IO.File]::ReadAllBytes((Join-Path $pluginsRoot "$name\$name.dll")))
}
$expectedLog = @(foreach ($entry in @(
        @('ByzantinePreview', 'Optional spear impacts unavailable; native combat sounds remain', 'ByzantinePreview\SpearAudio\SpearImpacts.dat'),
        @('ByzantinePreview', 'Imperial Garrison add-on is absent', 'StrongholdStaticPreview'),
        @('ByzantineUnits', 'Armor order pack is not installed; native order sounds remain', 'ByzantineUnits\ArmorOrders.dat'),
        @('ByzantineUnits', 'Cataphract: gold lamellar art set is incomplete; steel art retained', 'ByzantineUnits\units\Cataphract\gold'))) {
    $plugin, $line, $optional = $entry
    if ($dllText[$plugin].Contains($bytesAsText.GetString([Text.Encoding]::Unicode.GetBytes($line))) -and
        -not (Test-Path -LiteralPath (Join-Path $pluginsRoot $optional))) { "  - ``$line``" }
})
$changesFile = Join-Path $PSScriptRoot "changes\$tag.md"
$voicedTroops = @('Hoplite')
if ($varangianVoices) { $voicedTroops += 'Varangian' }
if ($sentinelVoices) { $voicedTroops += 'Sentinel' }
if ($vanguardVoices) { $voicedTroops += 'Vanguard' }
if ($borderRiderVoices) { $voicedTroops += 'Border Rider' }
if ($iconBearerVoices) { $voicedTroops += 'Icon Bearer' }
if ($fireSiphonerVoices) { $voicedTroops += 'Fire Siphoner' }
if ($cataphractVoices) { $voicedTroops += 'Cataphract' }
$voiceRoster = $voicedTroops -join ', '
$values = [ordered]@{
    RELEASE = $tag; ZIP = $zipName; README_NAME = $ReadmeName; CREDITS_NAME = $CreditsName
    UNITS_VERSION = $unitsPlugin.Version; PREVIEW_VERSION = $previewPlugin.Version
    SE_VERSION = $seVersion; BEPINEX_VERSION = $bepInExVersion
    SE_RELEASE_URL = "https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/releases/v$seVersion"
    ISSUES_URL = "https://github.com/$buildsRepo/issues"
    EXTRA_TEST_STEPS = $(if ($extraSteps) { ($extraSteps -join "`n") + "`n" } else { '' })
    TEAM_COLOUR_NOTE = $teamNote
    VOICE_TEST = "8. $($voiceRoster): listen for their Greek lines on selection, movement and combat orders.`n   Ordinary stock troops keep their normal voices."
    VOICE_NOTE = "Greek voices are included for: $voiceRoster. Other troops retain carrier voices.`n  No victory bark is included; the Hoplite's ladder lines are unverified."
    VOICE_MULTIPLAYER = 'Custom troop voices are switched off in multiplayer.'
    EXPECTED_LOG_LINES = $(if ($expectedLog) { $expectedLog -join "`n" } else { '  - none' })
    MODEL_CREDIT = $(if ($thirdParty) { ', and some weapons and shields from models by other artists' } else { '' })
    CHANGES = $(if (Test-Path -LiteralPath $changesFile) { "## Changes in $tag`n`n" + ((Get-Content -LiteralPath $changesFile -Raw) -replace "`r`n", "`n").Trim() + "`n`n" } else { '' })
}
$readme = (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'TESTER_README.md') -Raw) -replace "`r`n", "`n"
foreach ($key in $values.Keys) { $readme = $readme.Replace('{{' + $key + '}}', [string]$values[$key]) }
if ($readme -match '\{\{[A-Z_]+\}\}') { throw "Unfilled README placeholder: $($Matches[0])" }
if ($readme -match "[\u2013\u2014]") { throw 'The README contains an en or em dash.' }
foreach ($doc in @(@{ Text = $readme; InZip = $ReadmeName; InRepo = 'README.md' }, @{ Text = $credits; InZip = $CreditsName; InRepo = 'CREDITS.md' })) {
    Write-Text (Join-Path $package $doc.InZip) $doc.Text
    Write-Text (Join-Path $out $doc.InRepo) $doc.Text
}

# Anything else fails, including every model format (.blend, .fbx, .glb, .gltf, .obj, .bin).
$allowed = @('.dll', '.json', '.png', '.tsv', '.dat', '.md')
$strict = [ordered]@{
    'author user name' = 'danjo'
    'Windows profile path' = '(?i)[a-z]:[\\/]+users[\\/]'
    'AppData path' = '(?i)appdata[\\/]+(local|roaming)'
    'personal e-mail' = '(?i)truthisfact|dan\.john'
    'GitHub token' = 'gh[pousr]_[A-Za-z0-9]{20,}'
    'GitLab token' = 'glpat-[A-Za-z0-9_-]{16,}'
    'private key' = '-----BEGIN [A-Z ]*PRIVATE KEY-----'
}
# Random bytes can spell an address or a drive path, so these two apply only where text lives.
$textRules = [ordered]@{}
foreach ($rule in $strict.GetEnumerator()) { $textRules[$rule.Key] = $rule.Value }
$textRules['e-mail address'] = '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'
$textRules['absolute path'] = '(?i)\b[a-z]:\\[a-z0-9 ._()-]{2,}\\'
$latin1 = [Text.Encoding]::GetEncoding(28591)
$findings = New-Object System.Collections.Generic.List[string]
$found = @(Get-ChildItem -LiteralPath $package -Recurse -File)
$keys = [string[]]@($found | ForEach-Object { (Get-Relative $package $_.FullName) -replace '\\', '/' })
$packaged = [IO.FileInfo[]]$found
[Array]::Sort($keys, $packaged, [StringComparer]::Ordinal)
foreach ($file in $packaged) {
    $rel = Get-Relative $package $file.FullName
    if ($file.Extension -notin $allowed) { $findings.Add("$rel`: file type $($file.Extension) is not allowed") }
    $bytes = [IO.File]::ReadAllBytes($file.FullName)
    $views = @()
    if ($file.Extension -ne '.png') { $views += $latin1.GetString($bytes) }
    if ($file.Extension -in '.dll', '.dat') { $views += [Text.Encoding]::Unicode.GetString($bytes) }
    $rules = $strict
    if ($file.Extension -in '.json', '.tsv', '.md', '.dll') { $rules = $textRules }
    if ($file.Extension -eq '.png') {
        # Only a PNG's ancillary chunks can carry text; the pixel data is compressed.
        $pos = 8
        while ($pos + 8 -le $bytes.Length) {
            $length = ([int]$bytes[$pos] -shl 24) -bor ([int]$bytes[$pos + 1] -shl 16) -bor ([int]$bytes[$pos + 2] -shl 8) -bor [int]$bytes[$pos + 3]
            $type = [Text.Encoding]::ASCII.GetString($bytes, $pos + 4, 4)
            if ($type -cin 'tEXt', 'zTXt', 'iTXt', 'eXIf', 'iCCP') {
                $findings.Add("$rel`: PNG $type chunk: " + $latin1.GetString($bytes, $pos + 8, [Math]::Min($length, 120)))
            }
            $pos += 12 + $length
            if ($type -ceq 'IEND') { break }
        }
    }
    if ($file.Extension -eq '.dll') {
        if ($views[0].Contains('RSDS') -or $views[0] -match '(?i)\.pdb\b') { $findings.Add("$rel`: carries a debug (PDB) reference") }
    }
    foreach ($rule in $rules.GetEnumerator()) {
        foreach ($view in $views) {
            $hit = [regex]::Match($view, $rule.Value)
            if ($hit.Success) { $findings.Add("$rel`: $($rule.Key) '$($hit.Value)'"); break }
        }
    }
    if ($rel -match '(?i)\.(cfg|pdb)$|\\config\\') { $findings.Add("$rel`: config or debug file") }
}
$top = @(Get-ChildItem -LiteralPath $package | ForEach-Object { $_.Name } | Sort-Object) -join ','
$pluginDirs = @(Get-ChildItem -LiteralPath $pluginsRoot -Directory | ForEach-Object { $_.Name }) -join ','
$expectedTop = (@('BepInEx', $ReadmeName, $CreditsName) | Sort-Object) -join ','
if ($top -ne $expectedTop) { $findings.Add("package root holds $top") }
if ($pluginDirs -ne 'ByzantinePreview,ByzantineUnits') { $findings.Add("package plugins are $pluginDirs") }
if ($findings.Count -gt 0) { throw "Audit failed:`n  " + ($findings -join "`n  ") }
Write-Host "Audit passed: $($packaged.Count) files; no local paths, personal data, debug data, config files or PNG text chunks."

$zipPath = Join-Path $out $zipName
$lines = New-Object System.Collections.Generic.List[string]
$zip = [IO.Compression.ZipFile]::Open($zipPath, [IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($file in $packaged) {
        $entryName = (Get-Relative $package $file.FullName) -replace '\\', '/'
        $entry = $zip.CreateEntry($entryName, [IO.Compression.CompressionLevel]::Optimal)
        $entry.LastWriteTime = $commitDate
        $reader = [IO.File]::OpenRead($file.FullName)
        $writer = $entry.Open()
        try { $reader.CopyTo($writer) } finally { $writer.Dispose(); $reader.Dispose() }
        $lines.Add(('{0}  {1,10}  {2}' -f (Get-Sha $file.FullName), $file.Length, $entryName))
    }
}
finally { $zip.Dispose() }
$check = [IO.Compression.ZipFile]::OpenRead($zipPath)
try {
    if ($check.Entries.Count -ne $packaged.Count) { throw "The zip holds $($check.Entries.Count) entries, expected $($packaged.Count)." }
    $sha = [Security.Cryptography.SHA256]::Create()
    foreach ($entry in $check.Entries) {
        $stream = $entry.Open()
        try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') } finally { $stream.Dispose() }
        if ($hash -ne (Get-Sha (Join-Path $package ($entry.FullName -replace '/', '\')))) { throw "Zip entry $($entry.FullName) does not match the package." }
    }
}
finally { $check.Dispose() }
$zipSha = Get-Sha $zipPath
$zipBytes = (Get-Item -LiteralPath $zipPath).Length
$unpackedBytes = ($packaged | Measure-Object -Property Length -Sum).Sum
Write-Text (Join-Path $out 'FILES.txt') (($lines -join "`n") + "`n")

$notes = New-Object System.Collections.Generic.List[string]
$notes.Add('Dev build for volunteer testers, unverified in game.')
$notes.Add('')
$notes.Add('| Plugin | Version | Built from commit |')
$notes.Add('|---|---|---|')
foreach ($p in $plugins) { $notes.Add("| $($p.Name) | $($p.Version) | ``$($p.Commit)`` |") }
$notes.Add('')
foreach ($line in @($pins | ForEach-Object { if ($_.notes) { $_.notes } else { $_.reason } } | Select-Object -Unique)) { $notes.Add("- $line") }
$notes.Add("- Needs BepInEx 5 and the SHCDE Script Extender $seVersion. Install, test and bug-report steps are in the README.")
$notes.Add('- Byzantine units are placed in the Map Editor only; the Imperial Garrison is not in this build.')
$notes.Add("- Third-party models and their licences: see CREDITS.md.")
$notes.Add('')
$notes.Add('Team colour (mask pixels with red above zero):')
$notes.Add('')
$notes.Add('| Atlas | Pixels |')
$notes.Add('|---|---|')
foreach ($t in $teamColour) { $notes.Add(("| {0} | {1:N0} |" -f ($t.Atlas -replace '^[^/]+/units/', ''), $t.Red)) }
$notes.Add('')
$notes.Add("``$zipName`` SHA-256: ``$zipSha``")
Write-Text (Join-Path $out 'RELEASE_NOTES.md') (($notes -join "`n") + "`n")

$info = [ordered]@{
    release = $tag; zip = $zipName; zipBytes = $zipBytes; zipSha256 = $zipSha; files = $packaged.Count; unpackedBytes = $unpackedBytes
    commit = $commitHash; previewCommit = $previewHash; commitDate = $commitDate.ToString('o'); scriptExtender = $seVersion; bepInEx = $bepInExVersion
    plugins = @($plugins | ForEach-Object { [ordered]@{ name = $_.Name; version = $_.Version; commit = $_.Commit; files = $_.Files; lastChange = $_.LastChange; offlineChecks = $_.Checks } })
    hopliteTracks = @($HopliteTracks); cataphractCoats = $catCoats; borderRiderCoats = $riderCoats; varangianVoices = $varangianVoices; sentinelVoices = $sentinelVoices; vanguardVoices = $vanguardVoices; borderRiderVoices = $borderRiderVoices; iconBearerVoices = $iconBearerVoices; fireSiphonerVoices = $fireSiphonerVoices; cataphractVoices = $cataphractVoices; readmeInZip = $ReadmeName; creditsInZip = $CreditsName
    liveArtCopied = @($export.Copied); pinnedFrom = $(if ($pins) { $pinSet.release } else { $null }); pinnedFiles = @($export.Pinned); atlasesVerified = $export.Atlases
    reviewedArtFiles = $art.Count; models = [ordered]@{}; teamColour = @($teamColour | ForEach-Object { [ordered]@{ atlas = $_.Atlas; red = $_.Red; manifest = $_.Manifest } })
    leftOut = @(@('SpearAudio\SpearImpacts.dat', 'StrongholdStaticPreview') + $(if (-not $riderCoats) { 'units\BorderRider\coats' }) +
        $(if (-not $varangianVoices) { 'VarangianVoices.dat' }) + $(if (-not $sentinelVoices) { 'SentinelVoices.dat' }) +
        $(if (-not $vanguardVoices) { 'VanguardVoices.dat' }) + $(if (-not $borderRiderVoices) { 'BorderRiderVoices.dat' }) +
        $(if (-not $iconBearerVoices) { 'IconBearerVoices.dat' }) + $(if (-not $fireSiphonerVoices) { 'FireSiphonerVoices.dat' }) +
        $(if (-not $cataphractVoices) { 'CataphractVoices.dat' }) | Where-Object { $_ })
}
foreach ($model in ($modelUse.Keys | Sort-Object)) { $info.models[$model] = @($modelUse[$model]).Count }
Write-Text (Join-Path $out 'build-info.json') ($info | ConvertTo-Json -Depth 6)

Write-Host ''
Write-Host ("{0}: {1} files, {2:N1} MB zipped ({3:N1} MB unpacked), SHA-256 {4}" -f $zipName, $packaged.Count, ($zipBytes / 1MB), ($unpackedBytes / 1MB), $zipSha)
foreach ($p in $plugins) { Write-Host ("  {0} {1}: {2} files; offline checks {3}" -f $p.Name, $p.Version, $p.Files, $p.Checks) }
foreach ($t in $teamColour) { Write-Host ("  team colour {0,10:N0} px  {1}" -f $t.Red, $t.Atlas) }
Write-Host "Output: $out"
Write-Host 'The game folder was only read. The game was not started.'
