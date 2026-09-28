param(
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [int]$TimeoutSeconds = 150,
    [switch]$RequireVanguardProbe
)

$ErrorActionPreference = 'Stop'
$gameProcessName = 'Stronghold Crusader Definitive Edition'
if (Get-Process -Name $gameProcessName -ErrorAction SilentlyContinue) {
    throw 'SHCDE is already running; this test will not touch that process.'
}
$steam = Get-Process -Name steam -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $steam -or -not $steam.Path) { throw 'Steam must already be running.' }
$bepCfg = Get-Content -LiteralPath (Join-Path $GameDir 'BepInEx\config\BepInEx.cfg') -Raw
$console = [regex]::Match($bepCfg, '(?ms)^\[Logging\.Console\]\s*\r?\n(?<body>(?:(?!^\[).)*)').Groups['body'].Value
if ($console -notmatch '(?m)^Enabled\s*=\s*false\s*$') {
    throw 'BepInEx console is not confirmed disabled; refusing a potentially visible launch.'
}

$logDir = Join-Path $PSScriptRoot 'smoke-logs'
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$priorBep = Join-Path $GameDir 'BepInEx\LogOutput.log'
if (Test-Path -LiteralPath $priorBep) {
    Copy-Item -LiteralPath $priorBep -Destination (Join-Path $logDir "$stamp-before-bepinex.log")
}
$unityLog = Join-Path $logDir "$stamp-unity.log"
$marker = "-byzantine-balance-smoke-$stamp"
$launchArgs = @('-silent', '-applaunch', '3024040', '-batchmode', '-nosound',
    '-silent-crashes', $marker, '-logFile', ('"' + $unityLog + '"'))
$owned = $null
$launchedAt = Get-Date
try {
    Start-Process -FilePath $steam.Path -ArgumentList $launchArgs -WindowStyle Hidden | Out-Null
    $deadline = $launchedAt.AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (-not $owned) {
            $candidate = @(Get-CimInstance Win32_Process -Filter "Name='$gameProcessName.exe'" |
                Where-Object { $_.CommandLine -match [regex]::Escape($marker) -and
                    $_.CommandLine -match '-batchmode' })
            if ($candidate.Count -eq 1) {
                $owned = Get-Process -Id $candidate[0].ProcessId
                $owned.PriorityClass = [System.Diagnostics.ProcessPriorityClass]::BelowNormal
            }
        }
        if ($owned) {
            $owned.Refresh()
            if ($owned.HasExited) { throw 'Headless game exited before balance plugin initialized.' }
            if ($owned.MainWindowHandle -ne [IntPtr]::Zero) {
                throw 'A visible game window appeared; stopping only this smoke-test process.'
            }
        }
        if ($owned -and (Test-Path -LiteralPath $priorBep) -and
            (Get-Item -LiteralPath $priorBep).LastWriteTime -ge $launchedAt) {
            $text = Get-Content -LiteralPath $priorBep -Raw
            if ($text -and $text.Contains('Vanguard first-test balance installed for exact ByzantineUnits tags only.') -and
                (-not $RequireVanguardProbe -or $text.Contains('Vanguard read-only trace armed:'))) {
                Write-Output ('PASS: exact Vanguard balance initialized in headless SHCDE' +
                    $(if ($RequireVanguardProbe) { ' with read-only trace.' } else { '.' }))
                exit 0
            }
            if ($text -and $text.Contains('Vanguard balance disabled:')) {
                throw 'Balance plugin failed its startup checks; see copied BepInEx log.'
            }
            if ($RequireVanguardProbe -and $text -and
                $text.Contains('Vanguard diagnostic unavailable;')) {
                throw 'Vanguard read-only trace failed its startup checks; see copied BepInEx log.'
            }
        }
        Start-Sleep -Milliseconds 500
    }
    throw "Headless balance startup timed out after $TimeoutSeconds seconds."
}
finally {
    if ($owned) {
        $owned.Refresh()
        if (-not $owned.HasExited) { Stop-Process -Id $owned.Id -Force }
    }
    if (Test-Path -LiteralPath $priorBep) {
        Copy-Item -LiteralPath $priorBep -Destination (Join-Path $logDir "$stamp-after-bepinex.log")
    }
}
