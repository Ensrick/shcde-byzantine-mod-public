[CmdletBinding()]
param([string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition')
$ErrorActionPreference = 'Stop'
$game = [IO.Path]::GetFullPath($GamePath)
$bep = Join-Path $game 'BepInEx'
$plugin = [IO.Path]::GetFullPath((Join-Path $bep 'plugins\ByzantineCombatAudio'))
$config = Join-Path $bep 'config\ByzantineCombatAudio.cfg'
$receiptPath = Join-Path $PSScriptRoot 'installed.json'
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$sourceCommit = git -C $repo rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve reset source commit.' }
function Assert-Closed {
    if (@(Get-CimInstance Win32_Process -Filter "Name = 'Stronghold Crusader Definitive Edition.exe'").Count -gt 0) {
        throw 'Close the game before removing the combat-audio plugin.'
    }
}
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
Assert-Closed
$prior = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
if ($prior.schema -notin @('byzantine_combat_audio/1', 'byzantine_combat_audio/2') -or
    $plugin -ne [IO.Path]::GetFullPath((Join-Path $game 'BepInEx\plugins\ByzantineCombatAudio'))) { throw 'Unexpected deployment path/receipt.' }
$dll = Join-Path $plugin 'ByzantineCombatAudio.dll'
if (-not (Test-Path -LiteralPath $dll) -or (Sha $dll) -ne $prior.dllSha256) { throw 'Installed audio DLL differs from receipt.' }
$native = Join-Path $game 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'
$nativeBefore = Sha $native
$protected = @(Get-ChildItem -LiteralPath (Join-Path $bep 'plugins') -Recurse -File -Filter '*.dll' |
    Where-Object { -not $_.FullName.StartsWith($plugin + '\', [StringComparison]::OrdinalIgnoreCase) } |
    ForEach-Object { [ordered]@{ path = $_.FullName; sha256 = (Sha $_.FullName) } })
$relativeBackup = 'runtime/combat-audio/backups/' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '-reset'
$backup = [IO.Path]::GetFullPath((Join-Path $repo $relativeBackup))
$allowedBackup = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'backups')) + '\'
if (-not $backup.StartsWith($allowedBackup, [StringComparison]::OrdinalIgnoreCase) -or
    -not $plugin.StartsWith([IO.Path]::GetFullPath((Join-Path $bep 'plugins')) + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Resolved archive paths leave their named parent directories.'
}
New-Item -ItemType Directory -Path $backup | Out-Null
Copy-Item -LiteralPath $receiptPath -Destination (Join-Path $backup 'installed-before.json')
if (Test-Path -LiteralPath $config) { Copy-Item -LiteralPath $config -Destination (Join-Path $backup 'config-before.cfg') }
$log = Join-Path $bep 'LogOutput.log'
if (Test-Path -LiteralPath $log) { Copy-Item -LiteralPath $log -Destination (Join-Path $backup 'LogOutput-observed.log') }
$traces = Join-Path $bep 'diagnostics\combat-audio'
if (Test-Path -LiteralPath $traces) { Copy-Item -LiteralPath $traces -Destination (Join-Path $backup 'diagnostics') -Recurse }
$inventory = @(Get-ChildItem -LiteralPath $plugin -Recurse -File | ForEach-Object {
    [ordered]@{ path = $_.FullName.Substring($plugin.Length + 1); sha256 = (Sha $_.FullName); bytes = $_.Length }
})
Assert-Closed
# The entire explicitly named folder leaves BepInEx, so recursive DLL discovery cannot load it.
Move-Item -LiteralPath $plugin -Destination (Join-Path $backup 'plugin')
if (Test-Path -LiteralPath $config) { Move-Item -LiteralPath $config -Destination (Join-Path $backup 'ByzantineCombatAudio.cfg') }
foreach ($entry in $inventory) {
    if ((Sha (Join-Path (Join-Path $backup 'plugin') $entry.path)) -ne $entry.sha256) { throw 'Archived audio file hash mismatch.' }
}
foreach ($entry in $protected) { if ((Sha $entry.path) -ne $entry.sha256) { throw 'Unrelated plugin DLL changed during reset.' } }
if ((Sha $native) -ne $nativeBefore) { throw 'Native game DLL changed during reset.' }
if (Test-Path -LiteralPath $plugin) { throw 'Combat audio plugin folder remains active.' }
$remaining = @(Get-ChildItem -LiteralPath (Join-Path $bep 'plugins') -Recurse -File -Filter 'ByzantineCombatAudio.dll')
if ($remaining.Count -gt 0) { throw 'Another loadable combat-audio DLL remains; inspect before declaring reset.' }
$receipt = [ordered]@{
    schema = 'byzantine_combat_audio_reset/1'; state = 'DISABLED'; resetAt = (Get-Date -Format o)
    sourceCommit = $sourceCommit; removedVersion = $prior.version; removedSourceCommit = $prior.sourceCommit
    backup = $relativeBackup; pluginPresent = $false; configPresent = $false
    archivedFiles = $inventory; nativeDllSha256 = $nativeBefore; protectedPluginDlls = $protected.Count
    removedLayers = @('custom shield contacts', 'bow-release overrides', 'melee/projectile hurt filters', 'managed audio hooks and diagnostics')
    retainedLayers = @('ByzantinePreview spear impacts and Hoplite kill mix', 'ByzantineUnits armor order accents', 'unit art, identities, stats and voiced lines')
    listening = 'pending user test; removal is not proof that every external audio issue is resolved'
}
$utf8 = New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText($receiptPath, ($receipt | ConvertTo-Json -Depth 12), $utf8)
[IO.File]::WriteAllText((Join-Path $backup 'reset-receipt.json'), ($receipt | ConvertTo-Json -Depth 12), $utf8)
Write-Output "DISABLED: standalone combat-audio plugin and config archived to $relativeBackup. No loadable copy remains; native game DLL and $($protected.Count) other plugin DLLs unchanged. Unit art/voices and separate spear/armor audio preserved."
