<#
.SYNOPSIS
    Installs the Byzantine units plugin into the local game, or with -DryRun only shows what it would
    copy and where. Never starts the game.

.DESCRIPTION
    1. Builds the plugin in Release from scratch (a warning fails) and the offline checks in checks\,
       then runs the checks on the source art under runtime\preview\out: catalog, saved identity
       format, Script Extender and game members, and every atlas's manifest and SHA-256.
    2. Plans the copy: the DLL, info.json, and for each unit whose atlas exists, the pages, masks,
       frames.tsv and manifest.json that the manifest lists, plus button.png. The atlas comes from
       runtime\preview\out\identity_units\<unit>\ when that holds it, else from
       runtime\preview\out\units\<unit>\ (the checks choose and verify it; the dry run names it).
       Every planned atlas file must match its manifest's SHA-256 at planning time. A unit without
       an atlas is reported and skipped; its editor button stays disabled in game.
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

.EXAMPLE
    pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\units\install.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [string]$GamePath,
    [switch]$DryRun,
    [string]$ArtRoot
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$units = $PSScriptRoot
$repo = Split-Path (Split-Path $units -Parent) -Parent
$artRoot = if ($ArtRoot) { [IO.Path]::GetFullPath($ArtRoot).TrimEnd('\') } else { Join-Path $repo 'runtime\preview\out' }
if (-not $DryRun -and $artRoot -ne (Join-Path $repo 'runtime\preview\out')) { throw '-ArtRoot is for dry runs only.' }
# Paths in messages and the record are shown relative to the repo when they are inside it.
function Show-Path([string]$path) {
    if ($path.StartsWith($repo + '\', [StringComparison]::OrdinalIgnoreCase)) { $path.Substring($repo.Length + 1) } else { $path }
}

if (-not $DryRun) { Assert-GameClosed }
$paths = Get-UnitsPaths $GamePath
$extenderInfo = Join-Path $paths.Plugins '000shcdese\info.json'
if (-not (Test-Path -LiteralPath $extenderInfo)) { throw "The Script Extender is not installed: $extenderInfo is missing." }
$extenderVersion = (Get-Content -LiteralPath $extenderInfo -Raw | ConvertFrom-Json).Version

# 1. Build from scratch and run the offline checks ------------------------------------------------
Write-Host 'Building the plugin (Release, warnings are errors)...'
$build = Invoke-Native 'dotnet' @('build', (Join-Path $units 'ByzantineUnits.csproj'), '-c', 'Release', '-nologo',
    '--no-incremental', "-p:GameDir=$($paths.Game)")
if ($build.ExitCode -ne 0) { throw "The plugin build failed:`n$($build.Output)" }
if ($build.Output -notmatch '(?m)^\s*0 Warning\(s\)') { throw "The plugin build reported warnings:`n$($build.Output)" }
Write-Host 'Building and running the offline checks...'
$checksBuild = Invoke-Native 'dotnet' @('build', (Join-Path $units 'checks\UnitsChecks.csproj'), '-c', 'Release', '-nologo', '--no-incremental')
if ($checksBuild.ExitCode -ne 0 -or $checksBuild.Output -notmatch '(?m)^\s*0 Warning\(s\)') {
    throw "The checks build failed or warned:`n$($checksBuild.Output)"
}
$checksDll = Join-Path $units 'checks\bin\Release\net9.0\UnitsChecks.dll'
function Invoke-Checks([string]$root, [string]$layout) {
    $result = Invoke-Native 'dotnet' @($checksDll, $paths.Game, $units, $root, $layout)
    if ($result.ExitCode -ne 0 -or $result.Output -notmatch 'ALL CHECKS PASSED') {
        throw "The offline checks failed ($layout art):`n$($result.Output)"
    }
    $result
}
$checks = Invoke-Checks $artRoot 'source'
$passed = ([regex]::Matches($checks.Output, '(?m)^PASS ')).Count

$info = Get-Content -LiteralPath (Join-Path $units 'info.json') -Raw | ConvertFrom-Json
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
Add-ToPlan (Join-Path $units 'bin\Release\net481\ByzantineUnits.dll') 'ByzantineUnits.dll' $null
Add-ToPlan (Join-Path $units 'info.json') 'info.json' $null
foreach ($asset in @(Get-ChildItem -LiteralPath (Join-Path $units 'assets') -File -Filter '*.png' | Sort-Object Name)) {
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
}
$totalMegabytes = [math]::Round((($plan | Measure-Object -Property bytes -Sum).Sum) / 1MB, 1)

if ($DryRun) {
    Write-Host ''
    Write-Host "DRY RUN: $($info.Name) $($info.Version). Build: 0 warnings. Offline checks: $passed passed, 0 failed."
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
$git = Invoke-Native 'git' @('-C', $repo, 'rev-parse', 'HEAD')
$gitDirty = Invoke-Native 'git' @('-C', $repo, 'status', '--porcelain', '--', 'runtime/units', ':!runtime/units/installed.json')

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
    sourceCommit = $git.Output.Trim()
    uncommittedSourceChanges = @($gitDirty.Output -split "`r?`n" | Where-Object { $_ })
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
if ($hadInstall) { Write-Host "The earlier install was moved to $moved." }
Write-Host "Build: 0 warnings. Offline checks: $passed passed on the source art, $installedPassed on the installed folder."
if ($changed.Count -eq 0) { Write-Host "Other plugins and configs: $($after.Count) files compared, none changed." }
else { Write-Warning ("Files outside this plugin changed during the install (not by this script):`n" + ($changed -join "`n")) }
Write-Host 'Recorded in runtime\units\installed.json. The game was not started. Undo: runtime\units\rollback.ps1'
