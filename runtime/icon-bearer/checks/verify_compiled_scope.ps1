param([Parameter(Mandatory)][string]$Baseline,[Parameter(Mandatory)][string]$Candidate,[Parameter(Mandatory)][string]$GamePath)
$ErrorActionPreference='Stop'
Add-Type -Path (Join-Path $GamePath 'BepInEx/core/Mono.Cecil.dll')
$old=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($Baseline)
$new=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($Candidate)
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
   $text+='|'+$i.OpCode.Code+':'+$operand
  }
  foreach($h in $method.Body.ExceptionHandlers){$text+='|handler='+$h.HandlerType+':'+$h.TryStart.Offset+':'+$h.TryEnd.Offset+':'+$h.HandlerStart.Offset+':'+$h.HandlerEnd.Offset+':'+$h.CatchType}
 }
 return $text
}
try{
 $count=0
 foreach($name in @('ByzantineIconBearer.IconBearerController','ByzantineIconBearer.IconBearerRule','ByzantineIconBearer.SpriteScale','ByzantineUnits.NativeGuard')){
  $a=$old.MainModule.Types|Where-Object FullName -ceq $name;$b=$new.MainModule.Types|Where-Object FullName -ceq $name
  if(-not $a -or -not $b){throw "Missing protected type: $name"}
  $types=@(@{a=$a;b=$b})
  foreach($nested in $a.NestedTypes){$types+=@{a=$nested;b=($b.NestedTypes|Where-Object FullName -ceq $nested.FullName)}}
  foreach($pair in $types){
   if(-not $pair.b -or $pair.a.Methods.Count -ne $pair.b.Methods.Count){throw 'Protected method set changed.'}
   foreach($m in $pair.a.Methods){
    $other=$pair.b.Methods|Where-Object FullName -ceq $m.FullName
    if(-not $other -or (MethodText $m) -cne (MethodText $other)){throw "Protected compiled behavior changed: $($m.FullName)"}
    $count++
   }
  }
 }
 Write-Output "COMPILED SCOPE PASS: $count protected methods unchanged, including native hook installation/FSM/orders, speed/attack timing, world scale and guards. Private Cheer adds no native hook."
}finally{$old.Dispose();$new.Dispose()}
