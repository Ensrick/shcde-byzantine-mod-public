param([switch]$Execute)
$ErrorActionPreference = 'Stop'
$brRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$brSource = 'D:\CodexArtReviews\border_rider_game_ready_r138'
$brDestination = Join-Path $env:USERPROFILE '.codex\art-scratch\border_rider_game_ready_r138'
$brLink = Join-Path $PSScriptRoot '_work'
$brOldLink = Join-Path $PSScriptRoot '_work_D_original'
$brResolvedSource = [IO.Path]::GetFullPath($brSource).TrimEnd('\')
$brResolvedDestination = [IO.Path]::GetFullPath($brDestination).TrimEnd('\')
if ($brResolvedSource -ne 'D:\CodexArtReviews\border_rider_game_ready_r138' -or
    $brResolvedDestination -ne [IO.Path]::GetFullPath((Join-Path $env:USERPROFILE '.codex\art-scratch\border_rider_game_ready_r138'))) { throw 'Unexpected move target' }
if ((Get-Item -LiteralPath $brLink).LinkType -ne 'Junction' -or
    (Get-Item -LiteralPath $brLink).Target -ne $brSource) { throw 'Unexpected scratch junction' }
$brRunning = Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|blender' -and $_.CommandLine -match 'game_ready_r138/(run_export|render|finish|pack).py' }
if ($brRunning) { throw 'Export must be stopped before migration' }
$brFiles = @(Get-ChildItem -LiteralPath $brSource -File -Recurse)
$brBytes = ($brFiles | Measure-Object Length -Sum).Sum
$brFree = ([IO.DriveInfo]::new('C:\')).AvailableFreeSpace
if ($brFree -lt $brBytes + 20GB) { throw 'Not enough free space plus reserve' }
@{source=$brSource;destination=$brDestination;files=$brFiles.Count;bytes=$brBytes;free=$brFree;execute=[bool]$Execute} | ConvertTo-Json
if (-not $Execute) { return }
if (Test-Path -LiteralPath $brDestination) { throw 'Destination must be new' }
New-Item -ItemType Directory -Path $brDestination | Out-Null
$brCount = 0
foreach ($brFile in $brFiles) {
    $brRelative = [IO.Path]::GetRelativePath($brSource, $brFile.FullName)
    $brTarget = [IO.Path]::GetFullPath((Join-Path $brDestination $brRelative))
    if (-not $brFile.FullName.StartsWith($brResolvedSource + '\') -or
        -not $brTarget.StartsWith($brResolvedDestination + '\')) { throw 'Move escaped owned scratch directory' }
    $brParent = [IO.Path]::GetDirectoryName($brTarget)
    if (-not (Test-Path -LiteralPath $brParent)) { New-Item -ItemType Directory -Path $brParent | Out-Null }
    Move-Item -LiteralPath $brFile.FullName -Destination $brTarget
    if ((Get-Item -LiteralPath $brTarget).Length -ne $brFile.Length) { throw 'Moved size mismatch' }
    $brCount++
    if ($brCount % 2000 -eq 0) { Write-Output "MOVED $brCount / $($brFiles.Count)" }
}
Move-Item -LiteralPath $brLink -Destination $brOldLink
New-Item -ItemType Junction -Path $brLink -Value $brDestination | Out-Null
@{files=$brCount;bytes=$brBytes;source=$brSource;destination=$brDestination;ended=[DateTimeOffset]::UtcNow.ToString('o');source_directories_preserved=$true} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $brDestination 'migration_receipt.json')
Write-Output 'MIGRATION COMPLETE: owned files moved; empty source directories and old junction retained'
