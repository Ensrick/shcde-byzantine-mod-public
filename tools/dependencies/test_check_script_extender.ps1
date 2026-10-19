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

# Exercise the actual remote-discovery entry with isolated HTTP response doubles.
# No network, installed DLL, updater, game path, or package content is accessed.
$script:SECurrencyFixtureResponses = @()
$script:SECurrencyFixtureRequests = @()
function Invoke-WebRequest {
    [CmdletBinding()]
    param([string]$Uri, [string]$Method, [switch]$UseBasicParsing,
        [int]$TimeoutSec, [hashtable]$Headers)
    $requestIndex = $script:SECurrencyFixtureRequests.Count
    $page = $requestIndex + 1
    if ($Method -ne 'Get' -or -not $UseBasicParsing -or $TimeoutSec -ne 30 -or
        $Uri -notmatch ('^https://gitlab\.com/api/v4/projects/74440776/releases\?per_page=100&page=' + $page + '&currency_check=') -or
        $Headers['Cache-Control'] -ne 'no-cache, no-store' -or $Headers['Pragma'] -ne 'no-cache') {
        throw 'Unexpected currency fixture request.'
    }
    $script:SECurrencyFixtureRequests += $Uri
    if ($requestIndex -ge $script:SECurrencyFixtureResponses.Count) { throw 'Unexpected extra currency fixture page.' }
    return $script:SECurrencyFixtureResponses[$requestIndex]
}
function Currency-Page {
    param([object[]]$Rows, [string]$Next = '', [int]$Status = 200)
    return [pscustomobject]@{
        StatusCode = $Status
        Content = (ConvertTo-Json -InputObject @($Rows) -Depth 5 -Compress)
        Headers = @{ 'X-Next-Page' = $Next }
    }
}
function Assert-DiscoveryCase {
    param([string]$Name, [object[]]$Pages, [int]$Count, [int]$Requests,
        [string]$Latest, [string]$ErrorLike)
    $script:SECurrencyFixtureResponses = @($Pages)
    $script:SECurrencyFixtureRequests = @()
    $rows = @()
    $failure = $null
    try { $rows = @(Get-OfficialScriptExtenderReleases) }
    catch { $failure = $_.Exception.Message }
    if ($ErrorLike) {
        if (-not $failure -or $failure -notlike $ErrorLike) { throw ($Name + ' did not fail as required: ' + $failure) }
    }
    else {
        if ($failure -or $rows.Count -ne $Count) { throw ($Name + ' returned the wrong release shape/count: ' + $rows.Count + '; ' + $failure) }
        foreach ($row in $rows) {
            if ($row -is [Array]) { throw ($Name + ' returned a nested release array.') }
        }
        $actual = Get-ScriptExtenderCurrencyPolicy -Releases $rows -InstalledVersion '2.14.3.0' -InstalledSha256 $hash -Now ([DateTimeOffset]::Parse('2026-10-20T00:00:00Z'))
        if ($Latest) {
            if ($actual.latestTag -ne $Latest -or $actual.state -ne 'CURRENT' -or -not $actual.passed) { throw ($Name + ' failed release selection: ' + ($actual | ConvertTo-Json -Compress)) }
        }
        elseif ($actual.state -ne 'UNKNOWN' -or $actual.passed) { throw ($Name + ' did not fail closed without a stable release.') }
    }
    if ($script:SECurrencyFixtureRequests.Count -ne $Requests) { throw ($Name + ' issued the wrong page count.') }
    $script:checks++
    Write-Output ('PASS ' + $Name)
}
try {
    $latest = Release 'v2.14.3' '2026-10-19T03:17:04.872Z'
    $older = Release 'v2.14.2' '2026-10-18T00:00:00Z'
    Assert-DiscoveryCase 'multi-release JSON discovers scalar rows and latest stable' @((Currency-Page @($older, $latest))) 2 1 'v2.14.3'
    Assert-DiscoveryCase 'single-release JSON remains scalar' @((Currency-Page @($latest))) 1 1 'v2.14.3'
    Assert-DiscoveryCase 'empty JSON page remains unknown' @((Currency-Page @())) 0 1
    $fullPage = @(); for ($i = 0; $i -lt 100; $i++) { $fullPage += $older }
    Assert-DiscoveryCase 'full page without pagination header fetches next page' @((Currency-Page $fullPage), (Currency-Page @($latest))) 101 2 'v2.14.3'
    Assert-DiscoveryCase 'explicit next-page header remains authoritative' @((Currency-Page @($older) '2'), (Currency-Page @($latest))) 2 2 'v2.14.3'
    Assert-DiscoveryCase 'malformed pagination fails closed' @((Currency-Page @($latest) 'bad')) 0 1 '' 'Official release API pagination is malformed.'
    Assert-DiscoveryCase 'non-200 response fails closed' @((Currency-Page @($latest) '' 503)) 0 1 '' 'Official release API did not return HTTP 200.'
    $badJson = Currency-Page @($latest); $badJson.Content = '{'
    Assert-DiscoveryCase 'invalid JSON fails closed' @($badJson) 0 1 '' '*'
    Assert-DiscoveryCase 'no stable discovered release remains unknown' @((Currency-Page @((Release 'v2.15.0-rc.1')))) 1 1
    $pages = @(); for ($i = 0; $i -lt 20; $i++) { $pages += (Currency-Page $fullPage) }
    Assert-DiscoveryCase 'pagination retains twenty-request bound' $pages 0 20 '' 'Official release API exceeded the bounded pagination limit; currency is unknown.'
}
finally { Remove-Item -LiteralPath Function:\Invoke-WebRequest }
Write-Output ('PASS ' + $checks + ' policy and mocked-transport cases; no network, package or live game verification')
