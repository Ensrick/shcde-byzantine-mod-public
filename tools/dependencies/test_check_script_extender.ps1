$ErrorActionPreference = 'Stop'
$GamePath = 'caller-game-placeholder'
$OutputPath = 'caller-output-placeholder'
. (Join-Path $PSScriptRoot 'check_script_extender.ps1')
if ($GamePath -ne 'caller-game-placeholder' -or $OutputPath -ne 'caller-output-placeholder') {
    throw 'Dot-sourcing the inspector changed caller path variables.'
}
$testTime = [DateTimeOffset]::Parse('2026-10-08T11:00:00Z')
$hash = 'A' * 64
$checks = 1
Write-Output 'PASS dot-sourced inspector preserves caller path variables'
function Assert-CurrencyCase {
    param([string]$Name, [object]$Actual, [string]$State, [bool]$Passed)
    if ($Actual.state -ne $State -or $Actual.passed -ne $Passed) {
        throw ($Name + ' failed: ' + ($Actual | ConvertTo-Json -Compress))
    }
    $script:checks++
    Write-Output ('PASS ' + $Name)
}
function Release {
    param([string]$Tag, [string]$Date = '2026-10-08T10:00:00Z', [bool]$Upcoming = $false)
    return [pscustomobject]@{ tag_name = $Tag; released_at = $Date; upcoming_release = $Upcoming; commit = [pscustomobject]@{ id = 'official-fixture' } }
}
$releases = @((Release 'v2.14.0'), (Release 'v2.12.0' '2026-09-27T21:44:30Z'))
Assert-CurrencyCase 'outdated installed release blocks' (Get-ScriptExtenderCurrencyPolicy $releases '2.12.0.0' $hash -Now $testTime) 'OUTDATED' $false
Assert-CurrencyCase 'exact current release passes' (Get-ScriptExtenderCurrencyPolicy $releases '2.14.0.0' $hash -Now $testTime) 'CURRENT' $true
Assert-CurrencyCase 'remote unknown blocks even current version' (Get-ScriptExtenderCurrencyPolicy $releases '2.14.0.0' $hash -RemoteError 'network fixture unavailable' -Now $testTime) 'UNKNOWN' $false
Assert-CurrencyCase 'missing installed metadata blocks' (Get-ScriptExtenderCurrencyPolicy $releases -ReadError 'fixture absent' -Now $testTime) 'MISSING_OR_UNREADABLE' $false
Assert-CurrencyCase 'preview tag is not stable authority' (Get-ScriptExtenderCurrencyPolicy ($releases + (Release 'v2.15.0-rc.1')) '2.14.0.0' $hash -Now $testTime) 'CURRENT' $true
Assert-CurrencyCase 'future dated release is not published authority' (Get-ScriptExtenderCurrencyPolicy ($releases + (Release 'v2.15.0' '2026-10-09T00:00:00Z')) '2.14.0.0' $hash -Now $testTime) 'CURRENT' $true
Assert-CurrencyCase 'upcoming release is not published authority' (Get-ScriptExtenderCurrencyPolicy ($releases + (Release 'v2.15.0' '2026-10-08T10:00:00Z' $true)) '2.14.0.0' $hash -Now $testTime) 'CURRENT' $true
Assert-CurrencyCase 'preview/custom installed version blocks' (Get-ScriptExtenderCurrencyPolicy $releases '2.15.0.0' $hash -Now $testTime) 'UNRELEASED_OR_MISMATCHED' $false
Assert-CurrencyCase 'no stable releases blocks' (Get-ScriptExtenderCurrencyPolicy @((Release 'v2.15.0-rc.1')) '2.14.0.0' $hash -Now $testTime) 'UNKNOWN' $false
Assert-CurrencyCase 'malformed publication metadata blocks' (Get-ScriptExtenderCurrencyPolicy @((Release 'v2.15.0' 'bad-date')) '2.14.0.0' $hash -Now $testTime) 'UNKNOWN' $false
Assert-CurrencyCase 'invalid installed hash blocks' (Get-ScriptExtenderCurrencyPolicy $releases '2.14.0.0' 'invalid' -Now $testTime) 'UNKNOWN' $false
Assert-CurrencyCase 'malformed installed version blocks' (Get-ScriptExtenderCurrencyPolicy $releases 'invalid' $hash -Now $testTime) 'UNKNOWN' $false
Assert-CurrencyCase 'untrusted API order cannot choose older version' (Get-ScriptExtenderCurrencyPolicy @($releases[1], $releases[0]) '2.14.0.0' $hash -Now $testTime) 'CURRENT' $true
$dated = Release 'v2.14.0'
$dated.released_at = [DateTimeOffset]::Parse('2026-10-08T10:18:20.232Z')
$precise = Get-ScriptExtenderCurrencyPolicy @($dated) '2.14.0.0' $hash -Now $testTime
if ($precise.latestReleasedAtUtc -ne '2026-10-08T10:18:20.2320000+00:00') { throw 'Publication precision was lost.' }
Assert-CurrencyCase 'deserialized API date preserves publication precision' $precise 'CURRENT' $true
Write-Output ('PASS ' + $checks + ' production policy cases; fixtures do not verify network transport or the live package')
