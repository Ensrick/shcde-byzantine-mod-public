<#
.SYNOPSIS
    Installs the Byzantine animation preview into the local game. Never starts the game.

.DESCRIPTION
    1. Refuses while the game is running.
    2. Builds the plugin in Release from scratch (a warning fails the install) and runs the offline
       checks in checks\ (game members, Script Extender, references, unit pages).
    3. Moves an earlier preview install (BepInEx\plugins\ByzantinePreview) into
       backups\<stamp>-install\ (nothing is deleted), then copies in the DLL, info.json and each
       unit's pages from out\units\, checking every file's SHA-256. If a copy fails, the new folder
       is moved aside and the earlier install is moved back.
    4. Creates BepInEx\config\ByzantinePreview.cfg with only exact-tagged appearances on,
       only when it is missing.
       An existing config (the author's settings) is left as it is.
    5. Checks that no other file under BepInEx\plugins or BepInEx\config changed, and records the
       install in installed.json.
    Undo with rollback.ps1.

.PARAMETER GamePath
    The game folder. Default: the Steam install on C:.

.PARAMETER Units
    Units to install (folder names under out\units). Lord and BorderRider may be added
    to Hoplite after their private atlases pass validation. The default remains Hoplite.

.PARAMETER HopliteTracks
    Optional exact-Hoplite visual tracks to install for separate QA: Alert, Rest, and/or Dig.
    The default omits all three. Each selected track must match the main body's scale and
    team-mask strength; unselected tracks are never copied. An omission that would remove an
    installed track is refused unless -AllowHopliteArtChange is passed deliberately.

.PARAMETER AllowHopliteArtChange
    Explicitly permit this full install to replace or remove currently installed Hoplite art.
    Without this switch, the install refuses before any game files move if staged art differs
    from the installed receipt or a private Hoplite track would be omitted.

.EXAMPLE
    pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\install.ps1
#>
[CmdletBinding()]
param(
    [string]$GamePath,
    [string[]]$Units,
    [string[]]$HopliteTracks,
    [switch]$AllowHopliteArtChange
)
$ErrorActionPreference = 'Stop'
# This historical route copies PNG art and cannot deploy the owning DDS provider.
throw 'The Preview PNG installer is retired for DDS. See runtime/preview/DDS_OWNING_BUILD.md; deployment requires the committed DDS release transaction and coordinated dependency cohort.'
. (Join-Path $PSScriptRoot 'common.ps1')
. (Join-Path $PSScriptRoot 'install_guard.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$preview = $PSScriptRoot
$repo = Split-Path (Split-Path $preview -Parent) -Parent

function New-DefaultConfig([string]$version, $catalog) {
    # The same layout BepInEx writes; the plugin rewrites it with its own text at the first start.
    $nl = "`r`n"
    $text = "## Settings file was created by plugin Byzantine animation preview v$version$nl## Plugin GUID: ByzantinePreview$nl$nl"
    $text += "[General]$nl$nl## Master switch. false = every unit keeps its stock sprites. Takes effect at the next game start.$nl"
    $text += "# Setting type: Boolean$nl# Default value: true${nl}Enabled = true$nl$nl[Units]$nl"
    foreach ($unit in $catalog) {
        $isHoplite = $unit.Name -ceq 'Hoplite'
        $isBorderRider = $unit.Name -ceq 'BorderRider'
        if ($isHoplite) {
            $text += "$nl## Draw the Hoplite only on exact-tagged Hoplite units. Takes effect at the next game start.$nl"
        } elseif ($isBorderRider) {
            $text += "$nl## Draw the Border Rider only on exact-tagged Garrison purchases or editor placements; Horse Archers stay stock.$nl"
        } else {
            $text += "$nl## $($unit.Name) is withheld until it has an exact unit identity route; ordinary $($unit.Carrier) keep stock art.$nl"
        }
        $value = if ($isHoplite -or $isBorderRider) { 'true' } else { 'false' }
        $text += "# Setting type: Boolean$nl# Default value: $value$nl$($unit.Name) = $value$nl"
    }
    $text += "$nl[Lord]$nl$nl## Use a complete private Byzantine Lord atlas for exact tagged Lords only.$nl"
    $text += "# Setting type: Boolean$nl# Default value: true${nl}PrivateAppearance = true$nl"
    $text += "$nl## The player's ninth Lord appearance choice. Native LordType remains 0-7.$nl"
    $text += "# Setting type: Boolean$nl# Default value: false${nl}PlayerByzantineAppearance = false$nl"
    $text + $nl
}

Assert-GameClosed
$paths = Get-PreviewPaths $GamePath
$extenderInfo = Join-Path $paths.Plugins '000shcdese\info.json'
if (-not (Test-Path -LiteralPath $extenderInfo)) { throw "The Script Extender is not installed: $extenderInfo is missing." }
$extenderVersion = (Get-Content -LiteralPath $extenderInfo -Raw | ConvertFrom-Json).Version

# 1. Build from scratch and run the offline checks ------------------------------------------------
Write-Host 'Building the plugin (Release, warnings are errors)...'
$build = Invoke-Native 'dotnet' @('build', (Join-Path $preview 'ByzantinePreview.csproj'), '-c', 'Release', '-nologo',
    '--no-incremental', "-p:GameDir=$($paths.Game)")
if ($build.ExitCode -ne 0) { throw "The plugin build failed:`n$($build.Output)" }
if ($build.Output -notmatch '(?m)^\s*0 Warning\(s\)') { throw "The plugin build reported warnings:`n$($build.Output)" }
Write-Host 'Running the offline checks...'
$checksBuild = Invoke-Native 'dotnet' @('build', (Join-Path $preview 'checks\PreviewChecks.csproj'), '-c', 'Release', '-nologo', '--no-incremental')
if ($checksBuild.ExitCode -ne 0 -or $checksBuild.Output -notmatch '(?m)^\s*0 Warning\(s\)') {
    throw "The checks build failed or warned:`n$($checksBuild.Output)"
}
$checks = Invoke-Native 'dotnet' @((Join-Path $preview 'checks\bin\Release\net9.0\PreviewChecks.dll'), $paths.Game, $preview)
if ($checks.ExitCode -ne 0 -or $checks.Output -notmatch 'ALL CHECKS PASSED') { throw "The offline checks failed:`n$($checks.Output)" }
$passed = ([regex]::Matches($checks.Output, '(?m)^PASS ')).Count

$info = Get-Content -LiteralPath (Join-Path $preview 'info.json') -Raw | ConvertFrom-Json
$pluginVersion = [regex]::Match($checks.Output, 'BepInPlugin\(ByzantinePreview, ([0-9.]+)\)').Groups[1].Value
if ($pluginVersion -ne $info.Version) { throw "Version mismatch: the plugin says '$pluginVersion', info.json says '$($info.Version)'." }
$catalogSource = Get-Content -LiteralPath (Join-Path $preview 'src\PreviewCatalog.cs') -Raw
$catalog = @([regex]::Matches($catalogSource, 'new PreviewUnit\("(\w+)", "([^"]+)"') |
    ForEach-Object { [pscustomobject]@{ Name = $_.Groups[1].Value; Carrier = $_.Groups[2].Value } })
if ($catalog.Count -eq 0) { throw 'Could not read the unit list from src\PreviewCatalog.cs.' }

# 2. Plan the files -------------------------------------------------------------------------------
$unitsRoot = Join-Path $preview 'out\units'
$available = @()
if (Test-Path -LiteralPath $unitsRoot) { $available = @(Get-ChildItem -LiteralPath $unitsRoot -Directory | ForEach-Object { $_.Name }) }
if (-not $Units) { $Units = @('Hoplite') }
if (@($Units).Count -eq 0) { throw "No unit pages in $unitsRoot. Build them first with tools\build_preview_assets.py." }
foreach ($unit in $Units) {
    if ($unit -cne 'Hoplite' -and $unit -cne 'Lord' -and $unit -cne 'BorderRider') {
        throw "'$unit' cannot be installed until it has an exact identity route."
    }
    if ($available -notcontains $unit) { throw "No built pages for '$unit' in $unitsRoot." }
    if (-not ($catalog | Where-Object { $_.Name -ceq $unit })) { throw "'$unit' is not a unit in src\PreviewCatalog.cs." }
}
if ($Units -cnotcontains 'Hoplite') { throw 'Optional Lord/BorderRider packages currently require Hoplite in -Units.' }
foreach ($track in $HopliteTracks) {
    if ($track -cne 'Alert' -and $track -cne 'Rest' -and $track -cne 'Dig') {
        throw "Unknown Hoplite track '$track'; choose Alert, Rest, or Dig."
    }
}
if ($HopliteTracks) {
    $hopliteMainManifestPath = Join-Path $unitsRoot 'Hoplite\body_pikeman\manifest.json'
    if (-not (Test-Path -LiteralPath $hopliteMainManifestPath)) { throw 'Hoplite main atlas is missing.' }
    $hopliteMainManifest = Get-Content -LiteralPath $hopliteMainManifestPath -Raw | ConvertFrom-Json
    foreach ($track in $HopliteTracks) {
        $folderName = switch -CaseSensitive ($track) {
            'Alert' { 'body_pikeman_alert' }
            'Rest' { 'body_pikeman_rest' }
            'Dig' { 'body_pikeman_dig' }
        }
        $trackManifestPath = Join-Path $unitsRoot "Hoplite\$folderName\manifest.json"
        if (-not (Test-Path -LiteralPath $trackManifestPath)) { throw "Hoplite $track atlas is missing." }
        $trackManifest = Get-Content -LiteralPath $trackManifestPath -Raw | ConvertFrom-Json
        if ([double]$trackManifest.spriteScale -ne [double]$hopliteMainManifest.spriteScale -or
            [double]$trackManifest.teamMaskStrength -ne [double]$hopliteMainManifest.teamMaskStrength -or
            [long]$trackManifest.teamMaskRedPixels -le 0) {
            throw "Hoplite $track atlas does not match the main body's scale and team colour."
        }
        if ($track -ceq 'Dig' -and
            ($trackManifest.file -cne $folderName -or [int]$trackManifest.normal -ne 120 -or
             [int]$trackManifest.alternate -ne 0 -or [int]$trackManifest.framesFrom.dig_private -ne 120)) {
            throw 'Hoplite Dig must be the complete 120-frame private atlas.'
        }
    }
}

$plan = New-Object System.Collections.Generic.List[object]
function Add-ToPlan([string]$source, [string]$relative) {
    $plan.Add([pscustomobject]@{ path = $relative; sha256 = (Get-Sha $source); bytes = (Get-Item -LiteralPath $source).Length; source = $source })
}
Add-ToPlan (Join-Path $preview 'bin\Release\net481\ByzantinePreview.dll') 'ByzantinePreview.dll'
Add-ToPlan (Join-Path $preview 'info.json') 'info.json'
# The old F9/F10/F11 Lua preview hotkeys created ordinary carrier units without
# Byzantine identities. Do not ship them in a separate-unit build.
$voicePack = Join-Path $preview 'out\audio\HopliteVoices.dat'
if (-not (Test-Path -LiteralPath $voicePack)) { throw "Hoplite voice pack is missing: $voicePack" }
$voiceManifestPath = Join-Path $preview 'out\audio\HopliteVoices.json'
if (-not (Test-Path -LiteralPath $voiceManifestPath)) { throw "Hoplite voice manifest is missing: $voiceManifestPath" }
$voiceManifest = Get-Content -LiteralPath $voiceManifestPath -Raw | ConvertFrom-Json
if ($voiceManifest.containerSHA256 -ne (Get-Sha $voicePack)) {
    throw 'Hoplite voice pack does not match its manifest; rebuild it from the current WAV files.'
}
if ([int]$voiceManifest.clips -ne 27 -or @($voiceManifest.entries).Count -ne 27) {
    throw 'Hoplite voice pack must contain the 27 approved clips, without a victory line.'
}
foreach ($entry in $voiceManifest.entries) {
    if ($entry.name -notmatch '^Hoplite_[A-Za-z0-9]+\.wav$' -or $entry.name -match 'Victory') {
        throw "Unexpected Hoplite voice entry '$($entry.name)'."
    }
    $wavPath = Join-Path $repo (Join-Path 'art\hoplite\audio' $entry.name)
    if (-not (Test-Path -LiteralPath $wavPath) -or $entry.sha256 -ne (Get-Sha $wavPath)) {
        throw "Hoplite voice pack is stale for '$($entry.name)'; rebuild it from the current WAV files."
    }
}
Add-ToPlan $voicePack 'HopliteAudio\HopliteVoices.dat'
$riderVoicePack = Join-Path $preview 'out\audio\BorderRiderVoices.dat'
if (Test-Path -LiteralPath $riderVoicePack) {
    $riderVoiceManifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($riderVoicePack, '.json')) -Raw | ConvertFrom-Json
    if ([int]$riderVoiceManifest.clips -notin @(19, 20) -or
        @($riderVoiceManifest.entries).Count -ne [int]$riderVoiceManifest.clips -or
        $riderVoiceManifest.containerSHA256 -ine (Get-Sha $riderVoicePack)) {
        throw 'Border Rider voice bank differs from its verified manifest.'
    }
    Add-ToPlan $riderVoicePack 'BorderRiderVoices.dat'
}
$spearPack = Join-Path $preview 'out\audio\SpearImpacts.dat'
$spearManifestPath = Join-Path $preview 'out\audio\SpearImpacts.json'
if (Test-Path -LiteralPath $spearPack) {
    if (-not (Test-Path -LiteralPath $spearManifestPath)) { throw "Spear impact manifest is missing: $spearManifestPath" }
    $spearManifest = Get-Content -LiteralPath $spearManifestPath -Raw | ConvertFrom-Json
    if ($spearManifest.pack_sha256.ToUpperInvariant() -ne (Get-Sha $spearPack) -or
        [long]$spearManifest.pack_size -ne (Get-Item -LiteralPath $spearPack).Length -or
        @($spearManifest.clips).Count -ne 4) {
        throw 'Spear impact pack does not match its four-clip QA manifest.'
    }
    Add-ToPlan $spearPack 'SpearAudio\SpearImpacts.dat'
}
$unitSummaries = @()
$hasTeamBase = $false
foreach ($unit in $Units) {
    foreach ($fileDir in (Get-ChildItem -LiteralPath (Join-Path $unitsRoot $unit) -Directory)) {
        # Private Hoplite tracks are included only when explicitly selected for a separate QA pass.
        if ($unit -ceq 'Hoplite' -and $fileDir.Name -cne 'body_pikeman' -and
            -not (($fileDir.Name -ceq 'body_pikeman_alert' -and $HopliteTracks -ccontains 'Alert') -or
                  ($fileDir.Name -ceq 'body_pikeman_rest' -and $HopliteTracks -ccontains 'Rest') -or
                  ($fileDir.Name -ceq 'body_pikeman_dig' -and $HopliteTracks -ccontains 'Dig'))) { continue }
        if ($unit -ceq 'Lord' -and $fileDir.Name -cne 'body_lord') { continue }
        if ($unit -ceq 'BorderRider' -and $fileDir.Name -cne 'body_horse_archer' -and
            $fileDir.Name -cne 'body_horse_archer_top') { continue }
        $manifest = Get-Content -LiteralPath (Join-Path $fileDir.FullName 'manifest.json') -Raw | ConvertFrom-Json
        if ($unit -ceq 'Hoplite' -and $fileDir.Name -ceq 'body_pikeman') {
            if (-not $manifest.teamMaskRedPixels -or [long]$manifest.teamMaskRedPixels -le 0) {
                throw 'Hoplite body atlas has no preserved team-colour mask; refusing an uncoloured install.'
            }
            $hasTeamBase = $true
        }
        $unitSummaries += [pscustomobject][ordered]@{
            unit = $unit; file = $fileDir.Name; frames = $manifest.normal; inBetweens = $manifest.alternate
            pages = @($manifest.pages).Count; source = $manifest.source
            framesFrom = $manifest.framesFrom
            replacements = $(if ($manifest.replacements) { @($manifest.replacements) } else { @() })
        }
        $files = Get-ChildItem -LiteralPath $fileDir.FullName -File |
            Where-Object { $_.Name -match '^(page\d+(_m)?\.png|frames\.tsv|manifest\.json)$' } | Sort-Object Name
        foreach ($file in $files) { Add-ToPlan $file.FullName ('units\{0}\{1}\{2}' -f $unit, $fileDir.Name, $file.Name) }
    }
    # the Map Editor button's picture (tools\make_button_icons.py), made from the unit's own frames
    $button = Join-Path (Join-Path $unitsRoot $unit) 'button.png'
    if (Test-Path -LiteralPath $button) { Add-ToPlan $button ('units\{0}\button.png' -f $unit) }
    if ($unit -ceq 'Lord') {
        $portrait = Join-Path (Join-Path $unitsRoot $unit) 'portrait.png'
        if (-not (Test-Path -LiteralPath $portrait)) { throw "Lord Options portrait is missing: $portrait" }
        Add-ToPlan $portrait 'units\Lord\portrait.png'
    }
}
if ($Units -ccontains 'BorderRider') {
    $baseHorse = Join-Path $unitsRoot 'BorderRider\body_horse_archer'
    $baseHorseManifest = Get-Content -LiteralPath (Join-Path $baseHorse 'manifest.json') -Raw | ConvertFrom-Json
    $baseHorseManifestHash = Get-Sha (Join-Path $baseHorse 'manifest.json')
    $coatRoot = Join-Path $unitsRoot 'BorderRider\coats'
    if (Test-Path -LiteralPath $coatRoot) {
        foreach ($coat in @('Bay','Black','IronGrey','Chestnut')) {
            $atlas = Join-Path $coatRoot "$coat\body_horse_archer"
            if (-not (Test-Path -LiteralPath $atlas)) { throw "Border Rider coat set is incomplete: $coat is missing." }
            $manifest = Get-Content -LiteralPath (Join-Path $atlas 'manifest.json') -Raw | ConvertFrom-Json
            if ($manifest.unit -cne 'BorderRider' -or $manifest.file -cne 'body_horse_archer' -or
                $manifest.horseCoat.name -cne $coat -or
                $manifest.horseCoat.sourceAtlasSha256 -cne $baseHorseManifestHash -or
                [int]$manifest.frames -ne [int]$baseHorseManifest.frames -or
                $manifest.framesSha256 -cne $baseHorseManifest.framesSha256 -or
                @($manifest.pages).Count -ne @($baseHorseManifest.pages).Count) {
                throw "Border Rider coat $coat differs from the exact base slot table."
            }
            for ($i = 0; $i -lt @($manifest.pages).Count; $i++) {
                $page = $manifest.pages[$i]
                $basePage = $baseHorseManifest.pages[$i]
                if ([int]$page.width -ne [int]$basePage.width -or [int]$page.height -ne [int]$basePage.height -or
                    $page.maskSha256 -cne $basePage.maskSha256 -or $page.name -cne $basePage.name -or
                    $page.mask -cne $basePage.mask) { throw "Border Rider $coat page $i changed geometry or team mask." }
                if ((Get-Sha (Join-Path $atlas $page.name)) -cne $page.sha256 -or
                    (Get-Sha (Join-Path $atlas $page.mask)) -cne $page.maskSha256) {
                    throw "Border Rider $coat page $i failed manifest SHA-256."
                }
                Add-ToPlan (Join-Path $atlas $page.name) "units\BorderRider\coats\$coat\body_horse_archer\$($page.name)"
                Add-ToPlan (Join-Path $atlas $page.mask) "units\BorderRider\coats\$coat\body_horse_archer\$($page.mask)"
            }
            if ((Get-Sha (Join-Path $atlas 'frames.tsv')) -cne $manifest.framesSha256) {
                throw "Border Rider $coat frames.tsv failed manifest SHA-256."
            }
            Add-ToPlan (Join-Path $atlas 'frames.tsv') "units\BorderRider\coats\$coat\body_horse_archer\frames.tsv"
            Add-ToPlan (Join-Path $atlas 'manifest.json') "units\BorderRider\coats\$coat\body_horse_archer\manifest.json"
        }
    }
}
if (-not $hasTeamBase) { throw 'Hoplite body_pikeman atlas is missing.' }
if ($Units -ccontains 'Lord') {
    $lordFiles = @($unitSummaries | Where-Object { $_.unit -ceq 'Lord' } | ForEach-Object { $_.file })
    if ($lordFiles.Count -ne 1 -or $lordFiles[0] -cne 'body_lord') {
        throw 'Lord requires one complete body_lord atlas alongside its Options portrait.'
    }
}
if ($Units -ccontains 'BorderRider') {
    $borderFiles = @($unitSummaries | Where-Object { $_.unit -ceq 'BorderRider' } | ForEach-Object { $_.file })
    if ($borderFiles.Count -ne 2 -or $borderFiles -cnotcontains 'body_horse_archer' -or
        $borderFiles -cnotcontains 'body_horse_archer_top') {
        throw 'BorderRider requires complete body_horse_archer and body_horse_archer_top atlases together.'
    }
}

# 3. Swap the plugin folder -----------------------------------------------------------------------
$previous = Read-Record
Assert-HopliteArtPreserved -Plan $plan -Previous $previous -Target $paths.Target `
    -AllowChange ([bool]$AllowHopliteArtChange)
$hadInstall = Test-Path -LiteralPath $paths.Target
$configExists = Test-Path -LiteralPath $paths.ConfigFile
$configExistedBeforePreview = if ($previous -and $previous.installed) { [bool]$previous.config.existedBeforePreview } else { $configExists }
$git = Invoke-Native 'git' @('-C', $repo, 'rev-parse', 'HEAD')
$gitDirty = Invoke-Native 'git' @('-C', $repo, 'status', '--porcelain', '--', 'runtime/preview', ':!runtime/preview/installed.json')

$before = Get-OthersFingerprint $paths
$backup = New-BackupFolder 'install'
$moved = $null
if ($hadInstall) {
    New-Item -ItemType Directory -Path (Join-Path $backup 'plugins') | Out-Null
    $moved = Join-Path $backup 'plugins\ByzantinePreview'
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
}
catch {
    $failure = $_.Exception.Message
    if (Test-Path -LiteralPath $paths.Target) {
        New-Item -ItemType Directory -Path (Join-Path $backup 'failed') -Force | Out-Null
        Move-Item -LiteralPath $paths.Target -Destination (Join-Path $backup 'failed\ByzantinePreview')
    }
    if ($moved) { Move-Item -LiteralPath $moved -Destination $paths.Target }
    throw "Install failed and was undone (the partial copy is in $backup\failed): $failure"
}

# 4. Config (only when missing) ------------------------------------------------------------------
$configCreated = $false
if (-not $configExists) {
    [IO.File]::WriteAllText($paths.ConfigFile, (New-DefaultConfig $info.Version $catalog), $Utf8NoBom)
    $configCreated = $true
}

# 5. Prove nothing else changed, then record ------------------------------------------------------
$after = Get-OthersFingerprint $paths
$changed = @(Compare-Fingerprint $before $after)
Write-Json (Join-Path $backup 'backup.json') ([ordered]@{
    kind = 'install'; at = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    holds = $(if ($hadInstall) { 'plugins\ByzantinePreview: the preview install that this install replaced' } else { 'nothing: there was no earlier preview install' })
    replacedRecord = $previous
})
$record = [ordered]@{
    schema = 'byzantine_preview_installed/1'
    installed = $true
    name = $info.Name
    version = $info.Version
    installedAt = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
    game = $paths.Game
    scriptExtender = $extenderVersion
    sourceCommit = $git.Output.Trim()
    uncommittedSourceChanges = @($gitDirty.Output -split "`r?`n" | Where-Object { $_ })
    pluginFolder = 'BepInEx\plugins\ByzantinePreview'
    files = @($plan | ForEach-Object { [ordered]@{ path = $_.path; sha256 = $_.sha256; bytes = $_.bytes } })
    units = $unitSummaries
    config = [ordered]@{
        path = 'BepInEx\config\ByzantinePreview.cfg'; createdByThisInstall = $configCreated
        existedBeforePreview = $configExistedBeforePreview; sha256 = (Get-Sha $paths.ConfigFile)
    }
    backup = $backup.Substring($repo.Length + 1)
    replacedEarlierInstall = [bool]$hadInstall
    validation = [ordered]@{
        build = '0 warnings, 0 errors (--no-incremental)'; offlineChecks = "$passed passed, 0 failed"
        otherFilesCompared = $after.Count; otherFilesChanged = $changed
    }
    gameStarted = $false
}
Write-Json $RecordPath $record

$megabytes = [math]::Round((($plan | Measure-Object -Property bytes -Sum).Sum) / 1MB, 1)
Write-Host ("Installed {0} {1}: {2} files ({3} MB) in BepInEx\plugins\ByzantinePreview." -f $info.Name, $info.Version, $plan.Count, $megabytes)
foreach ($u in $unitSummaries) {
    $from = ''
    if ($u.framesFrom) { $from = ' (' + (($u.framesFrom.PSObject.Properties | ForEach-Object { "$($_.Name) $($_.Value)" }) -join ', ') + ')' }
    Write-Host ("  {0}: {1} frames + {2} in-betweens over the stock {3}{4}" -f $u.unit, $u.frames, $u.inBetweens, $u.file, $from)
}
if ($configCreated) { Write-Host 'Config: created BepInEx\config\ByzantinePreview.cfg with only exact-tagged Hoplite and BorderRider enabled.' }
else { Write-Host 'Config: BepInEx\config\ByzantinePreview.cfg already existed and was left as it is.' }
if ($Units -ccontains 'BorderRider' -and (Get-Content -LiteralPath $paths.ConfigFile -Raw) -match '(?m)^\s*BorderRider\s*=\s*false\b') {
    Write-Warning 'BorderRider is packaged, but the existing config disables it. Set [Units] BorderRider = true for the next game start.'
}
if ($hadInstall) { Write-Host "The earlier preview install was moved to $moved." }
Write-Host "Build: 0 warnings. Offline checks: $passed passed."
if ($changed.Count -eq 0) { Write-Host "Other plugins and configs: $($after.Count) files compared, none changed." }
else { Write-Warning ("Files outside the preview changed during the install (not by this script):`n" + ($changed -join "`n")) }
Write-Host 'Recorded in runtime\preview\installed.json. The game was not started. Undo: runtime\preview\rollback.ps1'
