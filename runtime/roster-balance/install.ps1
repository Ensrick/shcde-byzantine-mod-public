[CmdletBinding()]
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [switch]$DryRun,
    [switch]$RosterOnly
)
$ErrorActionPreference = 'Stop'
$game = [IO.Path]::GetFullPath($GamePath)
$plugins = Join-Path $game 'BepInEx\plugins'
$configs = Join-Path $game 'BepInEx\config'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$rosterDll = Join-Path $plugins 'ByzantineRosterBalance\ByzantineRosterBalance.dll'
$rosterInfo = Join-Path $plugins 'ByzantineRosterBalance\info.json'
$hopDll = Join-Path $plugins 'ByzantineHopliteBalance\ByzantineHopliteBalance.dll'
$rosterCfg = Join-Path $configs 'ByzantineRosterBalance.cfg'
$hopCfg = Join-Path $configs 'ByzantineHopliteBalance.cfg'
$vanguardCfg = Join-Path $configs 'ByzantineVanguardBalance.cfg'
$receipt = Join-Path $PSScriptRoot 'installed.json'
$hopReceipt = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\hoplite-balance\installed.json'))
$candidate = Join-Path $PSScriptRoot 'bin\Release\net481\ByzantineRosterBalance.dll'
$infoCandidate = Join-Path $PSScriptRoot 'info.json'
$hopCandidate = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\hoplite-balance\bin\Release\net481\ByzantineHopliteBalance.dll'))
$targets = @($rosterDll,$rosterInfo,$hopDll,$rosterCfg,$hopCfg,$vanguardCfg)
if ($RosterOnly) { $targets = @($rosterDll,$rosterInfo) }
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Closed {
    if (Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) {
        throw 'Close Stronghold Crusader DE before installing the coordinated balance plugins.'
    }
}
function Inventory {
    $rows = @(Get-ChildItem -LiteralPath $plugins,$configs -Recurse -File | Where-Object {
        $targets -notcontains $_.FullName -and $_.Extension -ne '.log'
    } | Sort-Object FullName | ForEach-Object { [ordered]@{ path=$_.FullName; sha256=(Sha $_.FullName) } })
    ConvertTo-Json -InputObject $rows -Depth 4 -Compress
}
function SetSetting([string]$text,[string]$section,[string]$key,[string]$value) {
    $pattern = '(?ms)(^\[' + [regex]::Escape($section) + '\]\s*\r?\n)(?<body>(?:(?!^\[).)*)'
    $match = [regex]::Match($text,$pattern)
    if (-not $match.Success) { return $text.TrimEnd()+"`r`n`r`n[$section]`r`n$key = $value`r`n" }
    $body = $match.Groups['body'].Value
    $entry = '(?m)^' + [regex]::Escape($key) + '\s*=.*$'
    if ([regex]::IsMatch($body,$entry)) { $body=[regex]::Replace($body,$entry, "$key = $value") }
    else { $body=$body.TrimEnd()+"`r`n$key = $value`r`n`r`n" }
    return $text.Substring(0,$match.Groups['body'].Index)+$body+$text.Substring($match.Index+$match.Length)
}
function RequireSetting([string]$path,[string]$section,[string]$key,[string]$value) {
    $text=Get-Content -LiteralPath $path -Raw
    $body=[regex]::Match($text,'(?ms)^\['+[regex]::Escape($section)+'\]\s*\r?\n(?<body>(?:(?!^\[).)*)').Groups['body'].Value
    $actual=[regex]::Match($body,'(?m)^'+[regex]::Escape($key)+'\s*=\s*(\w+)').Groups[1].Value
    if ($actual -ne $value) { throw "Roster-only update requires [$section] $key = $value in $path; configuration will not be rewritten." }
}
if (-not $DryRun) { Closed }
$required=@($candidate,$infoCandidate,$hopDll,$hopCfg,$vanguardCfg,$hopReceipt)
if (-not $RosterOnly) { $required+=@($hopCandidate) }
foreach ($path in $required) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing required build/install input: $path" }
}
foreach ($relative in @('000shcdese\SHCDESE.dll','ByzantinePreview\ByzantinePreview.dll','ByzantineUnits\ByzantineUnits.dll')) {
    if (-not (Test-Path -LiteralPath (Join-Path $plugins $relative))) { throw "Missing dependency: $relative" }
}
$priorHop = Get-Content -LiteralPath $hopReceipt -Raw | ConvertFrom-Json
if ($priorHop.schema -ne 'byzantine_hoplite_balance/1' -or $priorHop.dll -ne $hopDll -or
    (Sha $hopDll) -ne $priorHop.dllSha256) { throw 'Installed Hoplite DLL differs from its receipt; inspect before updating.' }
$prior = $null
if (Test-Path -LiteralPath $receipt) {
    $prior=Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
    if ($prior.schema -ne 'byzantine_roster_balance/1' -or (Sha $rosterDll) -ne $prior.rosterDllSha256) {
        throw 'Installed roster DLL differs from its receipt.'
    }
} elseif ((Test-Path -LiteralPath $rosterDll) -or (Test-Path -LiteralPath $rosterCfg)) {
    throw 'Unreceipted roster files exist; inspect before replacing.'
}
$native = Join-Path $game 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'
$nativeHash=Sha $native
if ($nativeHash -ne 'fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2') { throw 'Unsupported native DLL.' }
$hopText=Get-Content -LiteralPath $hopCfg -Raw
$hopText=SetSetting $hopText 'General' 'Enabled' 'true'
foreach ($key in @('Health','Melee','ArrowBoltResistance')) { $hopText=SetSetting $hopText 'Profile' $key 'false' }
$hopText=SetSetting $hopText 'Profile' 'Movement' 'true'
$vanguardText=SetSetting (Get-Content -LiteralPath $vanguardCfg -Raw) 'General' 'Enabled' 'false'
$rosterText="[General]`r`nEnabled = true`r`n`r`n[Profile]`r`nHealth = true`r`nMovement = true`r`nMelee = true`r`nArrowBoltResistance = true`r`nRangedAttack = true`r`n"
if ($RosterOnly) {
    if ($null -eq $prior) { throw 'Roster-only updates require an existing roster installation.' }
    RequireSetting $rosterCfg 'General' 'Enabled' 'true'
    RequireSetting $rosterCfg 'Profile' 'Health' 'true'
    foreach ($key in @('Health','Melee','ArrowBoltResistance')) { RequireSetting $hopCfg 'Profile' $key 'false' }
    RequireSetting $vanguardCfg 'General' 'Enabled' 'false'
}
$otherFiles=Inventory
$rosterHash=Sha $candidate; $hopHash=if ($RosterOnly) { Sha $hopDll } else { Sha $hopCandidate }
if ($DryRun) { Write-Output "DRY RUN PASS: supported build, dependencies/receipts checked. Roster $rosterHash; movement owner $hopHash. $($targets.Count) explicit targets; roster-only=$RosterOnly. Installation requires a closed game."; return }
$backup=Join-Path $PSScriptRoot ('backups\'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
$saved=@()
$allTargets=@($targets)+@($receipt)
if (-not $RosterOnly) { $allTargets+=@($hopReceipt) }
for ($i=0;$i -lt $allTargets.Count;$i++) {
    $path=$allTargets[$i]; $exists=Test-Path -LiteralPath $path
    $copy=Join-Path $backup ($i.ToString()+'.bak')
    if ($exists) { Copy-Item -LiteralPath $path -Destination $copy }
    $saved+= [pscustomobject]@{ path=$path; existed=$exists; backup=$copy }
}
[IO.File]::WriteAllText((Join-Path $backup 'rollback.json'),($saved|ConvertTo-Json -Depth 4),$utf8)
[IO.File]::WriteAllText((Join-Path $backup 'other-files-before.json'),$otherFiles,$utf8)
try {
    Closed
    New-Item -ItemType Directory -Path (Split-Path $rosterDll) -Force | Out-Null
    Copy-Item -LiteralPath $candidate -Destination $rosterDll -Force
    Copy-Item -LiteralPath $infoCandidate -Destination $rosterInfo -Force
    if (-not $RosterOnly) {
        Copy-Item -LiteralPath $hopCandidate -Destination $hopDll -Force
        [IO.File]::WriteAllText($rosterCfg,$rosterText,$utf8)
        [IO.File]::WriteAllText($hopCfg,$hopText,$utf8)
        [IO.File]::WriteAllText($vanguardCfg,$vanguardText,$utf8)
    }
    if ((Sha $rosterDll) -ne $rosterHash -or (Sha $hopDll) -ne $hopHash -or
        (Sha $rosterInfo) -ne (Sha $infoCandidate)) { throw 'Installed hash mismatch.' }
    if ((Inventory) -cne $otherFiles -or (Sha $native) -ne $nativeHash) {
        throw 'Unrelated plugin/config or native files changed during install; coordinated balance changes will be rolled back.'
    }
    $sources=@(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'src') -Filter '*.cs' -File | ForEach-Object {
        [ordered]@{path=$_.FullName;sha256=(Sha $_.FullName)}
    })
    foreach ($relative in @('..\shared\ExactUnitStatsRuntime.cs','..\shared\ProjectileDamageRatio.cs',
        '..\stats\ExactAttackerProjectileRuntime.cs','..\stats\ExactProjectileRules.cs','ByzantineRosterBalance.csproj','info.json')) {
        $path=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot $relative)); $sources+=[ordered]@{path=$path;sha256=(Sha $path)}
    }
    $info=[ordered]@{
        schema='byzantine_roster_balance/1';version='0.1.3';installedAt=(Get-Date -Format o);game=$game;backup=$backup;
        rosterDll=$rosterDll;rosterDllSha256=$rosterHash;hopliteMovementDll=$hopDll;hopliteMovementDllSha256=$hopHash;
        nativeDllSha256=$nativeHash;sourceInputs=$sources;
        files=@($targets|ForEach-Object {[ordered]@{path=$_;sha256=(Sha $_)}});
        hp=[ordered]@{hoplite=15000;sentinel=15000;vanguard=18000;border_rider=14000;cataphract=18000;
            varangian_all_kits=30000;icon_bearer=25000;fire_siphoner=16000};
        healthMigration='Legacy H/V save keys preserved; prior 20,000/12,500/10,000 HP Hoplites migrate once to 15,000 while retaining wounds';
        hoplite='Maceman HP and live melee-defender row, except Maceman hits 45; Spearman outgoing damage and existing movement; arrow 500 / bolt 1,000';
        installScope=if ($RosterOnly) { 'Roster DLL and metadata only; all configuration and Hoplite movement files preserved' } else { 'Coordinated roster and Hoplite movement installation' };
        ranged='Sentinel/Rider 75% damage fallback at native cadence; Crossbow 1.875x, Heavy Camel 2.4x; Vanguard javelins 1.2x';
        preserved='All other plugin/config files including Preview ladder, Units art/voices/aura and combat audio verified by SHA256';
        notChanged=@('recruitment prices/supplies','medium-armour production','Rouncy stable','finite ammo/depot','Icon aura rules/healing','final Fire Siphoner attack');
        validation=@('release builds zero warnings/errors','actual runtime fixture and native snapshot matrix checks passed','in-game matchup/timing validation pending user restart')
    }
    [IO.File]::WriteAllText($receipt,($info|ConvertTo-Json -Depth 10),$utf8)
    if (-not $RosterOnly) {
    $priorHop.dllSha256=$hopHash; $priorHop.configSha256=Sha $hopCfg; $priorHop.installedAt=Get-Date -Format o
    $priorHop.backup=$backup
    $priorHop.profile=[pscustomobject]@{combatOwner='ByzantineRosterBalance';movementOnly=$true;walking='ordinary walking states only; live Spearman base, native movement modifiers retained';singleplayerOnly=$true}
    $hopRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\hoplite-balance'))
    $priorHop.sourceInputs=@(Get-ChildItem -LiteralPath (Join-Path $hopRoot 'src') -Filter '*.cs' -File | ForEach-Object {
        [ordered]@{path=$_.FullName;sha256=(Sha $_.FullName)}
    })
    foreach ($relative in @('..\shared\ExactUnitStatsRuntime.cs','..\shared\DefaultMeleeRow.cs','..\shared\ProjectileDamageRatio.cs','ByzantineHopliteBalance.csproj')) {
        $path=[IO.Path]::GetFullPath((Join-Path $hopRoot $relative)); $priorHop.sourceInputs+=[pscustomobject]@{path=$path;sha256=(Sha $path)}
    }
    $priorHop.validation=@('movement-only release build zero warnings/errors','retained Spearman base, stock/identity, terrain/formation and ladder isolation checks passed',
        'roster runtime owns approved HP/combat and original Hoplite save key','unrelated plugin/config inventory verified unchanged','live travel/duel validation pending user restart')
    [IO.File]::WriteAllText($hopReceipt,($priorHop|ConvertTo-Json -Depth 10),$utf8)
    }
    Write-Output "INSTALLED: Byzantine roster balance v0.1.3; Hoplite HP 15,000 and Maceman hits 45. Roster-only=$RosterOnly; other plugins/configs and native DLL verified unchanged. Backup: $backup"
} catch {
    foreach ($item in $saved) {
        if ($item.existed) { Copy-Item -LiteralPath $item.backup -Destination $item.path -Force }
        elseif (Test-Path -LiteralPath $item.path) { Remove-Item -LiteralPath $item.path }
    }
    throw
}
