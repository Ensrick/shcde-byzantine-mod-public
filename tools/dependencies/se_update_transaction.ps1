# Exact file recovery for the SE updater's already-authorized dependent bundle.
# No process control, ABI implementation, or installation entry point lives here.
function Assert-SEOrdinary([string]$Path) {
 $p=[IO.Path]::GetFullPath($Path)
 while($p){
  if(Test-Path -LiteralPath $p){
   $item=Get-Item -LiteralPath $p -Force
   if(($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0){throw ('Reparse path refused: '+$p)}
  }
  $parent=[IO.Path]::GetDirectoryName($p)
  if($parent -eq $p){break};$p=$parent
 }
}
function Get-SEFileHashOrAbsent([string]$Path) {
 Assert-SEOrdinary $Path
 if(-not(Test-Path -LiteralPath $Path)){return $null}
 if((Get-Item -LiteralPath $Path -Force).PSIsContainer){throw ('Expected ordinary file: '+$Path)}
 return SEHash $Path
}
function Get-SEContainedFile([string]$Root,[string]$Relative) {
 if(-not $Relative -or [IO.Path]::IsPathRooted($Relative) -or $Relative -match '(^|[\\/])\.\.?([\\/]|$)|:'){throw 'Invalid dependent relative path.'}
 $p=[IO.Path]::GetFullPath((Join-Path $Root $Relative));Assert-SEChild $p $Root;Assert-SEOrdinary $p;return $p
}
function Read-SEBundleJSON([string]$Path) {
 Assert-SEOrdinary $Path
 $stream=[IO.File]::OpenRead($Path)
 try{$reader=[IO.BinaryReader]::new($stream);$raw=$reader.ReadBytes(16777217)}finally{$stream.Dispose()}
 if($raw.Length -gt 16777216){throw 'Dependent JSON exceeds 16 MiB.'}
 $text=[Text.UTF8Encoding]::new($false,$true).GetString($raw).TrimStart([char]0xFEFF)
 $sha=[Security.Cryptography.SHA256]::Create()
 try{$hash=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','')}finally{$sha.Dispose()}
 return [pscustomobject]@{Value=(ConvertFrom-Json -InputObject $text);Hash=$hash;ArrayRoot=$text.TrimStart().StartsWith('[')}
}
function Get-SETreeState([string]$Root) {
 Assert-SEOrdinary $Root
 if(-not(Test-Path -LiteralPath $Root)){return [pscustomobject]@{Exists=$false;Rows=@()}}
 if(-not(Get-Item -LiteralPath $Root -Force).PSIsContainer){throw ('Expected directory: '+$Root)}
 $queue=New-Object 'System.Collections.Generic.Queue[string]';$queue.Enqueue($Root)
 $rows=New-Object 'System.Collections.Generic.List[string]'
 while($queue.Count){
  $dir=$queue.Dequeue()
  foreach($p in @(Get-ChildItem -LiteralPath $dir -Force)){
   Assert-SEOrdinary $p.FullName;$rel=$p.FullName.Substring($Root.TrimEnd('\').Length+1)
   if($p.PSIsContainer){$rows.Add('D|'+$rel);$queue.Enqueue($p.FullName)}else{$rows.Add('F|'+$rel+'|'+(SEHash $p.FullName))}
   if($rows.Count -gt 10000){throw 'Owned SE tree exceeds 10000 entries.'}
  }
 }
 return [pscustomobject]@{Exists=$true;Rows=@($rows | Sort-Object)}
}
function Test-SETreeEqual($A,$B) {return ($A.Exists -eq $B.Exists -and (($A.Rows -join "`n") -ceq ($B.Rows -join "`n")))}
function Assert-SELockOwner([string]$Game,[string]$Token) {
 $held=(Read-SEBundleJSON (Join-Path $Game 'BepInEx/byzantine-install.lock')).Value
 if(-not $Token -or ([string]$held.token) -cne $Token){throw 'Install-lock ownership changed; preserve current files and backup for recovery.'}
}
function Copy-SEAtomicFile([string]$Source,[string]$Target,[string]$Candidate,[string]$Before,[string]$Backup) {
 Assert-SEOrdinary $Target
 $temp=$Target+'.se-update-'+[Guid]::NewGuid().ToString('N');$created=$false;$primary=$null
 try{
  $output=[IO.File]::Open($temp,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);$created=$true
  try{$sourceStream=[IO.File]::OpenRead($Source);try{$sourceStream.CopyTo($output);$output.Flush($true)}finally{$sourceStream.Dispose()}}finally{$output.Dispose()}
  if((SEHash $temp) -cne $Candidate){throw 'Root member temporary copy differs.'}
  $current=Get-SEFileHashOrAbsent $Target
  if($current -cne $Before -and -not(-not $current -and -not $Before)){throw 'Root member changed before atomic replacement.'}
  # PowerShell binds ordinary $null to an empty string for this .NET string
  # parameter. NullString passes the managed null required for no extra backup;
  # the verified preimage is already preserved in the transaction backup.
  if($current){[IO.File]::Replace($temp,$Target,[NullString]::Value)}else{[IO.File]::Move($temp,$Target)}
 }catch{$primary=$_;throw}finally{
  try{
   if($created -and (Test-Path -LiteralPath $temp)){
    Assert-SEOrdinary $temp;$kept=Join-Path (Join-Path $Backup 'failed-transfers') ([IO.Path]::GetFileName($temp))
    New-Item -ItemType Directory -Force -Path (Split-Path $kept) | Out-Null
    Move-Item -LiteralPath $temp -Destination $kept
   }
  }catch{if($primary){Write-Warning -WarningAction Continue ('Temporary-copy archival also failed: '+$_.Exception.Message)}else{throw}}
 }
}
function Save-SEDependentBefore([string]$Game,[string]$Bundle,[string]$Backup) {
 $bundleRoot=[IO.Path]::GetFullPath($Bundle);Assert-SEOrdinary $bundleRoot
 if(-not(Test-Path -LiteralPath $bundleRoot -PathType Container)){throw 'Dependent bundle missing.'}
 $rows=New-Object 'System.Collections.Generic.List[object]';$sources=@{};$targets=@{};$absentParents=@{}
 $manifest=Join-Path $bundleRoot 'new-files.json'
 if(Test-Path -LiteralPath $manifest){
  $doc=Read-SEBundleJSON $manifest;if(-not $doc.ArrayRoot){throw 'Dependent new-files must be an array.'};$sources[$manifest]=$doc.Hash
  foreach($r in @($doc.Value | ForEach-Object {$_})){
   $target=Get-SEContainedFile $Game ([string]$r.target);$source=Get-SEContainedFile $bundleRoot ([string]$r.source)
   $rows.Add([pscustomobject]@{Target=$target;Source=$source;Before=([string]$r.replaces).ToUpperInvariant();Candidate=([string]$r.sha256).ToUpperInvariant()})
  }
 }
 foreach($receipt in @(Get-ChildItem -LiteralPath $bundleRoot -Filter '*.receipt.json' -File)){
  $doc=Read-SEBundleJSON $receipt.FullName;$r=$doc.Value;$sources[$receipt.FullName]=$doc.Hash
  if(-not [IO.Path]::IsPathRooted([string]$r.input.path)){throw 'Migration input must be an absolute installed path.'}
  $target=[IO.Path]::GetFullPath([string]$r.input.path);Assert-SEChild $target (Join-Path $Game 'BepInEx/plugins');Assert-SEOrdinary $target
  $source=Get-SEContainedFile $bundleRoot ($receipt.Name.Substring(0,$receipt.Name.Length-'.receipt.json'.Length)+'.dll')
  $rows.Add([pscustomobject]@{Target=$target;Source=$source;Before=([string]$r.input.sha256).ToUpperInvariant();Candidate=([string]$r.output.sha256).ToUpperInvariant()})
 }
 if($rows.Count -eq 0 -or $rows.Count -gt 4096){throw 'Dependent target count invalid.'}
 $frozen=Join-Path $Backup 'dependent-bundle';$beforeRoot=Join-Path $Backup 'dependent-before'
 foreach($dir in @($frozen,$beforeRoot)){Assert-SEOrdinary $dir;if(Test-Path -LiteralPath $dir){throw 'Dependent snapshot path already exists.'};New-Item -ItemType Directory -Path $dir | Out-Null}
 foreach($r in $rows){
  Assert-SEChild $r.Target (Join-Path $Game 'BepInEx/plugins')
  if($r.Target.StartsWith((Join-Path $Game 'BepInEx/plugins/000shcdese').TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Dependent target overlaps official SE.'}
  $key=$r.Target.ToUpperInvariant();if($targets.ContainsKey($key)){throw 'Duplicate dependent target.'};$targets[$key]=$true
  if($r.Candidate -notmatch '^[0-9A-F]{64}$' -or ($r.Before -and $r.Before -notmatch '^[0-9A-F]{64}$')){throw 'Dependent hash invalid.'}
  $actual=Get-SEFileHashOrAbsent $r.Target
  if($actual -cne $r.Before -and -not(-not $actual -and -not $r.Before)){throw ('Dependent preimage changed: '+$r.Target)}
  if((Get-SEFileHashOrAbsent $r.Source) -cne $r.Candidate){throw 'Dependent candidate hash mismatch.'}
  $parent=[IO.Path]::GetDirectoryName($r.Target);$plugins=[IO.Path]::GetFullPath((Join-Path $Game 'BepInEx/plugins'))
  while(-not $parent.Equals($plugins,[StringComparison]::OrdinalIgnoreCase)){
   Assert-SEChild $parent $plugins;Assert-SEOrdinary $parent
   if(-not(Test-Path -LiteralPath $parent)){$absentParents[$parent]=$true}elseif(-not(Get-Item -LiteralPath $parent -Force).PSIsContainer){throw 'Dependent parent is not a directory.'}
   $parent=[IO.Path]::GetDirectoryName($parent)
  }
  $sources[$r.Source]=$r.Candidate
  $rel=$r.Target.Substring($Game.TrimEnd('\').Length+1);$saved=Join-Path $beforeRoot $rel
  if($r.Before){New-Item -ItemType Directory -Force -Path (Split-Path $saved) | Out-Null;Copy-Item -LiteralPath $r.Target -Destination $saved;if((SEHash $saved) -cne $r.Before){throw 'Dependent backup hash mismatch.'}}
  Add-Member -InputObject $r -NotePropertyName Saved -NotePropertyValue $saved
 }
 foreach($source in $sources.Keys){
  $rel=$source.Substring($bundleRoot.TrimEnd('\').Length+1);$dest=Get-SEContainedFile $frozen $rel
  New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
  Copy-Item -LiteralPath $source -Destination $dest
  if((SEHash $dest) -cne $sources[$source] -or (SEHash $source) -cne $sources[$source]){throw 'Dependent freeze input changed.'}
 }
 $result=[pscustomobject]@{Game=$Game;Rows=@($rows | ForEach-Object {$_});AbsentParentDirectories=@($absentParents.Keys);Frozen=$frozen;FrozenState=(Get-SETreeState $frozen)}
 Assert-SEDependentState $result 'before'
 [IO.File]::WriteAllText((Join-Path $Backup 'dependent-before.json'),($result | ConvertTo-Json -Depth 8)+"`n",[Text.UTF8Encoding]::new($false))
 return $result
}
function Assert-SEDependentState($Snapshot,[string]$Mode) {
 if(-not $Snapshot){return}
 foreach($r in $Snapshot.Rows){
  $actual=Get-SEFileHashOrAbsent $r.Target
  if($Mode -ceq 'before'){$expected=$r.Before}elseif($Mode -ceq 'after'){$expected=$r.Candidate}else{
   if($actual -and $actual -cne $r.Before -and $actual -cne $r.Candidate){throw ('Foreign dependent bytes preserved; recovery refused: '+$r.Target)}
   if($r.Before -and (Get-SEFileHashOrAbsent $r.Saved) -cne $r.Before){throw 'Dependent backup changed.'};continue
  }
  if($actual -cne $expected -and -not(-not $actual -and -not $expected)){throw ('Unexpected dependent '+$Mode+' state: '+$r.Target)}
 }
}
function Save-SEFailedFile([string]$Target,[string]$Saved,[string]$Expected) {
 if(-not(Test-Path -LiteralPath $Target)){return}
 if((Get-SEFileHashOrAbsent $Target) -cne $Expected){throw 'Candidate changed before archival.'}
 Assert-SEOrdinary $Saved;if(Test-Path -LiteralPath $Saved){throw 'Candidate archive already exists.'}
 New-Item -ItemType Directory -Force -Path (Split-Path $Saved) | Out-Null
 Move-Item -LiteralPath $Target -Destination $Saved
 if((SEHash $Saved) -cne $Expected){throw 'Candidate archive differs.'}
}
function Restore-SEDependentBefore($Snapshot,[string]$Game,[string]$Backup,[string]$Token) {
 if(-not $Snapshot){return};Assert-SEDependentState $Snapshot 'recoverable'
 foreach($r in $Snapshot.Rows){
  Assert-SEGameClosed;Assert-SELockOwner $Game $Token;$actual=Get-SEFileHashOrAbsent $r.Target
  if($actual -and $actual -ceq $r.Before){continue}
  if($actual){Save-SEFailedFile $r.Target (Join-Path (Join-Path $Backup 'failed-dependents') $r.Target.Substring($Game.TrimEnd('\').Length+1)) $r.Candidate}
  if($r.Before){New-Item -ItemType Directory -Force -Path (Split-Path $r.Target) | Out-Null;Copy-Item -LiteralPath $r.Saved -Destination $r.Target;if((SEHash $r.Target) -cne $r.Before){throw 'Dependent restoration differs.'}}
 }
 Assert-SEDependentState $Snapshot 'before'
 foreach($dir in @($Snapshot.AbsentParentDirectories | Sort-Object {$_.Length} -Descending)){
  Assert-SEGameClosed;Assert-SELockOwner $Game $Token;Assert-SEOrdinary $dir;Assert-SEChild $dir (Join-Path $Game 'BepInEx/plugins')
  if(Test-Path -LiteralPath $dir){
   if(-not(Get-Item -LiteralPath $dir -Force).PSIsContainer -or @(Get-ChildItem -LiteralPath $dir -Force).Count){throw ('New parent has foreign contents; preserved: '+$dir)}
   [IO.Directory]::Delete($dir,$false)
  }
 }
}
function Assert-SEDependentReceipt([string]$Path,$Snapshot,[string]$Game,[string]$Backup,[string]$Repo) {
 if(-not [IO.Path]::IsPathRooted($Path)){$Path=Join-Path $Repo $Path}
 $Path=[IO.Path]::GetFullPath($Path);Assert-SEChild $Path (Join-Path $Backup 'dependent-receipts');Assert-SEOrdinary $Path
 $rec=(Read-SEBundleJSON $Path).Value
 if($rec.schema -cne 'byzantine_abi_migration_install/1' -or -not([IO.Path]::GetFullPath([string]$rec.game)).Equals($Game,[StringComparison]::OrdinalIgnoreCase)){throw 'Dependent receipt schema/game differs.'}
 if(([string]$rec.seSha256).ToUpperInvariant() -cne (SEHash (Join-Path $Game 'BepInEx/plugins/000shcdese/SHCDESE.dll'))){throw 'Dependent receipt SE hash differs.'}
 if(($rec.abicheckAfterExit -isnot [int] -and $rec.abicheckAfterExit -isnot [long]) -or $rec.abicheckAfterExit -ne 0){throw 'Dependent receipt final native ABI did not pass.'}
 $actual=New-Object 'System.Collections.Generic.List[string]'
 foreach($r in @($rec.items | ForEach-Object {$_})){
  if($null -eq $r){continue};$target=Get-SEContainedFile $Game ([string]$r.target)
  $actual.Add($target.ToUpperInvariant()+'|'+([string]$r.inputSha256).ToUpperInvariant()+'|'+([string]$r.installedSha256).ToUpperInvariant())
 }
 foreach($r in @($rec.newFiles | ForEach-Object {$_})){
  if($null -eq $r){continue};$target=Get-SEContainedFile $Game ([string]$r.target)
  $actual.Add($target.ToUpperInvariant()+'|'+([string]$r.inputSha256).ToUpperInvariant()+'|'+([string]$r.sha256).ToUpperInvariant())
 }
 $expected=@($Snapshot.Rows | ForEach-Object {$_.Target.ToUpperInvariant()+'|'+$_.Before+'|'+$_.Candidate} | Sort-Object)
 if(((@($actual | Sort-Object)) -join "`n") -cne ($expected -join "`n")){throw 'Dependent receipt target/hash domain differs.'}
 return $Path
}
