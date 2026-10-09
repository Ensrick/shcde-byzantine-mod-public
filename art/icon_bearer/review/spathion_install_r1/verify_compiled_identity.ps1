param([Parameter(Mandatory)][string]$GamePath,[Parameter(Mandatory)][string]$Baseline,
      [Parameter(Mandatory)][string]$Candidate,[Parameter(Mandatory)][string]$OutputPath)
$ErrorActionPreference='Stop'
Add-Type -Path (Join-Path $GamePath 'BepInEx/core/Mono.Cecil.dll')
$old=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($Baseline)
$new=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($Candidate)
function Types($type){$type;foreach($nested in $type.NestedTypes){Types $nested}}
function MethodText($method){
 $text=$method.FullName+'|'+$method.Attributes
 if($method.HasBody){
  $text+='|locals='+(@($method.Body.Variables|ForEach-Object {$_.VariableType.FullName}) -join ',')
  foreach($i in $method.Body.Instructions){
   $operand=$i.Operand
   if($operand -is [Mono.Cecil.Cil.Instruction]){$operand=$method.Body.Instructions.IndexOf($operand)}
   elseif($operand -is [Mono.Cecil.Cil.Instruction[]]){$operand=@($operand|ForEach-Object {$method.Body.Instructions.IndexOf($_)}) -join ','}
   elseif($operand -is [Mono.Cecil.MemberReference]){$operand=$operand.FullName}
   elseif($operand -is [Mono.Cecil.ParameterDefinition]){$operand=$operand.Index}
   elseif($operand -is [Mono.Cecil.Cil.VariableDefinition]){$operand=$operand.Index}
   # Exactly the startup version label may advance. No other string is normalized.
   elseif($operand -ceq 'version=0.1.6 movementTracing='){$operand='version=0.1.7 movementTracing='}
   $text+='|'+$i.OpCode.Code+':'+$operand
  }
  foreach($h in $method.Body.ExceptionHandlers){$text+='|handler='+$h.HandlerType+':'+$h.TryStart.Offset+':'+$h.TryEnd.Offset+':'+$h.HandlerStart.Offset+':'+$h.HandlerEnd.Offset+':'+$h.CatchType}
 }
 $text
}
try{
 if($old.Name.Version -ne [version]'0.1.6.0' -or $new.Name.Version -ne [version]'0.1.7.0'){throw 'Unexpected controller versions.'}
 $a=@($old.MainModule.Types|ForEach-Object {Types $_});$b=@($new.MainModule.Types|ForEach-Object {Types $_})
 if($a.Count -ne $b.Count){throw 'Type set changed.'}
 $count=0
 foreach($type in $a){
  $other=@($b|Where-Object FullName -ceq $type.FullName)
  if($other.Count -ne 1 -or $type.Methods.Count -ne $other[0].Methods.Count -or $type.Fields.Count -ne $other[0].Fields.Count){throw "Type contract changed: $($type.FullName)"}
  foreach($field in $type.Fields){
   $candidateField=$other[0].Fields|Where-Object FullName -ceq $field.FullName
   if(-not $candidateField -or $candidateField.Attributes -ne $field.Attributes -or $candidateField.Constant -cne $field.Constant){throw "Field changed: $($field.FullName)"}
  }
  foreach($method in $type.Methods){
   $candidateMethod=$other[0].Methods|Where-Object FullName -ceq $method.FullName
   if(-not $candidateMethod -or (MethodText $method) -cne (MethodText $candidateMethod)){throw "Compiled behavior changed: $($method.FullName)"}
   $count++
  }
 }
 $refsOld=@($old.MainModule.AssemblyReferences|ForEach-Object FullName)
 $refsNew=@($new.MainModule.AssemblyReferences|ForEach-Object FullName)
 if(Compare-Object $refsOld $refsNew){throw 'Assembly dependencies changed.'}
 $record=@{passed=$true;methods=$count;types=$a.Count;baselineSha256=(Get-FileHash -LiteralPath $Baseline).Hash;
 candidateSha256=(Get-FileHash -LiteralPath $Candidate).Hash;baselineVersion='0.1.6';candidateVersion='0.1.7';
 allowed='Assembly/plugin version metadata and exact startup version label only';limits='Compiled equivalence, not live visual acceptance'}
 [IO.File]::WriteAllText([IO.Path]::GetFullPath($OutputPath),($record|ConvertTo-Json))
 Write-Output "COMPILED IDENTITY PASS: all $count methods and $($a.Count) types preserved; only version metadata/startup label advances."
}finally{$old.Dispose();$new.Dispose()}
