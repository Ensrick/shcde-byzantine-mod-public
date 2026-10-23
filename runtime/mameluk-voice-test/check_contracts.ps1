param([Parameter(Mandatory=$true)][string]$GamePath)
$ErrorActionPreference='Stop'
Add-Type -Path (Join-Path $GamePath 'BepInEx/core/Mono.Cecil.dll')
$assemblies=[Collections.Generic.List[IDisposable]]::new()
function Read-Assembly([string]$relative) {
    $a=[Mono.Cecil.AssemblyDefinition]::ReadAssembly((Join-Path $GamePath $relative)); $assemblies.Add($a); return $a
}
function Require([bool]$ok,[string]$name) { if(-not $ok){throw "Contract differs: $name"}; Write-Output "PASS $name" }
try {
    $se=Read-Assembly 'BepInEx/plugins/000shcdese/SHCDESE.dll'
    $unit=$se.MainModule.GetType('SHCDESE.Interop.GameUnit')
    $field=$unit.Fields | Where-Object Name -eq 'r_UnitChimp'
    $enum=$se.MainModule.GetType($field.FieldType.FullName)
    $value=$enum.Fields | Where-Object Name -eq 'CHIMP_TYPE_ARAB_HORSEMAN'
    Require ($enum.IsEnum -and $value.Constant -eq 74) 'actual GameUnit carrier enum Horse Archer=74'
    $game=Read-Assembly 'Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll'
    $engine=$game.MainModule.GetType('EngineInterface')
    $lock=$engine.Fields | Where-Object Name -eq 'threadLock'
    Require ($lock.IsStatic -and $lock.IsPrivate -and $lock.FieldType.FullName -eq 'System.Object') 'EngineInterface.threadLock named private static object'
    $vm=$game.MainModule.GetType('CrusaderDE.MainViewModel')
    $instance=$vm.Fields | Where-Object Name -eq 'instance'
    Require ($instance.IsStatic -and $instance.IsPrivate -and $instance.FieldType.FullName -eq $vm.FullName) 'MainViewModel.instance named private static self'
    $preview=Read-Assembly 'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
    $bridge=$preview.MainModule.GetType('ByzantinePreview.ByzantineVoiceBridge')
    $resolve=$bridge.Methods | Where-Object Name -eq 'Resolve'
    $load=$bridge.Methods | Where-Object Name -eq 'LoadClip'
    Require ($resolve.Count -eq 1 -and -not $resolve.IsStatic -and $resolve.IsAssembly -and $resolve.ReturnType.FullName -eq 'System.String' -and (($resolve.Parameters | ForEach-Object {$_.ParameterType.FullName}) -join ',') -eq 'System.String,System.Int32,System.Int32') 'actual installed bridge Resolve(string,int,int):string'
    Require ($load.Count -eq 1 -and -not $load.IsStatic -and $load.IsAssembly -and $load.ReturnType.FullName -eq 'UnityEngine.AudioClip' -and (($load.Parameters | ForEach-Object {$_.ParameterType.FullName}) -join ',') -eq 'System.String') 'actual installed bridge LoadClip(string):AudioClip'
    $owner=$preview.MainModule.GetType('ByzantinePreview.HopliteAudioRuntime')
    $queue=$owner.Methods | Where-Object Name -eq 'QueueSpeech'
    Require (($queue.Body.Instructions | Where-Object {$_.Operand -and $_.Operand.ToString().Contains('ByzantineVoiceBridge::Resolve')}).Count -eq 1) 'actual native speech owner queues through same managed bridge'
    $loader=$owner.Methods | Where-Object Name -eq 'LoadClip'
    Require (($loader.Body.Instructions | Where-Object {$_.Operand -and $_.Operand.ToString().Contains('ByzantineVoiceBridge::LoadClip')}).Count -eq 1) 'actual asynchronous clip owner loads through same managed bridge'
} finally {foreach($a in $assemblies){$a.Dispose()}}
