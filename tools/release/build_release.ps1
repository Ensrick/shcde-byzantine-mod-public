<#
.SYNOPSIS
    Builds the dev package for volunteer testers (one zip for the public, builds-only repo
    Ensrick/shcde-byzantine-mod-builds) from one commit of this repo. Never writes to the game
    folder, never starts the game, never deletes anything.

.DESCRIPTION
    1. Exports -Commit with git archive into a new run folder under -WorkRoot (runtime\ plus the
       art files the installers and offline checks read). The unit atlases, the Hoplite voice
       pack and the Border Rider's editor picture are git-ignored build outputs, so they are
       copied from this working tree's runtime\preview\out, and every copied atlas is checked
       against its manifest's SHA-256. The Border Rider and Lord atlases are tracked, so they come
       from the commit. Left out on purpose: the spear-impact pack (no recorded source or
       licence) and the Border Rider coats (built from an uncommitted base atlas).
    2. Adds a Directory.Build.props to the export only (PathMap, no debug information), so the
       DLLs carry no local paths and no PDB is produced.
    3. Makes a staging game root in the run folder with copies of the game's managed assemblies,
       BepInEx core and the Script Extender's top-level files (read from -GamePath, never
       shipped), then runs each plugin's own install.ps1 against it. That builds the plugin
       (a warning fails), runs its offline checks and lays out BepInEx\plugins\<Plugin>\ exactly
       as it would in the game.
    4. Copies the two plugin folders (no config files) into package\ and checks that the editor
       tab and menu pictures are exactly the reviewed set in approved_ui_art.json. Adds the
       tester README and CREDITS, audits every file (file types, so no model files; local paths,
       personal data, debug data, PNG text chunks), and zips it with fixed timestamps into out\,
       next to README.md and CREDITS.md (the public repo's files), RELEASE_NOTES.md, FILES.txt
       and build-info.json.

    StrongholdStaticPreview (the Imperial Garrison add-on) is not packaged: it is not in git,
    its arch sprites come from an image-to-3D model of an unrecorded third-party image, and the
    current Garrison sprite was edited with a stock game screenshot as an input image.

.PARAMETER Version
    Release version without the leading v; the tag is v<Version>.

.PARAMETER Commit
    The commit to build. Default HEAD.

.PARAMETER GamePath
    The installed game, read only: reference assemblies and the Script Extender version.

.PARAMETER WorkRoot
    Where run folders are made. Default: %TEMP%\shcde-byzantine-release.

.PARAMETER HopliteTracks
    Optional Hoplite tracks passed to ByzantinePreview's installer (Alert, Rest, Dig). The
    default, Alert, matches the author's current QA install.

.PARAMETER ReadmeName
    File name of the tester README inside the zip (it lands in the game folder).

.PARAMETER CreditsName
    File name of the credits inside the zip (it lands in the game folder).

.EXAMPLE
    pwsh -NoProfile -ExecutionPolicy Bypass -File tools\release\build_release.ps1
#>
[CmdletBinding()]
param(
    [string]$Version = '0.1.0-dev.1',
    [string]$Commit = 'HEAD',
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [string]$WorkRoot = (Join-Path ([IO.Path]::GetTempPath()) 'shcde-byzantine-release'),
    [ValidateSet('Alert', 'Rest', 'Dig')][string[]]$HopliteTracks = @('Alert'),
    [string]$ReadmeName = 'Byzantine-mod-README.md',
    [string]$CreditsName = 'Byzantine-mod-CREDITS.md'
)
$ErrorActionPreference = 'Stop'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$tag = "v$Version"
$zipName = "shcde-byzantine-mod-dev-$tag.zip"
$buildsRepo = 'Ensrick/shcde-byzantine-mod-builds'
$managedRel = 'Stronghold Crusader Definitive Edition_Data\Managed'

function Get-Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
function Get-Relative([string]$root, [string]$path) { $path.Substring($root.TrimEnd('\').Length + 1) }
function Write-Text([string]$path, [string]$text) { [IO.File]::WriteAllText($path, $text, $Utf8NoBom) }
function Invoke-Git([string[]]$arguments) {
    $output = & git -C $repo @arguments
    if ($LASTEXITCODE -ne 0) { throw "git $($arguments -join ' ') failed." }
    $output
}
function Copy-Tree([string]$from, [string]$to, [switch]$Verify) {
    foreach ($file in (Get-ChildItem -LiteralPath $from -Recurse -File)) {
        $destination = Join-Path $to (Get-Relative $from $file.FullName)
        New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
        Copy-Item -LiteralPath $file.FullName -Destination $destination
        if ($Verify -and (Get-Sha $file.FullName) -ne (Get-Sha $destination)) { throw "$($file.FullName) changed while it was copied." }
    }
}

# 0. Resolve inputs --------------------------------------------------------------------------------
$game = [IO.Path]::GetFullPath($GamePath).TrimEnd('\')
$extenderInfo = Join-Path $game 'BepInEx\plugins\000shcdese\info.json'
if (-not (Test-Path -LiteralPath $extenderInfo)) { throw "No Script Extender in $game." }
$seVersion = (Get-Content -LiteralPath $extenderInfo -Raw | ConvertFrom-Json).Version
$bepInExVersion = (Get-Item -LiteralPath (Join-Path $game 'BepInEx\core\BepInEx.dll')).VersionInfo.FileVersion
$commitHash = (Invoke-Git @('rev-parse', '--verify', "$Commit^{commit}") | Select-Object -First 1).Trim()
$commitDate = [DateTimeOffset]::Parse((Invoke-Git @('show', '-s', '--format=%cI', $commitHash) | Select-Object -First 1).Trim())
$run = Join-Path ([IO.Path]::GetFullPath($WorkRoot)) ("$tag-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
if ($run.StartsWith($game + '\', [StringComparison]::OrdinalIgnoreCase)) { throw '-WorkRoot must be outside the game folder.' }
if (Test-Path -LiteralPath $run) { throw "Run folder already exists: $run" }
$src = Join-Path $run 'src'
$stage = Join-Path $run 'game'
$package = Join-Path $run 'package'
$out = Join-Path $run 'out'
New-Item -ItemType Directory -Path $src, $stage, $package, $out -Force | Out-Null
Write-Host "Release $tag from $commitHash ($($commitDate.ToString('yyyy-MM-dd HH:mm zzz'))) in $run"

# 1. Export the commit, then the git-ignored art from this working tree ----------------------------
$exportPaths = @('runtime', 'art/hoplite/audio', 'art/hoplite/actions/b4/alert.json',
    'art/hoplite/actions/b4_rest_shield/rest.json', 'art/hoplite/actions/b4_dig/dig.json')
$tar = Join-Path $run 'export.tar'
Invoke-Git (@('archive', '--format=tar', '-o', $tar, $commitHash, '--') + $exportPaths) | Out-Null
& tar.exe -xf $tar -C $src
if ($LASTEXITCODE -ne 0) { throw 'Could not unpack the export.' }

$outRel = 'runtime\preview\out'
$liveOut = Join-Path $repo $outRel
$snapshot = New-Object System.Collections.Generic.List[string]
$snapshotSources = @((Join-Path $liveOut 'identity_units')) + @(Get-ChildItem -LiteralPath (Join-Path $liveOut 'units') -Directory |
    Where-Object { $_.Name -cnotin @('BorderRider', 'Lord') } | ForEach-Object { $_.FullName })
foreach ($folder in $snapshotSources) {
    Copy-Tree $folder (Join-Path $src (Get-Relative $repo $folder)) -Verify
    $snapshot.Add((Get-Relative $repo $folder))
}
# Loose git-ignored files: the voice pack (checked by ByzantinePreview's installer against the
# committed WAVs) and the Border Rider's editor picture (a crop of our own render).
foreach ($name in 'audio\HopliteVoices.dat', 'audio\HopliteVoices.json', 'units\BorderRider\button.png') {
    $from = Join-Path $liveOut $name
    $to = Join-Path $src "$outRel\$name"
    New-Item -ItemType Directory -Path (Split-Path $to -Parent) -Force | Out-Null
    Copy-Item -LiteralPath $from -Destination $to
    if ((Get-Sha $from) -ne (Get-Sha $to)) { throw "$name changed while it was copied." }
    $snapshot.Add("$outRel\$name")
}
# Every atlas copied from the live tree must match its own manifest; a torn copy of an atlas that
# another agent is rewriting fails here.
$atlasCount = 0
foreach ($manifestFile in (Get-ChildItem -LiteralPath (Join-Path $src $outRel) -Recurse -File -Filter 'manifest.json')) {
    $folder = $manifestFile.DirectoryName
    $m = Get-Content -LiteralPath $manifestFile.FullName -Raw | ConvertFrom-Json
    if (-not $m.pages) { continue }
    $label = Get-Relative $src $folder
    foreach ($page in $m.pages) {
        if ((Get-Sha (Join-Path $folder $page.name)) -ne $page.sha256.ToUpperInvariant()) { throw "$label\$($page.name) does not match its manifest." }
        if ($page.mask -and (Get-Sha (Join-Path $folder $page.mask)) -ne $page.maskSha256.ToUpperInvariant()) { throw "$label\$($page.mask) does not match its manifest." }
    }
    if ($m.framesSha256 -and (Get-Sha (Join-Path $folder 'frames.tsv')) -ne $m.framesSha256.ToUpperInvariant()) { throw "$label\frames.tsv does not match its manifest." }
    $atlasCount++
}
Write-Host "Exported $($exportPaths -join ', '); copied $($snapshot.Count) git-ignored art sources; $atlasCount atlases match their manifests."

Write-Text (Join-Path $src 'Directory.Build.props') @'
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

# 2. Staging game root: copies of what the builds and checks read, never shipped ------------------
Copy-Tree (Join-Path $game $managedRel) (Join-Path $stage $managedRel)
Copy-Tree (Join-Path $game 'BepInEx\core') (Join-Path $stage 'BepInEx\core')
$stageExtender = Join-Path $stage 'BepInEx\plugins\000shcdese'
New-Item -ItemType Directory -Path $stageExtender, (Join-Path $stage 'BepInEx\config') -Force | Out-Null
Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx\plugins\000shcdese') -File |
    Where-Object { $_.Extension -eq '.dll' -or $_.Name -eq 'info.json' } |
    ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $stageExtender $_.Name) }

# 3. Each plugin's own installer, against the staging root --------------------------------------
& (Join-Path $src 'runtime\units\install.ps1') -GamePath $stage
& (Join-Path $src 'runtime\preview\install.ps1') -GamePath $stage -Units @('Hoplite', 'BorderRider') -HopliteTracks $HopliteTracks

$plugins = @(
    [pscustomobject]@{ Name = 'ByzantineUnits'; Record = Join-Path $src 'runtime\units\installed.json'; Dir = 'runtime/units' },
    [pscustomobject]@{ Name = 'ByzantinePreview'; Record = Join-Path $src 'runtime\preview\installed.json'; Dir = 'runtime/preview' }
)
foreach ($p in $plugins) {
    $record = Get-Content -LiteralPath $p.Record -Raw | ConvertFrom-Json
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
    $p | Add-Member -NotePropertyName Units -NotePropertyValue $record.units
    $p | Add-Member -NotePropertyName Checks -NotePropertyValue $record.validation.offlineChecks
    $p | Add-Member -NotePropertyName LastChange -NotePropertyValue ((Invoke-Git @('log', '-1', '--format=%H', $commitHash, '--', $p.Dir)) | Select-Object -First 1)
}
$unitsPlugin = $plugins[0]
$previewPlugin = $plugins[1]
$catCoats = Test-Path -LiteralPath (Join-Path $package 'BepInEx\plugins\ByzantineUnits\units\Cataphract\coats')
$alertTrack = Test-Path -LiteralPath (Join-Path $package 'BepInEx\plugins\ByzantinePreview\units\Hoplite\body_pikeman_alert')

# 4. Approved editor art, README and credits, audit, zip -----------------------------------------
# Only reviewed tab and menu pictures may ship; a new or changed one needs its provenance recorded
# in approved_ui_art.json first.
$approved = (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'approved_ui_art.json') -Raw | ConvertFrom-Json).files
$uiArt = Join-Path $package 'BepInEx\plugins\ByzantineUnits\assets'
$uiProblems = @()
foreach ($png in (Get-ChildItem -LiteralPath $uiArt -File)) {
    $expected = $approved.PSObject.Properties[$png.Name]
    $actual = Get-Sha $png.FullName
    if (-not $expected) { $uiProblems += "$($png.Name) is not in the approved set (SHA-256 $actual)" }
    elseif ($actual -ne $expected.Value) { $uiProblems += "$($png.Name) differs from the approved picture (SHA-256 now $actual)" }
}
foreach ($name in $approved.PSObject.Properties.Name) {
    if (-not (Test-Path -LiteralPath (Join-Path $uiArt $name))) { $uiProblems += "$name is missing" }
}
if ($uiProblems) { throw "The editor tab and menu art is not the approved set (tools\release\approved_ui_art.json):`n  " + ($uiProblems -join "`n  ") }
Write-Host "Editor tab and menu art: all $(@($approved.PSObject.Properties).Count) pictures match the approved set."

$extraSteps = @()
if ($catCoats) {
    $extraSteps += "9. Cataphracts come in four horse colours (bay, black, iron grey and chestnut). Every four`n" +
        '   Cataphracts a player gets use each colour once, in a shuffled order.'
}
if ($alertTrack) { $extraSteps += "$(9 + $extraSteps.Count). Idle Hoplites should look to the right and then to the left (their alert idle)." }
$values = [ordered]@{
    RELEASE = $tag; ZIP = $zipName; README_NAME = $ReadmeName; CREDITS_NAME = $CreditsName
    UNITS_VERSION = $unitsPlugin.Version; PREVIEW_VERSION = $previewPlugin.Version
    SE_VERSION = $seVersion; BEPINEX_VERSION = $bepInExVersion
    SE_RELEASE_URL = "https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/releases/v$seVersion"
    ISSUES_URL = "https://github.com/$buildsRepo/issues"
    EXTRA_TEST_STEPS = $(if ($extraSteps) { ($extraSteps -join "`n") + "`n" } else { '' })
}
# The same text goes into the zip (under the names above) and to the public repo.
$docs = @(
    [pscustomobject]@{ Source = 'TESTER_README.md'; InZip = $ReadmeName; InRepo = 'README.md' },
    [pscustomobject]@{ Source = 'CREDITS.md'; InZip = $CreditsName; InRepo = 'CREDITS.md' }
)
foreach ($doc in $docs) {
    $text = (Get-Content -LiteralPath (Join-Path $PSScriptRoot $doc.Source) -Raw) -replace "`r`n", "`n"
    foreach ($key in $values.Keys) { $text = $text.Replace('{{' + $key + '}}', [string]$values[$key]) }
    if ($text -match '\{\{[A-Z_]+\}\}') { throw "Unfilled placeholder in $($doc.Source): $($Matches[0])" }
    if ($text -match "[\u2013\u2014]") { throw "$($doc.Source) contains an en or em dash." }
    Write-Text (Join-Path $package $doc.InZip) $text
    Write-Text (Join-Path $out $doc.InRepo) $text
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
$pluginDirs = @(Get-ChildItem -LiteralPath (Join-Path $package 'BepInEx\plugins') -Directory | ForEach-Object { $_.Name }) -join ','
$expectedTop = (@('BepInEx', $ReadmeName, $CreditsName) | Sort-Object) -join ','
if ($top -ne $expectedTop) { $findings.Add("package root holds $top") }
if ($pluginDirs -ne 'ByzantinePreview,ByzantineUnits') { $findings.Add("package plugins are $pluginDirs") }
if ($findings.Count -gt 0) { throw "Audit failed:`n  " + ($findings -join "`n  ") }
Write-Host "Audit passed: $($packaged.Count) files; no local paths, personal data, debug data, config files or PNG text chunks."

Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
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

Write-Text (Join-Path $out 'RELEASE_NOTES.md') @"
Dev build for volunteer testers, unverified in game.

| Plugin | Version | Built from commit |
|---|---|---|
| ByzantineUnits | $($unitsPlugin.Version) | ``$commitHash`` |
| ByzantinePreview | $($previewPlugin.Version) | ``$commitHash`` |

- Needs BepInEx 5 and the SHCDE Script Extender $seVersion. Install, test and bug-report steps are in the README.
- Byzantine units are placed in the Map Editor only; the Imperial Garrison is not in this build.
- ``$zipName`` SHA-256: ``$zipSha``
"@

$info = [ordered]@{
    release = $tag; zip = $zipName; zipBytes = $zipBytes; zipSha256 = $zipSha; files = $packaged.Count; unpackedBytes = $unpackedBytes
    commit = $commitHash; commitDate = $commitDate.ToString('o'); scriptExtender = $seVersion; bepInEx = $bepInExVersion
    plugins = @($plugins | ForEach-Object { [ordered]@{ name = $_.Name; version = $_.Version; files = $_.Files; lastChange = $_.LastChange; offlineChecks = $_.Checks } })
    hopliteTracks = @($HopliteTracks); cataphractCoats = $catCoats; readmeInZip = $ReadmeName; creditsInZip = $CreditsName
    approvedUiArt = @($approved.PSObject.Properties).Count
    liveArtCopied = @($snapshot); atlasesVerified = $atlasCount
    leftOut = @('SpearAudio\SpearImpacts.dat', 'units\BorderRider\coats', 'StrongholdStaticPreview')
}
Write-Text (Join-Path $out 'build-info.json') ($info | ConvertTo-Json -Depth 6)

Write-Host ''
Write-Host ("{0}: {1} files, {2:N1} MB zipped ({3:N1} MB unpacked), SHA-256 {4}" -f $zipName, $packaged.Count, ($zipBytes / 1MB), ($unpackedBytes / 1MB), $zipSha)
foreach ($p in $plugins) { Write-Host ("  {0} {1}: {2} files; offline checks {3}" -f $p.Name, $p.Version, $p.Files, $p.Checks) }
Write-Host "Output: $out"
Write-Host 'The game folder was only read. The game was not started.'
