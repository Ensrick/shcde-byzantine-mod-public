param(
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [switch]$EnableTrace
)

$ErrorActionPreference = 'Stop'
$project = Join-Path $PSScriptRoot 'VanguardLiveSliceProbe.csproj'
$source = Join-Path $PSScriptRoot 'bin\Release\net481\ByzantineVanguardLiveSliceProbe.dll'
$destination = Join-Path $GameDir 'BepInEx\plugins\ByzantineVanguardLiveSliceProbe.dll'
$config = Join-Path $GameDir 'BepInEx\config\ByzantineVanguardLiveSliceProbe.cfg'

dotnet build $project -c Release -p:GameDir="$GameDir"
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $source)) {
    throw 'Vanguard trace build failed; no installation was changed.'
}
$root = [System.IO.Path]::GetFullPath($GameDir).TrimEnd('\', '/') + '\'
if (-not [System.IO.Path]::GetFullPath($destination).StartsWith($root,
    [System.StringComparison]::OrdinalIgnoreCase)) { throw 'Destination outside game directory.' }
$running = Get-Process -ErrorAction SilentlyContinue | Where-Object {
    try { $_.Path -and $_.Path.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase) }
    catch { $false }
}
if ($running) { throw 'Close SHCDE before installing the trace.' }

if (Test-Path -LiteralPath $destination) {
    Copy-Item -LiteralPath $destination -Destination "$destination.previous" -Force
}
Copy-Item -LiteralPath $source -Destination $destination -Force
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne
    (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash) {
    throw 'Copied trace DLL failed hash verification.'
}
if ($EnableTrace) {
    if (Test-Path -LiteralPath $config) {
        Copy-Item -LiteralPath $config -Destination "$config.previous" -Force
        $body = Get-Content -LiteralPath $config -Raw
        if ($body -match '(?ms)^\[Diagnostic\](?:(?!^\[).)*?^Enabled\s*=') {
            $body = [regex]::Replace($body,
                '(?ms)(^\[Diagnostic\](?:(?!^\[).)*?^Enabled\s*=\s*)\w+', '${1}true')
        } else { $body += "`r`n[Diagnostic]`r`nEnabled = true`r`n" }
        Set-Content -LiteralPath $config -Value $body -NoNewline
    } else {
        Set-Content -LiteralPath $config -Value "[Diagnostic]`r`nEnabled = true`r`n"
    }
}
Write-Output "Installed $destination (trace enabled: $([bool]$EnableTrace); no game launched)"
