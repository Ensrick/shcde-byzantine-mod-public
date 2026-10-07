# Inspect actual packaged assembly refs against the active game, never the SDK/GAC.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$GamePath,
      [Parameter(Mandatory=$true)][string]$AssemblyPath,
      [switch]$ExpectSerializationFailure)
$ErrorActionPreference='Stop'
Add-Type -Path (Join-Path $GamePath 'BepInEx\core\Mono.Cecil.dll')
$assembly=[Mono.Cecil.AssemblyDefinition]::ReadAssembly((Resolve-Path -LiteralPath $AssemblyPath).Path)
$directories=@((Split-Path $AssemblyPath -Parent),
 (Join-Path $GamePath 'Stronghold Crusader Definitive Edition_Data\Managed'),
 (Join-Path $GamePath 'BepInEx\core'), (Join-Path $GamePath 'BepInEx\plugins\000shcdese'))
$missing=New-Object System.Collections.Generic.List[string]
$count=0
try {
 foreach($reference in $assembly.MainModule.AssemblyReferences) {
  $count++;$found=$null
  foreach($directory in $directories) {
   $path=Join-Path $directory ($reference.Name+'.dll')
   if(Test-Path -LiteralPath $path) {$found=$path;break}
  }
  if(-not $found) {$missing.Add($reference.Name);continue}
  $available=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($found)
  try {
   if($available.Name.Name -cne $reference.Name -or $available.Name.Version -ne $reference.Version -or
      [BitConverter]::ToString($available.Name.PublicKeyToken) -cne [BitConverter]::ToString($reference.PublicKeyToken)) {
    throw "Installed dependency identity differs: $($reference.FullName) versus $($available.Name.FullName)."
   }
  } finally {$available.Dispose()}
 }
 if($ExpectSerializationFailure) {
  if($missing.Count -ne 1 -or $missing[0] -cne 'System.Runtime.Serialization') {
   throw "Unexpected baseline dependency failure: $($missing -join ', ')"
  }
  Write-Output 'RED: actual 0.1.1 assembly requires System.Runtime.Serialization, absent from active game runtime.'
 } else {
  if($assembly.MainModule.AssemblyReferences.Name -contains 'System.Runtime.Serialization') {
   throw 'Forbidden desktop-only serialization dependency remains in packaged controller.'
  }
  if($missing.Count) {throw "Missing active game dependencies: $($missing -join ', ')"}
  Write-Output "ALL GAME DEPENDENCY CHECKS PASSED: $count direct references resolved with matching assembly identity in active installed directories; no SDK/GAC fallback."
 }
} finally {$assembly.Dispose()}
