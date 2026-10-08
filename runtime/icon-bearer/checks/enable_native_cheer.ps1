param([Parameter(Mandatory)][string]$GamePath,[Parameter(Mandatory)][string]$BackupPath)
$ErrorActionPreference='Stop'
if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){throw 'Game running; Cheer config change refused.'}
$path=Join-Path $GamePath 'BepInEx/config/ByzantinePreview.cfg'
$before=[IO.File]::ReadAllText($path)
$matches=[regex]::Matches($before,'(?m)^BroadCheer = (true|false)\r?$')
if($matches.Count -ne 1){throw 'Ambiguous or missing native Cheer config.'}
if($matches[0].Groups[1].Value -ceq 'true'){return @{changed=$false;sha256=(Get-FileHash -LiteralPath $path).Hash}}
if(Test-Path -LiteralPath $BackupPath){throw 'Use fresh Cheer configuration backup.'}
New-Item -ItemType Directory -Force -Path (Split-Path $BackupPath) | Out-Null
Copy-Item -LiteralPath $path -Destination $BackupPath
$after=$before.Replace('BroadCheer = false','BroadCheer = true')
if($after.Replace('BroadCheer = true','BroadCheer = false') -cne $before){throw 'Unexpected config delta.'}
try{
 if([IO.File]::ReadAllText($path) -cne $before){throw 'Preview config changed during staging.'}
 [IO.File]::WriteAllText($path,$after,(New-Object Text.UTF8Encoding($false)))
 if([IO.File]::ReadAllText($path) -cne $after){throw 'Cheer configuration verification failed.'}
 return @{changed=$true;sha256=(Get-FileHash -LiteralPath $path).Hash;baselineSha256=(Get-FileHash -LiteralPath $BackupPath).Hash;
   setting='Editor/BroadCheer=true';reason='Native menu auxiliary button must start the shared developer audition; no DLL/UI edit.'}
}catch{Copy-Item -LiteralPath $BackupPath -Destination $path -Force;throw}
