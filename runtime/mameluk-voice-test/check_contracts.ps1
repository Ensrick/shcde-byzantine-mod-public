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
    $structures=$se.MainModule.GetType('SHCDESE.Interop.eStructs')
    $tent=$structures.Fields | Where-Object Name -eq 'STRUCT_CAMPGROUND'
    Require ($structures.IsEnum -and $tent.Constant -eq 55) 'actual Arabian mercenary tent building enum=55'
    $game=Read-Assembly 'Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll'
    $engine=$game.MainModule.GetType('EngineInterface')
    $lock=$engine.Fields | Where-Object Name -eq 'threadLock'
    Require ($lock.IsStatic -and $lock.IsPrivate -and $lock.FieldType.FullName -eq 'System.Object') 'EngineInterface.threadLock named private static object'
    $vm=$game.MainModule.GetType('CrusaderDE.MainViewModel')
    $instance=$vm.Fields | Where-Object Name -eq 'instance'
    Require ($instance.IsStatic -and $instance.IsPrivate -and $instance.FieldType.FullName -eq $vm.FullName) 'MainViewModel.instance named private static self'
    $modes=$game.MainModule.GetType('Enums/InBuildingModes')
    $tentMode=$modes.Fields | Where-Object Name -eq 'INSIDE_MERCPOST'
    $setup=$vm.Methods | Where-Object Name -eq 'setUpInbuilding'
    $showTent=@($setup.Body.Instructions | Where-Object {
        $_.Operand -and $_.Operand.ToString().EndsWith('::RefMercPostPanel') -and $_.Next.OpCode.Name -eq 'ldc.i4.2'
    })
    Require ($modes.IsEnum -and $tentMode.Constant -eq 44 -and $showTent.Count -eq 1 -and
        $showTent[0].Previous.Previous.Previous.OpCode.Name -eq 'bne.un.s' -and
        [int]$showTent[0].Previous.Previous.Previous.Previous.Operand -eq $tentMode.Constant) 'the installed UI shows the Arabian tent in INSIDE_MERCPOST (44)'
    $preview=Read-Assembly 'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
    $bridge=$preview.MainModule.GetType('ByzantinePreview.ByzantineVoiceBridge')
    $resolve=$bridge.Methods | Where-Object Name -eq 'Resolve'
    $load=$bridge.Methods | Where-Object Name -eq 'LoadClip'
    Require ($resolve.Count -eq 1 -and -not $resolve.IsStatic -and $resolve.IsAssembly -and $resolve.ReturnType.FullName -eq 'System.String' -and (($resolve.Parameters | ForEach-Object {$_.ParameterType.FullName}) -join ',') -eq 'System.String,System.Int32,System.Int32') 'actual installed bridge Resolve(string,int,int):string'
    Require ($load.Count -eq 1 -and -not $load.IsStatic -and $load.IsAssembly -and $load.ReturnType.FullName -eq 'UnityEngine.AudioClip' -and (($load.Parameters | ForEach-Object {$_.ParameterType.FullName}) -join ',') -eq 'System.String') 'actual installed bridge LoadClip(string):AudioClip'
    $owner=$preview.MainModule.GetType('ByzantinePreview.HopliteAudioRuntime')
    $queue=$owner.Methods | Where-Object Name -eq 'QueueSpeech'
    Require (($queue.Body.Instructions | Where-Object {$_.Operand -and $_.Operand.ToString().Contains('ByzantineVoiceBridge::Resolve')}).Count -eq 1) 'actual native speech owner queues through same managed bridge'
    $sharedQueue=$owner.Methods | Where-Object Name -eq 'RouteApiShared'
    Require (($sharedQueue.Body.Instructions | Where-Object {$_.Operand -and $_.Operand.ToString().Contains('ByzantineVoiceBridge::Resolve')}).Count -eq 1) 'actual APIShared speech owner queues through same managed bridge'
    $loader=$owner.Methods | Where-Object Name -eq 'LoadClip'
    Require (($loader.Body.Instructions | Where-Object {$_.Operand -and $_.Operand.ToString().Contains('ByzantineVoiceBridge::LoadClip')}).Count -eq 1) 'actual asynchronous clip owner loads through same managed bridge'
    $sdk=Read-Assembly 'BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll'
    $recruit=$sdk.MainModule.GetType('ByzantineSdk.GameRecruitmentAPI')
    $create=$recruit.Methods | Where-Object Name -eq 'CreateSession'
    Require ($create.Count -eq 1 -and $create.IsPublic -and $create.Parameters.Count -eq 4 -and $create.ReturnType.Name -eq 'RecruitmentSession') 'actual SDK verified recruitment session factory'
    $reserve=$sdk.MainModule.GetType('ByzantineSdk.RecruitmentReservation')
    foreach($property in @('UnitId','UnitGlobalId','BuildingId','BuildingGlobalId','GoldPaid')) {
        Require (($reserve.Properties | Where-Object Name -eq $property).Count -eq 1) "actual SDK paid reservation identity includes $property"
    }
    $xamlPath=Join-Path $GamePath 'BepInEx/plugins/000shcdese/Override/Assets/GUI/XAMLResources/HUD_Buildings.xaml'
    if (Test-Path -LiteralPath $xamlPath) {
        [xml]$xaml=Get-Content -LiteralPath $xamlPath -Raw
        $arabian=$xaml.SelectNodes('//*[local-name()="Grid" and @Name="MercPostPanel"]/*[local-name()="Button" and starts-with(@CommandParameter,"CHIMP_TYPE_ARAB_")]')
        $bedouin=$xaml.SelectNodes('//*[local-name()="Grid" and @Name="BedouinStockadePanel"]/*[local-name()="Button" and starts-with(@CommandParameter,"CHIMP_TYPE_BEDOUIN_")]')
        $expected=@('CHIMP_TYPE_ARAB_BOW','CHIMP_TYPE_ARAB_SLAVE','CHIMP_TYPE_ARAB_SLINGER','CHIMP_TYPE_ARAB_ASSASIN','CHIMP_TYPE_ARAB_HORSEMAN','CHIMP_TYPE_ARAB_SWORDSMAN','CHIMP_TYPE_ARAB_GRENADIER')
        Require ($arabian.Count -eq 7 -and (($arabian.CommandParameter -join ',') -eq ($expected -join ','))) 'installed Arabian tent has seven original purchase controls in order'
        $starts=@($bedouin | ForEach-Object { [int](($_.Margin -split ',')[0]) } | Sort-Object)
        Require ($bedouin.Count -eq 8 -and ($starts -join ',') -eq '5,74,143,212,281,350,419,488') 'installed Bedouin template has eight 69-unit slots'
        foreach($name in 'MercPostPanel','BedouinStockadePanel') {
            $panel=$xaml.SelectSingleNode("//*[local-name()='Grid' and @Name='$name']")
            $backdrop=$panel.SelectNodes('./*[local-name()="Image" and @Width="800" and @Height="195"]')
            Require ($panel.Width -eq '800' -and $panel.Height -eq '195' -and $backdrop.Count -eq 1) "$name has a single native 800 by 195 backdrop"
        }
    } else { Write-Output 'UNOBSERVED installed XAML override absent; require gameplay tent layout readback' }
} finally {foreach($a in $assemblies){$a.Dispose()}}
