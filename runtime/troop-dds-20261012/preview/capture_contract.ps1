param(
    [Parameter(Mandatory=$true)][string]$Baseline,
    [Parameter(Mandatory=$true)][string]$Cecil,
    [Parameter(Mandatory=$true)][string]$Out
)
$ErrorActionPreference = 'Stop'
$taskIndexPath = Join-Path $Baseline 'index.json'
if ((Get-FileHash -LiteralPath $taskIndexPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064') { throw 'Baseline index differs' }
if (Test-Path -LiteralPath $Out) { throw 'Refusing to overwrite prior capture receipt' }
$taskIndex = Get-Content -LiteralPath $taskIndexPath -Raw | ConvertFrom-Json
if (-not $taskIndex.complete) { throw 'Incomplete baseline' }
[void][Reflection.Assembly]::LoadFrom((Resolve-Path -LiteralPath $Cecil).Path)
$taskBindings = @()
foreach ($taskProvider in @('ByzantineUnits','ByzantinePreview','ByzantineIconBearerController','ByzantineBorderRiderActions')) {
    $taskRelative = "BepInEx/plugins/$taskProvider/$taskProvider.dll"
    $taskDll = Join-Path $Baseline "stack/$taskRelative"
    $taskSHA = (Get-FileHash -LiteralPath $taskDll -Algorithm SHA256).Hash.ToLowerInvariant()
    $taskPin = @($taskIndex.records | Where-Object { $_.source -eq $taskRelative -and $_.copy -eq "stack/$taskRelative" })
    if ($taskPin.Count -ne 1 -or $taskPin[0].sha256 -ne $taskSHA) { throw 'Captured DLL differs from exact index' }
    $taskModule = [Mono.Cecil.ModuleDefinition]::ReadModule($taskDll)
    try {
        foreach ($taskType in @($taskModule.Types | Where-Object { $_.Name -match '^(UnitCatalog|SentinelSlots|SentinelMeleeAnimation|SentinelRangedAnimation|FireSiphonerAnimation|HopliteAlertSequence|HopliteRunSequence|HopliteAttackSequence|HopliteLadderSequence|IconBearerRule|AttackArt|ActionRouter)$' })) {
            $taskMethods = @()
            foreach ($taskMethod in @($taskType.Methods | Where-Object { $_.HasBody -and
                (($_.DeclaringType.Name -eq 'UnitCatalog' -and $_.Name -eq '.cctor') -or
                 ($_.DeclaringType.Name -eq 'AttackArt' -and $_.Name -eq 'Frame') -or
                 ($_.DeclaringType.Name -eq 'SentinelRangedAnimation' -and $_.Name -eq 'ArtSlot')) })) {
                $taskInstructions = @()
                foreach ($taskInstruction in $taskMethod.Body.Instructions) {
                    $taskInstructions += [PSCustomObject]@{
                        Offset=$taskInstruction.Offset; OpCode=$taskInstruction.OpCode.Name
                        Operand=if($null -eq $taskInstruction.Operand){$null}else{$taskInstruction.Operand.ToString()}
                        TargetOffset=if($taskInstruction.Operand -is [Mono.Cecil.Cil.Instruction]){$taskInstruction.Operand.Offset}else{$null}
                    }
                }
                $taskMethods += [PSCustomObject]@{Name=$taskMethod.FullName;Token=$taskMethod.MetadataToken.ToInt32();Instructions=$taskInstructions}
            }
            $taskBindings += [PSCustomObject]@{
                Provider=$taskProvider;DLLSHA256=$taskSHA;Type=$taskType.FullName
                Constants=@($taskType.Fields | Where-Object HasConstant | ForEach-Object { [PSCustomObject]@{Field=$_.Name;Value=$_.Constant} })
                Methods=$taskMethods
            }
        }
    } finally { $taskModule.Dispose() }
}
$taskBindings | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $Out -Encoding utf8
Write-Output "Captured $($taskBindings.Count) action metadata types without loading game/plugin assemblies."
