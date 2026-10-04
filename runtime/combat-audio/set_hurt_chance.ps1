[CmdletBinding()]
param([ValidateRange(0,100)][int]$Percent = 10)
$ErrorActionPreference = 'Stop'
if (@(Get-CimInstance Win32_Process -Filter "Name = 'Stronghold Crusader Definitive Edition.exe'").Count -gt 0) {
    throw 'Close the game before adjusting the hurt chance; it takes effect at next start.'
}
$receiptPath = Join-Path $PSScriptRoot 'installed.json'
$receipt = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
if ($receipt.schema -ne 'byzantine_combat_audio/1') { throw 'Unknown receipt.' }
$config = $receipt.config
$dllHash = (Get-FileHash -LiteralPath $receipt.dll -Algorithm SHA256).Hash.ToLowerInvariant()
if ($dllHash -ne $receipt.dllSha256) { throw 'Installed DLL differs from receipt.' }
$old = [IO.File]::ReadAllText($config)
$pattern = '(?m)^NonfatalMeleeHurtPercent\s*=\s*(\d+)\s*$'
$matchesFound = [regex]::Matches($old, $pattern)
if ($matchesFound.Count -ne 1) { throw 'Expected exactly one hurt chance setting.' }
$previous = [int]$matchesFound[0].Groups[1].Value
$new = [regex]::Replace($old, $pattern, ('NonfatalMeleeHurtPercent = ' + $Percent))
$backup = Join-Path $PSScriptRoot ('backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '-chance')
New-Item -ItemType Directory -Path $backup | Out-Null
Copy-Item -LiteralPath $config -Destination (Join-Path $backup 'ByzantineCombatAudio.cfg')
Copy-Item -LiteralPath $receiptPath -Destination (Join-Path $backup 'installed.json')
$utf8 = New-Object System.Text.UTF8Encoding($false)
try {
    [IO.File]::WriteAllText($config, $new, $utf8)
    if ((Get-FileHash -LiteralPath $receipt.dll -Algorithm SHA256).Hash.ToLowerInvariant() -ne $dllHash) {
        throw 'DLL changed during config adjustment.'
    }
    $receipt.configSha256 = (Get-FileHash -LiteralPath $config -Algorithm SHA256).Hash.ToLowerInvariant()
    $receipt | Add-Member -NotePropertyName configuredHurtPercent -NotePropertyValue $Percent -Force
    $receipt | Add-Member -NotePropertyName latestConfigAdjustment -NotePropertyValue ([ordered]@{
        at = (Get-Date -Format o); previousPercent = $previous; percent = $Percent; backup = $backup
        activation = 'next game start'; previousTrial = '25% hook activation confirmed in latest log; author reports working but still too frequent'
    }) -Force
    $receipt.validation = @($receipt.validation | Where-Object { $_ -ne 'in-game listening and hook activation pending next game start' }) +
        @('25% native hook activation confirmed in game startup log', 'author observed reduction at 25%; next 10% listening trial pending')
    [IO.File]::WriteAllText($receiptPath, ($receipt | ConvertTo-Json -Depth 8), $utf8)
    Write-Output "Hurt vocal chance changed from $previous% to $Percent%; next game start. DLL unchanged; prior config and receipt backed up."
} catch {
    Copy-Item -LiteralPath (Join-Path $backup 'ByzantineCombatAudio.cfg') -Destination $config -Force
    Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $receiptPath -Force
    throw
}
