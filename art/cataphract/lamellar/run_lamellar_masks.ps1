# Exact gold-lamellar ID pass for all 2,080 Cataphract frames. Headless Blender;
# reads the existing outfit and raw frame records, and never saves a .blend.
[CmdletBinding()]
param([ValidateSet('unit_cataphract','unit_cataphract_kenchoo')][string]$UnitModule = 'unit_cataphract',
      [string]$RawRoot, [string]$OutRoot, [string[]]$Blocks = @('walk_A','walk_B','gallop_A','gallop_B',
          'idle_A','idle_B','celebrate_A','celebrate_B','melee_A','melee_B','deathA','deathB'))
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$stem = if ($UnitModule -eq 'unit_cataphract_kenchoo') { 'cataphract_kenchoo' } else { 'cataphract' }
if (-not $RawRoot) { $RawRoot = Join-Path $repo "runtime\preview\out\$stem\raw" }
if (-not $OutRoot) { $OutRoot = Join-Path $repo "runtime\preview\out\$stem\lamellar_masks" }
$RawRoot = (Resolve-Path -LiteralPath $RawRoot).Path
$OutRoot = [System.IO.Path]::GetFullPath($OutRoot)
$logs = Join-Path $repo 'art\cataphract\lamellar\_work\logs'
$user = Join-Path $repo 'art\horse\_work\blender_user'
New-Item -ItemType Directory -Force -Path $logs,$user,$OutRoot | Out-Null
$env:BLENDER_USER_RESOURCES = $user
$Blocks = @($Blocks | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$valid = @('walk_A','walk_B','gallop_A','gallop_B','idle_A','idle_B','celebrate_A','celebrate_B',
    'melee_A','melee_B','deathA','deathB')
foreach ($block in $Blocks) { if ($block -cnotin $valid) { throw "unknown Cataphract block: $block" } }

function Invoke-Masks([string]$name, [string[]]$blocks) {
    $stdout = Join-Path $logs "$stem`_$name.log"
    $stderr = Join-Path $logs "$stem`_$name.err"
    $args = @('--background','-t','1','--factory-startup','--python-exit-code','1',
        ('"' + (Join-Path $repo 'art\outfits\outfit_cataphract.blend') + '"'),
        '--python',('"' + (Join-Path $repo 'art\cataphract\lamellar\render_lamellar_masks.py') + '"'),
        '--','--unit-module',$UnitModule,'--blocks') + $blocks + @('--out',('"' + $OutRoot + '"'),
        '--raw',('"' + $RawRoot + '"'))
    $process = Start-Process -FilePath $blender -ArgumentList $args -WorkingDirectory $repo -WindowStyle Hidden `
        -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    $null = $process.Handle
    $process.PriorityClass = 'BelowNormal'
    $process.WaitForExit()
    if ($process.ExitCode -ne 0) { throw "$name failed; see $stdout and $stderr" }
    Write-Host "$name complete: $stdout"
}

$movement = @($Blocks | Where-Object { $_ -cnotin @('deathA','deathB') })
$deaths = @($Blocks | Where-Object { $_ -cin @('deathA','deathB') })
if ($movement.Count) { Invoke-Masks 'movement' $movement }
if ($deaths.Count) { Invoke-Masks 'deaths' $deaths }
