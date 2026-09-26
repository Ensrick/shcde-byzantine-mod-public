<#
.SYNOPSIS
  Hoplite sprite export: render (hidden Blender 4.4), finish, pack and review.

.DESCRIPTION
  Blender runs with --background, 2 threads, --factory-startup, at BelowNormal priority, and never opens
  its window. Every output goes under out\ (git-ignored) except review\ sheets and the JSON indexes.

.EXAMPLE
  pwsh -File art\hoplite\sprites\run_sprites.ps1 -LightingTest
  pwsh -File art\hoplite\sprites\run_sprites.ps1 -Blocks idle,walk,walk_x,melee_up,melee_level,melee_down
  pwsh -File art\hoplite\sprites\run_sprites.ps1 -SkipRender      # re-finish, re-pack, re-review
#>
param(
    [string[]]$Blocks = @(),
    [switch]$LightingTest,
    [switch]$ShaftTest,
    [switch]$SkipRender,
    [switch]$RenderOnly,
    [switch]$Resume,
    [string]$Preset = '',
    [int]$Samples = 0,
    [string[]]$Keys = @(),
    [string]$UserResources = ''
)
$ErrorActionPreference = 'Stop'
# pwsh -File passes "a,b" as one string; accept both forms
$Blocks = @($Blocks | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$Keys = @($Keys | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$Here = $PSScriptRoot
$Blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$Out = Join-Path $Here 'out'
$Logs = Join-Path $Out 'logs'
New-Item -ItemType Directory -Force $Logs | Out-Null
if ($UserResources) { $env:BLENDER_USER_RESOURCES = $UserResources }
elseif (-not $env:BLENDER_USER_RESOURCES) { $env:BLENDER_USER_RESOURCES = Join-Path $Out 'blender_user' }

function Invoke-Blender([string]$Script, [string[]]$ScriptArgs, [string]$Tag) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $log = Join-Path $Logs "$Tag-$stamp.log"
    $err = Join-Path $Logs "$Tag-$stamp.err"
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
                 '--python', "`"$Script`"", '--') + $ScriptArgs
    $p = Start-Process -FilePath $Blender -ArgumentList $argList -NoNewWindow -PassThru `
        -RedirectStandardOutput $log -RedirectStandardError $err
    $null = $p.Handle
    try { $p.PriorityClass = 'BelowNormal' } catch { Write-Warning "priority: $_" }
    $p.WaitForExit()
    Write-Host "blender $Tag exit $($p.ExitCode) log $log"
    if ($p.ExitCode -ne 0) {
        Get-Content $log -Tail 30
        Get-Content $err -Tail 30
        throw "Blender $Tag failed (exit $($p.ExitCode))"
    }
}

function Invoke-Py([string[]]$PyArgs) {
    & py -3 @PyArgs
    if ($LASTEXITCODE -ne 0) { throw "py -3 $($PyArgs -join ' ') failed ($LASTEXITCODE)" }
}

$render = Join-Path $Here 'render_sprites.py'
$extra = @()
if ($Preset) { $extra += @('--preset', $Preset) }
if ($Samples -gt 0) { $extra += @('--samples', "$Samples") }
if ($Resume) { $extra += '--resume' }
if ($Keys.Count) { $extra += @('--keys') + $Keys }

if ($LightingTest) {
    $cfg = Get-Content (Join-Path $Here 'sprite_config.json') -Raw | ConvertFrom-Json
    $testGroups = @($cfg.lighting_test.presets | ForEach-Object { "lighting/$_" })
    if (-not $SkipRender) { Invoke-Blender $render (@('--lighting-test') + $extra) 'lighting' }
    if (-not $RenderOnly) {
        Invoke-Py (@((Join-Path $Here 'finish_sprites.py'), '--groups') + $testGroups)
        Invoke-Py @((Join-Path $Here 'review_sprites.py'), 'lighting')
    }
}
if ($ShaftTest) {
    $cfg = Get-Content (Join-Path $Here 'sprite_config.json') -Raw | ConvertFrom-Json
    $shaftGroups = @($cfg.shaft_test.scales | ForEach-Object { 'shaft/x{0:F2}' -f [double]$_ })
    if (-not $SkipRender) { Invoke-Blender $render (@('--shaft-test') + $extra) 'shaft' }
    if (-not $RenderOnly) {
        Invoke-Py (@((Join-Path $Here 'finish_sprites.py'), '--groups') + $shaftGroups)
        Invoke-Py @((Join-Path $Here 'review_sprites.py'), 'shaft')
    }
}
if ($Blocks.Count) {
    if (-not $SkipRender) { Invoke-Blender $render (@('--blocks') + $Blocks + $extra) ('render-' + ($Blocks -join '-')) }
    if (-not $RenderOnly) {
        Invoke-Py (@((Join-Path $Here 'finish_sprites.py'), '--groups') + $Blocks)
    }
}
if (-not $LightingTest -and -not $ShaftTest -and -not $RenderOnly) {
    Invoke-Py @((Join-Path $Here 'pack_sprites.py'))
    Invoke-Py @((Join-Path $Here 'review_sprites.py'), 'blocks')
}
