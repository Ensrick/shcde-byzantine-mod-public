[CmdletBinding()]
param([string]$ReceiptPath=(Join-Path $PSScriptRoot 'installed.json'))
$ErrorActionPreference='Stop'
if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) { throw 'Close the game first; it was not stopped.' }
$receipt=Get-Content -LiteralPath $ReceiptPath -Raw | ConvertFrom-Json
$expected='C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\plugins\HospitallerTest'
$target=[IO.Path]::GetFullPath($receipt.target)
if($target -ine $expected) { throw 'Rollback outside exact owned test folder.' }
$backup=$null
if($receipt.backup) {
    $backup=[IO.Path]::GetFullPath($receipt.backup)
    if(-not $backup.StartsWith('D:\CodexArtScratch\hospitaller-test-backups\',[StringComparison]::OrdinalIgnoreCase) -or
        -not (Test-Path -LiteralPath $backup -PathType Container)) { throw 'Unsafe or missing backup scope.' }
}
foreach($file in $receipt.files) {
    $path=Join-Path $target $file.path
    if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -cne $file.sha256) { throw "Changed file: $path" }
}
if(@(Get-ChildItem -LiteralPath $target -Recurse -File).Count -ne @($receipt.files).Count) { throw 'Unreceipted files; refusing rollback.' }
$archive=Join-Path 'D:\CodexArtScratch\hospitaller-test-backups' ('disabled-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path (Split-Path $archive -Parent) -Force)
Move-Item -LiteralPath $target -Destination $archive
if($backup) {
    Move-Item -LiteralPath $backup -Destination $target
}
Write-Output "Test add-on rolled back. Disabled package preserved at $archive. Other plug-ins and game unchanged."
