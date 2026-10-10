$ErrorActionPreference='Stop'
$lordSource=Join-Path $PSScriptRoot 'stop_unstable_combo_v1.ps1'
$lordCode=Get-Content -Raw -LiteralPath $lordSource
$lordCode=$lordCode.Replace('stopped_warmup_evidence_v1','stopped_warmup_evidence_v2')
$lordOld=@'
 $lordBefore=Get-FileHash -LiteralPath $lordFile -Algorithm SHA256
 $lordCopy=Join-Path $lordArchive ([IO.Path]::GetFileName($lordFile))
 Copy-Item -LiteralPath $lordFile -Destination $lordCopy
 $lordAfter=Get-FileHash -LiteralPath $lordFile -Algorithm SHA256
 $lordSnapshots+=@{file=[IO.Path]::GetFileName($lordFile);copiedSha256=(Get-FileHash -LiteralPath $lordCopy -Algorithm SHA256).Hash;sourceStableDuringCopy=($lordBefore.Hash -eq $lordAfter.Hash)}
'@
$lordNew=@'
 $lordStream=[IO.File]::Open($lordFile,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
 $lordMemory=[IO.MemoryStream]::new()
 try{$lordStream.CopyTo($lordMemory);$lordBytes=$lordMemory.ToArray()}finally{$lordStream.Dispose();$lordMemory.Dispose()}
 $lordCopy=Join-Path $lordArchive ([IO.Path]::GetFileName($lordFile))
 [IO.File]::WriteAllBytes($lordCopy,$lordBytes)
 $lordStream=[IO.File]::Open($lordFile,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
 $lordMemory=[IO.MemoryStream]::new()
 try{$lordStream.CopyTo($lordMemory);$lordLater=$lordMemory.ToArray()}finally{$lordStream.Dispose();$lordMemory.Dispose()}
 $lordFirstHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($lordBytes))
 $lordSecondHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($lordLater))
 $lordSnapshots+=@{file=[IO.Path]::GetFileName($lordFile);copiedSha256=$lordFirstHash;sourceStableDuringCopy=($lordFirstHash -eq $lordSecondHash)}
'@
if(-not $lordCode.Contains($lordOld)){throw 'Frozen source marker changed'}
$lordCode=$lordCode.Replace($lordOld,$lordNew)
Invoke-Expression $lordCode
