# Run the exact horse material-ID passes headlessly with one below-normal Blender
# thread. This never opens the game or saves an edited source .blend.
[CmdletBinding()]
param([ValidateSet('Border','Cat')][string]$Unit)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$logDir = Join-Path $PSScriptRoot '_work\coat_logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$env:BLENDER_USER_RESOURCES = (Join-Path $PSScriptRoot '_work\blender_user')
New-Item -ItemType Directory -Force -Path $env:BLENDER_USER_RESOURCES | Out-Null

function Invoke-CoatBlender([string]$name, [string]$blend, [string]$script, [string[]]$scriptArgs) {
    $stdout = Join-Path $logDir "$name.log"
    $stderr = Join-Path $logDir "$name.err"
    $args = @('--background','-t','1','--factory-startup','--python-exit-code','1',
        ('"' + (Join-Path $repo $blend) + '"'),'--python',('"' + (Join-Path $repo $script) + '"'),'--') + $scriptArgs
    $process = Start-Process -FilePath $blender -ArgumentList $args -WorkingDirectory $repo -WindowStyle Hidden `
        -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    $null = $process.Handle
    $process.PriorityClass = 'BelowNormal'
    $process.WaitForExit()
    if ($process.ExitCode -ne 0) { throw "$name failed; see $stdout and $stderr" }
    Write-Host "$name complete: $stdout"
}

if ($Unit -eq 'Border') {
    $blend = 'art\shared_humanoid\candidates\uniform_scale\Byzantine_Spearman_UniformScale_CANDIDATE.blend'
    $script = 'art\border_rider\render_private_frames.py'
    foreach ($mode in @('mounted','idle','death','death_arrow','actions')) {
        Invoke-CoatBlender "border_$mode" $blend $script @($mode,'coat-mask')
    }
} else {
    $blend = 'art\outfits\outfit_cataphract.blend'
    $script = 'art\horse\render_cataphract_coat_masks.py'
    Invoke-CoatBlender 'cat_movement' $blend $script @('--blocks','walk_A','walk_B','gallop_A','gallop_B',
        'idle_A','idle_B','celebrate_A','celebrate_B','melee_A','melee_B','--resume')
    Invoke-CoatBlender 'cat_deaths' $blend $script @('--blocks','deathA','deathB','--resume')
}
