[CmdletBinding()]
param([Parameter(Mandatory)][string]$GamePath,[Parameter(Mandatory)][string]$OutputPath,
      [string]$PackageCache)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
if(-not $PackageCache){$PackageCache=Join-Path ([IO.Path]::GetTempPath()) 'ib-cheer-dependencies-20261008'}
New-Item -ItemType Directory -Force -Path $PackageCache | Out-Null
$seOut=$OutputPath+'.se.json'
& (Join-Path $repo 'tools/dependencies/check_script_extender.ps1') -GamePath $GamePath -OutputPath $seOut | Out-Null
$se=Get-Content -LiteralPath $seOut -Raw | ConvertFrom-Json
if(-not $se.passed){throw 'Script Extender currency gate failed.'}
$nonce=[Guid]::NewGuid().ToString('N')
$packages=@(Invoke-RestMethod ('https://gitlab.com/api/v4/projects/74440776/packages?package_type=generic&package_name=shcdese&per_page=100&order_by=created_at&sort=desc&check='+$nonce) | ForEach-Object {$_})
$package=@($packages|Where-Object {$_.name -ceq 'shcdese' -and $_.version -ceq $se.latestTag.TrimStart('v')})
if($package.Count -ne 1){throw 'Unknown official SE package identity.'}
$files=@(Invoke-RestMethod ('https://gitlab.com/api/v4/projects/74440776/packages/'+$package[0].id+'/package_files?per_page=100&check='+$nonce) | ForEach-Object {$_})
$archive=@($files|Where-Object file_name -eq 'SHCDESE.zip')
if($archive.Count -ne 1){throw 'Unknown official SE package digest.'}
$seZip=Join-Path $PackageCache ('SHCDESE_'+$package[0].version+'.zip')
if(-not(Test-Path -LiteralPath $seZip)){
 Invoke-WebRequest ('https://gitlab.com/api/v4/projects/74440776/packages/generic/shcdese/'+$package[0].version+'/SHCDESE.zip') -OutFile $seZip
}
$bootstrap=Invoke-RestMethod ('https://api.github.com/repos/BepInEx/BepInEx/releases/latest?check='+$nonce)
if($bootstrap.prerelease -or $bootstrap.draft -or $bootstrap.tag_name -notmatch '^v5\.4\.') {throw 'Supported BepInEx5 stable authority changed; review required.'}
$asset=@($bootstrap.assets|Where-Object name -eq ('BepInEx_win_x64_'+$bootstrap.tag_name.TrimStart('v')+'.zip'))
if($asset.Count -ne 1 -or $asset[0].digest -notmatch '^sha256:[0-9a-f]{64}$'){throw 'Unknown official BepInEx archive digest.'}
$bepZip=Join-Path $PackageCache $asset[0].name
if(-not(Test-Path -LiteralPath $bepZip)){Invoke-WebRequest $asset[0].browser_download_url -OutFile $bepZip}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$members=New-Object System.Collections.Generic.List[object]
foreach($spec in @(@{kind='SE';zip=$seZip;sha=$archive[0].file_sha256},@{kind='BepInEx';zip=$bepZip;sha=$asset[0].digest.Substring(7)})){
 if((Get-FileHash -LiteralPath $spec.zip).Hash -ine $spec.sha){throw 'Official dependency package digest mismatch.'}
 $zip=[IO.Compression.ZipFile]::OpenRead($spec.zip)
 try{
  foreach($e in $zip.Entries){
   if($e.FullName.EndsWith('/')){continue}
   if($e.FullName -match '(^/|:|\\|(^|/)\.\.?(/|$))'){throw 'Unsafe official package member.'}
   # Config/default launcher switches remain author-owned; executable bundle members must match.
   if($e.FullName.StartsWith('BepInEx/config/') -or $e.FullName -in @('doorstop_config.ini','changelog.txt')){continue}
   $path=[IO.Path]::GetFullPath((Join-Path $GamePath $e.FullName))
   if(-not $path.StartsWith([IO.Path]::GetFullPath($GamePath).TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Dependency member escapes game.'}
   $sha=[Security.Cryptography.SHA256]::Create();$stream=$e.Open()
   try{$digest=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','')}finally{$stream.Dispose();$sha.Dispose()}
   if(-not(Test-Path -LiteralPath $path) -or (Get-FileHash -LiteralPath $path).Hash -ine $digest){throw "Installed $($spec.kind) member is not current official bundle: $($e.FullName)"}
   $members.Add([ordered]@{kind=$spec.kind;path=$e.FullName;sha256=$digest})
  }
 }finally{$zip.Dispose()}
}
$record=[ordered]@{schema='icon-bearer-dependency-stack/1';checkedAtUtc=[DateTime]::UtcNow.ToString('o');passed=$true;
 scriptExtender=$se;bootstrap=[ordered]@{tag=$bootstrap.tag_name;officialRelease=$bootstrap.html_url;archiveSha256=$asset[0].digest.Substring(7)};
 seArchiveSha256=$archive[0].file_sha256;members=$members.ToArray();configPreserved=$true;
 limits='Fresh currency and complete executable bundle authenticity; feature activation and live acceptance require separate evidence.'}
[IO.File]::WriteAllText([IO.Path]::GetFullPath($OutputPath),($record|ConvertTo-Json -Depth 12))
Write-Output "DEPENDENCY STACK PASS: latest official SE $($package[0].version), BepInEx $($bootstrap.tag_name), $($members.Count) exact executable bundle members."
