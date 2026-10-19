[CmdletBinding()]
param(
    [Alias('GamePath')][string]$SEGateGamePath,
    [Alias('OutputPath')][string]$SEGateOutputPath
)

# Read-only release-currency gate. AssemblyName reads PE metadata; it does not
# load or execute Script Extender. Dot-source this file to use the same policy
# in isolated tests. Currency alone is not ABI/coexistence or gameplay approval.
function Get-SEProperty {
    param([object]$Value, [string]$Name)
    if ($null -eq $Value) { return $null }
    $property = $Value.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function Select-OfficialStableScriptExtenderRelease {
    param([object[]]$Releases, [DateTimeOffset]$Now = [DateTimeOffset]::UtcNow)
    $stable = @()
    foreach ($release in $Releases) {
        $tag = [string](Get-SEProperty $release 'tag_name')
        if ($tag -notmatch '^v?(\d+)\.(\d+)\.(\d+)$') { continue }
        if ((Get-SEProperty $release 'upcoming_release') -eq $true) { continue }
        $released = [DateTimeOffset]::MinValue
        $dateValue = Get-SEProperty $release 'released_at'
        if ($dateValue -is [DateTimeOffset] -or $dateValue -is [DateTime]) {
            # PowerShell 7 can deserialize JSON ISO dates to DateTime. Avoid
            # stringifying them through culture formatting and losing precision.
            $released = [DateTimeOffset]$dateValue
        }
        elseif (-not [DateTimeOffset]::TryParse([string]$dateValue, [Globalization.CultureInfo]::InvariantCulture,
            [Globalization.DateTimeStyles]::AssumeUniversal, [ref]$released)) {
            throw 'Official stable release metadata has no valid publication date; currency cannot be established.'
        }
        if ($released -gt $Now) { continue }
        $version = [Version]::Parse(($tag -replace '^v', '') + '.0')
        $stable += [pscustomobject]@{
            Tag = $tag
            Version = $version
            ReleasedAt = $released
            ReleaseUrl = 'https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/releases/' + $tag
            Commit = [string](Get-SEProperty (Get-SEProperty $release 'commit') 'id')
        }
    }
    if ($stable.Count -eq 0) { throw 'Official API returned no published stable Script Extender release.' }
    return $stable | Sort-Object -Property @{ Expression = { $_.Version }; Descending = $true },
        @{ Expression = { $_.ReleasedAt }; Descending = $true } | Select-Object -First 1
}

function Get-ScriptExtenderCurrencyPolicy {
    param(
        [object[]]$Releases,
        [string]$InstalledVersion,
        [string]$InstalledSha256,
        [string]$ReadError,
        [string]$RemoteError,
        [DateTimeOffset]$Now = [DateTimeOffset]::UtcNow
    )
    $result = [ordered]@{
        schema = 1
        checkedAtUtc = $Now.ToUniversalTime().ToString('o')
        policy = 'exact latest official published stable assembly version; fail closed when unknown'
        officialApi = 'https://gitlab.com/api/v4/projects/74440776/releases'
        latestTag = $null
        latestVersion = $null
        latestReleasedAtUtc = $null
        officialReleaseUrl = $null
        officialCommit = $null
        installedRelativePath = 'BepInEx/plugins/000shcdese/SHCDESE.dll'
        installedVersion = $InstalledVersion
        installedSha256 = $InstalledSha256
        state = 'UNKNOWN'
        passed = $false
        current = $false
        reason = $null
        verifies = 'release currency only; package authenticity, native coexistence and author QA are separate gates'
    }
    if ($RemoteError) {
        $result.reason = 'Cannot establish the latest official release: ' + $RemoteError
        return [pscustomobject]$result
    }
    try {
        $latest = Select-OfficialStableScriptExtenderRelease -Releases $Releases -Now $Now
        $result.latestTag = $latest.Tag
        $result.latestVersion = $latest.Version.ToString()
        $result.latestReleasedAtUtc = $latest.ReleasedAt.ToUniversalTime().ToString('o')
        $result.officialReleaseUrl = $latest.ReleaseUrl
        $result.officialCommit = $latest.Commit
    }
    catch {
        $result.reason = $_.Exception.Message
        return [pscustomobject]$result
    }
    if ($ReadError -or -not $InstalledVersion -or -not $InstalledSha256) {
        $result.state = 'MISSING_OR_UNREADABLE'
        $result.reason = 'Installed SHCDESE.dll metadata/hash is missing or unreadable. Restore an official complete package before building or deploying.'
        return [pscustomobject]$result
    }
    try {
        $version = [Version]::Parse($InstalledVersion)
        if ($version.Revision -lt 0) { $version = [Version]::new($version.Major, $version.Minor, $version.Build, 0) }
    }
    catch {
        $result.reason = 'Installed assembly version cannot be parsed; release currency is unknown.'
        return [pscustomobject]$result
    }
    if ($InstalledSha256 -notmatch '^[A-Fa-f0-9]{64}$') {
        $result.reason = 'Installed assembly hash is invalid; release currency is unknown.'
        return [pscustomobject]$result
    }
    if ($version -eq $latest.Version) {
        $result.state = 'CURRENT'
        $result.passed = $true
        $result.current = $true
        $result.reason = 'Installed assembly version equals the latest official published stable release.'
    }
    elseif ($version -lt $latest.Version) {
        $result.state = 'OUTDATED'
        $result.reason = 'Installed Script Extender ' + $InstalledVersion + ' is older than ' + $latest.Tag + '. Update the complete official package while the game is closed, then rebuild and revalidate affected mods.'
    }
    else {
        $result.state = 'UNRELEASED_OR_MISMATCHED'
        $result.reason = 'Installed Script Extender does not equal the latest official stable release. A preview/custom version cannot satisfy the release-currency gate.'
    }
    return [pscustomobject]$result
}

function Get-OfficialScriptExtenderReleases {
    $all = @()
    $page = 1
    for ($request = 0; $request -lt 20; $request++) {
        # A unique query and no-cache headers avoid stale proxies/browser caches.
        # Follow pagination instead of treating one page or local HEAD as latest.
        $nonce = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds().ToString() + '-' + [Guid]::NewGuid().ToString('N')
        $uri = 'https://gitlab.com/api/v4/projects/74440776/releases?per_page=100&page=' + $page + '&currency_check=' + $nonce
        $response = Invoke-WebRequest -Uri $uri -Method Get -UseBasicParsing -TimeoutSec 30 -Headers @{
            'Cache-Control' = 'no-cache, no-store'
            'Pragma' = 'no-cache'
            'User-Agent' = 'shcde-byzantine-release-currency-gate/1'
        } -ErrorAction Stop
        if ([int]$response.StatusCode -ne 200) { throw 'Official release API did not return HTTP 200.' }
        $batch = @($response.Content | ConvertFrom-Json -ErrorAction Stop | ForEach-Object { $_ })
        $all += $batch
        $next = [string](@($response.Headers['X-Next-Page'])[0])
        if (-not $next) {
            # Header absent on some transports: a full page is not proof of end.
            if ($batch.Count -lt 100) { return $all }
            $page++
        }
        elseif ($next -match '^\d+$' -and [int]$next -gt $page) { $page = [int]$next }
        else { throw 'Official release API pagination is malformed.' }
    }
    throw 'Official release API exceeded the bounded pagination limit; currency is unknown.'
}

function Test-ScriptExtenderCurrency {
    param([Parameter(Mandatory = $true)][string]$GamePath)
    $installedVersion = $null
    $installedHash = $null
    $readError = $null
    try {
        $dll = Join-Path $GamePath 'BepInEx\plugins\000shcdese\SHCDESE.dll'
        $before = (Get-FileHash -LiteralPath $dll -Algorithm SHA256 -ErrorAction Stop).Hash
        $installedVersion = [Reflection.AssemblyName]::GetAssemblyName($dll).Version.ToString()
        $installedHash = (Get-FileHash -LiteralPath $dll -Algorithm SHA256 -ErrorAction Stop).Hash
        if ($before -ne $installedHash) { throw 'Installed Script Extender changed during collection.' }
    }
    catch { $readError = 'Installed metadata/hash could not be collected consistently.' }
    $remoteError = $null
    $releases = @()
    try { $releases = @(Get-OfficialScriptExtenderReleases) }
    catch { $remoteError = 'Official GitLab release API could not be read completely; retry the read-only gate before proceeding.' }
    if (-not $readError) {
        try {
            if ((Get-FileHash -LiteralPath $dll -Algorithm SHA256 -ErrorAction Stop).Hash -ne $installedHash) {
                $readError = 'Installed Script Extender changed during the remote currency check.'
            }
        }
        catch { $readError = 'Installed Script Extender could not be rechecked after release discovery.' }
    }
    return Get-ScriptExtenderCurrencyPolicy -Releases $releases -InstalledVersion $installedVersion -InstalledSha256 $installedHash -ReadError $readError -RemoteError $remoteError
}

if ($MyInvocation.InvocationName -ne '.') {
    if (-not $SEGateGamePath) { throw '-GamePath is required. This gate never updates dependencies or starts the game.' }
    $currency = Test-ScriptExtenderCurrency -GamePath $SEGateGamePath
    $json = $currency | ConvertTo-Json -Depth 5
    if ($SEGateOutputPath) {
        $absoluteOutput = [IO.Path]::GetFullPath($SEGateOutputPath)
        $absoluteGame = [IO.Path]::GetFullPath($SEGateGamePath).TrimEnd([char[]]@('\', '/'))
        if ($absoluteOutput.Equals($absoluteGame, [StringComparison]::OrdinalIgnoreCase) -or
            $absoluteOutput.StartsWith($absoluteGame + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
            throw '-OutputPath must be outside GamePath; this gate never writes to the game installation.'
        }
        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($absoluteOutput)) | Out-Null
        [IO.File]::WriteAllText($absoluteOutput, $json + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
    }
    $json
    if (-not $currency.passed) { throw ('Script Extender currency gate blocked: ' + $currency.reason) }
}
