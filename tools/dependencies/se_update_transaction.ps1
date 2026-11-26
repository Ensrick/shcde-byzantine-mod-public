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
 # A killed copy may leave a partial file. Keep transfers outside every game
 # scanning path; only the final same-volume rename can change the live target.
 $transfer=Join-Path $Backup 'pending-transfers';Assert-SEOrdinary $transfer
 New-Item -ItemType Directory -Force -Path $transfer | Out-Null
 $temp=Join-Path $transfer (([IO.Path]::GetFileName($Target))+'.se-update-'+[Guid]::NewGuid().ToString('N'));$created=$false;$primary=$null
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

# Durable recovery belongs to this existing transaction owner. These records are
# written before a live rename, not inferred from a success receipt after a crash.
function Write-SERecoveryJSON([string]$Path,$Value,[switch]$CreateOnly) {
 Assert-SEOrdinary $Path
 $raw=[Text.UTF8Encoding]::new($false).GetBytes(($Value | ConvertTo-Json -Depth 16)+"`n")
 if($raw.Length -gt 16777216){throw 'Recovery record exceeds 16 MiB.'}
 $temp=$Path+'.pending-'+[Guid]::NewGuid().ToString('N')
 $stream=[IO.FileStream]::new($temp,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None,4096,[IO.FileOptions]::WriteThrough)
 try{$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
 if(-not $CreateOnly -and (Test-Path -LiteralPath $Path)){[IO.File]::Replace($temp,$Path,[NullString]::Value)}else{[IO.File]::Move($temp,$Path)}
}
function Add-SERecoveryIntent([string]$Backup,[string]$Action,[string]$Relative='') {
 $path=Join-Path $Backup 'transaction-intents.jsonl';Assert-SEOrdinary $path
 $raw=[Text.UTF8Encoding]::new($false).GetBytes((@{atUtc=[DateTimeOffset]::UtcNow.ToString('o');action=$Action;relative=$Relative} | ConvertTo-Json -Compress)+"`n")
 $stream=[IO.FileStream]::new($path,[IO.FileMode]::Append,[IO.FileAccess]::Write,[IO.FileShare]::Read,4096,[IO.FileOptions]::WriteThrough)
 try{if($stream.Length+$raw.Length -gt 1048576){throw 'Recovery intents exceed 1 MiB.'};$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
}
function Get-SEProtectedState([string]$Game,[string[]]$Exclude=@()) {
 $owned=@('BepInEx/plugins/000shcdese','BepInEx/patchers/SHCDESE.KillSwitch')
 $lines=@(Get-ChildItem -LiteralPath (Join-Path $Game 'BepInEx/plugins'),(Join-Path $Game 'BepInEx/config'),(Join-Path $Game 'BepInEx/patchers') -Recurse -File | Where-Object {
  $full=$_.FullName; -not(@($owned | Where-Object {$full.StartsWith((Join-Path $Game $_)+'\',[StringComparison]::OrdinalIgnoreCase)}).Count) -and -not(@($Exclude | Where-Object {$full.Equals($_,[StringComparison]::OrdinalIgnoreCase)}).Count)
 } | ForEach-Object {$_.FullName.Substring($Game.Length+1)+'|'+(SEHash $_.FullName)} | Sort-Object)
 return $lines -join "`n"
}
function Save-SEUpdatePrestate([string]$Game,[string]$Backup,[string]$Output,[string]$Token,[string]$Version,[string]$PackageHash,[string]$BaselineHash,$OwnedBefore,$OwnedCandidate,$Entries,$Dependent,[string]$Protected,[string]$ProtectedOutsideDependent,[string]$OwnerResultPath) {
 $path=Join-Path $Backup 'transaction-prestate.json'
 if(Test-Path -LiteralPath $path){throw 'Recovery prestate already exists.'}
 $trees=@('BepInEx/plugins/000shcdese','BepInEx/patchers/SHCDESE.KillSwitch' | ForEach-Object {[pscustomobject]@{Relative=$_;Before=$OwnedBefore[$_];Candidate=$OwnedCandidate[$_]}})
 $roots=New-Object 'System.Collections.Generic.List[object]'
 foreach($entry in $Entries){
  $rel=[string]$entry.path
  if($rel.StartsWith('BepInEx/plugins/') -or $rel.StartsWith('BepInEx/patchers/')){continue}
  $target=Get-SEContainedFile $Game $rel
  if($rel.StartsWith('BepInEx/config/') -and (Test-Path -LiteralPath $target)){continue}
  $before=Get-SEFileHashOrAbsent $target;$saved=Get-SEContainedFile $Backup $rel
  if($before){New-Item -ItemType Directory -Force -Path (Split-Path $saved) | Out-Null;Copy-Item -LiteralPath $target -Destination $saved;if((SEHash $saved) -cne $before){throw 'Root preimage backup differs.'}}
  $roots.Add([pscustomobject]@{Relative=$rel;Before=$before;Candidate=[string]$entry.sha256})
 }
 $owner=[Diagnostics.Process]::GetCurrentProcess()
 $state=[pscustomobject]@{schema='official_se_update_prestate/1';id=[Guid]::NewGuid().ToString('N');Game=$Game;Backup=$Backup;Output=$Output;Token=$Token;Version=$Version;PackageHash=$PackageHash;BaselineHash=$BaselineHash;OwnerResultPath=$OwnerResultPath;WriterPid=$PID;WriterStartFileTime=$owner.StartTime.ToFileTimeUtc();Owned=$trees;Roots=$roots.ToArray();Dependent=$Dependent;Protected=$Protected;ProtectedOutsideDependent=$ProtectedOutsideDependent}
 Assert-SEGameClosed;Assert-SELockOwner $Game $Token
 foreach($r in $trees){if(-not(Test-SETreeEqual (Get-SETreeState (Join-Path $Game $r.Relative)) $r.Before)){throw 'Owned prestate changed before durable preparation.'}}
 foreach($r in $roots){$actual=Get-SEFileHashOrAbsent (Join-Path $Game $r.Relative);if($actual -cne $r.Before -and -not(-not $actual -and -not $r.Before)){throw 'Root prestate changed before durable preparation.'}}
 Assert-SEDependentState $Dependent 'before'
 if((Get-SEProtectedState $Game) -cne $Protected){throw 'Protected prestate changed before durable preparation.'}
 Write-SERecoveryJSON $path $state -CreateOnly
 # The first flushed intent pins the complete prestate. A partial final intent
 # after process death is immaterial: recovery validates actual old/new states.
 Add-SERecoveryIntent $Backup 'prepared' (SEHash $path)
 return $state
}
function Read-SEUpdatePrestate([string]$Game,[string]$Backup,[string]$Output,[string]$Version,[string]$PackageHash,[string]$BaselineHash) {
 $path=Join-Path $Backup 'transaction-prestate.json';$doc=Read-SEBundleJSON $path;$s=$doc.Value
 $intents=Join-Path $Backup 'transaction-intents.jsonl';Assert-SEOrdinary $intents
 $header=([IO.File]::ReadLines($intents) | Select-Object -First 1) | ConvertFrom-Json
 if($header.action -cne 'prepared' -or $header.relative -cne $doc.Hash){throw 'Recovery prestate integrity differs.'}
 if($s.schema -cne 'official_se_update_prestate/1' -or $s.id -notmatch '^[0-9a-f]{32}$' -or $s.Game -cne $Game -or $s.Backup -cne $Backup -or $s.Output -cne $Output -or $s.Version -cne $Version -or $s.PackageHash -ine $PackageHash -or $s.BaselineHash -ine $BaselineHash){throw 'Recovery request differs from the durable transaction.'}
 $names=@($s.Owned | ForEach-Object {$_.Relative})
 if(($names -join '|') -cne 'BepInEx/plugins/000shcdese|BepInEx/patchers/SHCDESE.KillSwitch'){throw 'Recovery owned domain differs.'}
 foreach($r in @($s.Roots)){
  if($r.Relative -notmatch '^(msvcp140\.dll|shcde-vanilla\.(bat|sh)|BepInEx/config/[^/\\]+)$'){throw 'Recovery root domain differs.'}
  $null=Get-SEContainedFile $Game $r.Relative;$null=Get-SEContainedFile $Backup $r.Relative
 }
 return $s
}
function Revoke-SEUpdateReceipts($State) {
 foreach($item in @(@{Path=$State.Output;Name='output.json'},@{Path=(Join-Path $State.Backup 'receipt.json');Name='backup.json'})){
  if(-not(Test-Path -LiteralPath $item.Path -PathType Leaf)){continue}
  $r=$null;try{$r=(Read-SEBundleJSON $item.Path).Value}catch{}
  if($null -eq $r -or $r.schema -cne 'official_se_dependency_update/1' -or $r.transactionId -cne $State.id){Add-SERecoveryIntent $State.Backup 'foreign-receipt-preserved' $item.Path;Write-Warning -WarningAction Continue 'Foreign receipt preserved; it does not describe this recovery.';continue}
  $saved=Join-Path $State.Backup ('revoked-receipts/'+$item.Name)
  Assert-SEOrdinary $saved;if(Test-Path -LiteralPath $saved){throw 'Revoked receipt archive already exists.'}
  New-Item -ItemType Directory -Force -Path (Split-Path $saved) | Out-Null
  Move-Item -LiteralPath $item.Path -Destination $saved
 }
}
function Restore-SEUpdatePrestate($State,[string]$Game,[string]$Backup,[string]$Token) {
 Assert-SEGameClosed;Assert-SELockOwner $Game $Token
 if($State.Game -cne $Game -or $State.Backup -cne $Backup){throw 'Recovery roots differ.'}
 # Validate the entire domain before moving even one member. Unrecognized
 # bytes/foreign lock/game activity retain the hold and all forensic evidence.
 Assert-SEDependentState $State.Dependent 'recoverable'
 $exclude=@();if($State.Dependent){$exclude=@($State.Dependent.Rows | ForEach-Object {$_.Target})}
 if((Get-SEProtectedState $Game $exclude) -cne $State.ProtectedOutsideDependent){throw 'Foreign protected cohort preserved; recovery refused before mutation.'}
 foreach($r in @($State.Owned)){
  $target=Join-Path $Game $r.Relative;$saved=Join-Path $Backup $r.Relative
  Assert-SEChild $target $Game;Assert-SEChild $saved $Backup
  $actual=Get-SETreeState $target
  if($actual.Exists -and -not(Test-SETreeEqual $actual $r.Before) -and -not(Test-SETreeEqual $actual $r.Candidate)){throw ('Foreign SE tree preserved; recovery refused: '+$r.Relative)}
  if(-not(Test-SETreeEqual $actual $r.Before) -and -not(Test-SETreeEqual (Get-SETreeState $saved) $r.Before)){throw 'Old SE backup changed.'}
 }
 foreach($r in @($State.Roots)){
  $actual=Get-SEFileHashOrAbsent (Join-Path $Game $r.Relative)
  if($actual -and $actual -cne $r.Before -and $actual -cne $r.Candidate){throw ('Foreign root bytes preserved; recovery refused: '+$r.Relative)}
  if($r.Before -and (Get-SEFileHashOrAbsent (Join-Path $Backup $r.Relative)) -cne $r.Before){throw 'Old root backup changed.'}
 }
 Revoke-SEUpdateReceipts $State
 Add-SERecoveryIntent $Backup 'restore-begin'
 Restore-SEDependentBefore $State.Dependent $Game $Backup $Token
 foreach($r in @($State.Roots)){
  Assert-SEGameClosed;Assert-SELockOwner $Game $Token
  $target=Join-Path $Game $r.Relative;$saved=Join-Path $Backup $r.Relative;$actual=Get-SEFileHashOrAbsent $target
  if($actual -ceq $r.Before -or (-not $actual -and -not $r.Before)){continue}
  Add-SERecoveryIntent $Backup 'restore-root' $r.Relative
  if($actual){Save-SEFailedFile $target (Join-Path $Backup ('failed-new/'+$r.Relative)) $r.Candidate}
  if($r.Before){Copy-SEAtomicFile $saved $target $r.Before $null $Backup}
 }
 foreach($r in @($State.Owned)){
  Assert-SEGameClosed;Assert-SELockOwner $Game $Token
  $target=Join-Path $Game $r.Relative;$saved=Join-Path $Backup $r.Relative
  if(Test-SETreeEqual (Get-SETreeState $target) $r.Before){continue}
  Add-SERecoveryIntent $Backup 'restore-owned' $r.Relative
  if(Test-Path -LiteralPath $target){$failed=Join-Path $Backup ('failed-new/'+$r.Relative);Assert-SEOrdinary $failed;if(Test-Path -LiteralPath $failed){throw 'SE candidate archive already exists.'};New-Item -ItemType Directory -Force -Path (Split-Path $failed) | Out-Null;Move-Item -LiteralPath $target -Destination $failed}
  if($r.Before.Exists){Move-Item -LiteralPath $saved -Destination $target}
 }
 Assert-SEDependentState $State.Dependent 'before'
 foreach($r in @($State.Owned)){if(-not(Test-SETreeEqual (Get-SETreeState (Join-Path $Game $r.Relative)) $r.Before)){throw 'Restored SE tree differs.'}}
 foreach($r in @($State.Roots)){$actual=Get-SEFileHashOrAbsent (Join-Path $Game $r.Relative);if($actual -cne $r.Before -and -not(-not $actual -and -not $r.Before)){throw 'Restored root differs.'}}
 if((Get-SEProtectedState $Game) -cne $State.Protected){throw 'Unrelated plugins/config differ; foreign changes were not overwritten.'}
 Add-SERecoveryIntent $Backup 'old-cohort-restored'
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
  if($r.Before){New-Item -ItemType Directory -Force -Path (Split-Path $r.Target) | Out-Null;Copy-SEAtomicFile $r.Saved $r.Target $r.Before $null $Backup;if((SEHash $r.Target) -cne $r.Before){throw 'Dependent restoration differs.'}}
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
