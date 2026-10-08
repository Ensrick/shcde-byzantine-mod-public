# Offline whole-install link/native-site gate. Never starts the game.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$GamePath,
      [Parameter(Mandatory=$true)][string]$RepoPath,
      [Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference='Stop'
$checker=Join-Path $RepoPath 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
if(-not (Test-Path -LiteralPath $checker)){throw 'Required committed AbiCheck build is missing; build tools/abi/AbiCheck first.'}
$output=& dotnet $checker --game $GamePath --native --json $OutputPath 2>&1
$result=$LASTEXITCODE
[IO.File]::WriteAllText(($OutputPath+'.log'),($output -join [Environment]::NewLine))
if($result -ne 0){throw ('Whole-install ABI blocked; no ready-for-test claim: '+($output | Select-Object -Last 1))}
$record=Get-Content -LiteralPath $OutputPath -Raw | ConvertFrom-Json
if($record.Summary.Broken -ne 0 -or -not $record.NativeSha256 -or $record.SeHookMatches -le 0){throw 'Incomplete whole-install ABI/native-site evidence.'}
Write-Host ($output | Select-Object -Last 1)
