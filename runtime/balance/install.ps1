param(
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition'
)

$ErrorActionPreference = 'Stop'
$project = Join-Path $PSScriptRoot 'ByzantineVanguardBalance.csproj'
$source = Join-Path $PSScriptRoot 'bin\Release\net481\ByzantineVanguardBalance.dll'
$destinationDir = Join-Path $GameDir 'BepInEx\plugins'
$destination = Join-Path $destinationDir 'ByzantineVanguardBalance.dll'

dotnet build $project -c Release -p:GameDir="$GameDir"
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $source)) {
    throw 'Vanguard balance build failed; no installation was changed.'
}

$gameRoot = [System.IO.Path]::GetFullPath($GameDir).TrimEnd('\', '/') + '\'
$running = Get-Process -ErrorAction SilentlyContinue | Where-Object {
    try {
        $path = $_.Path
        $path -and $path.StartsWith($gameRoot, [System.StringComparison]::OrdinalIgnoreCase)
    } catch { $false }
}
if ($running) {
    throw 'A process from the Stronghold Crusader DE directory is running; close it before installing.'
}

New-Item -ItemType Directory -Force -Path $destinationDir | Out-Null
if (Test-Path -LiteralPath $destination) {
    $backup = "$destination.previous"
    Copy-Item -LiteralPath $destination -Destination $backup -Force
}
Copy-Item -LiteralPath $source -Destination $destination -Force
$expected = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
$actual = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
if ($expected -ne $actual) { throw 'Copied Vanguard balance DLL does not match its build output.' }
Write-Output "Installed $destination SHA256=$actual (no game launched)"
