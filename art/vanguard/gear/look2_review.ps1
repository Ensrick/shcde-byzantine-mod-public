<#
.SYNOPSIS
    Rebuild look 2's review sheet (NOTES.md, "Look 2"): review/look2_sheet.png.

.DESCRIPTION
    Everything goes to art/vanguard/_work/look2/ (git-ignored); earlier results there are set aside as .bak.v<n>.
    Headless Blender 4.4, one process at a time, below-normal priority, with a timeout:
    1. look2_review.py in look 1 ("now") and look 2 ("new"): Cycles on the sprite rig, game scale and close-ups;
       shafts_review.py in both: the 3-javelin guard from his right, the front and his left, with ID frames.
    2. The team-colour test: runtime/preview/tools/render_identity_sprites.py (--unit vanguard) on a few frames in
       each look, finish_sprites.py, build_preview_assets.py with --preserve-team-colour --team-mask-strength 0.76
       into two test atlases, and TeamMaskChecks (teammask/) on both.
    3. compose_look2.py.
#>
param([int]$TimeoutSec = 3600)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $here '..\..\..')).Path
$work = Join-Path $repo 'art\vanguard\_work\look2'
$logs = Join-Path $work 'logs'
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
New-Item -ItemType Directory -Force $logs | Out-Null

function Set-Aside([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return }
    $n = 1
    while (Test-Path -LiteralPath "$path.bak.v$n") { $n++ }
    Rename-Item -LiteralPath $path -NewName ((Split-Path $path -Leaf) + ".bak.v$n")
}

function Invoke-Blender([string]$script, [string]$tag, [string]$look, [string[]]$scriptArgs, [string]$blend = '') {
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1')
    if ($blend) { $argList += "`"$blend`"" }
    $argList += @('--python', "`"$script`"", '--')
    $argList += @($scriptArgs | ForEach-Object { "`"$_`"" })
    $env:VANGUARD_LOOK = $look
    try {
        $p = Start-Process -FilePath $blender -ArgumentList $argList -WorkingDirectory $repo -PassThru -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $logs "$tag.log") -RedirectStandardError (Join-Path $logs "$tag.err")
        $null = $p.Handle
        $p.PriorityClass = 'BelowNormal'
        if (-not $p.WaitForExit($TimeoutSec * 1000)) { $p.Kill(); throw "$tag timed out after $TimeoutSec s" }
        if ($p.ExitCode -ne 0) { throw "$tag failed ($($p.ExitCode)); see $logs\$tag.log" }
    } finally { $env:VANGUARD_LOOK = $null }
    Write-Host "$tag done"
}

$looks = @{ 'now' = '1'; 'new' = '2' }
$blocks = @('idle_javelin', 'walk_javelin', 'throw', 'melee', 'death_back')
$keys = @('idle_javelin_p01_f1', 'idle_javelin_p01_f3', 'idle_javelin_p01_f7', 'walk_javelin_p04_f3', 'throw_p12_f3',
    'throw_p20_f3', 'melee_p12_f3', 'death_back_p14_f3')
foreach ($name in 'now', 'new') {
    Set-Aside (Join-Path $work $name)
    Set-Aside (Join-Path $work "$name.json")
    Set-Aside (Join-Path $work "identity_$name")
    Set-Aside (Join-Path $work "shafts_$name")
    Set-Aside (Join-Path $work "shafts_$name.json")
}
$actions = Join-Path $repo 'art\vanguard\Vanguard_Actions.blend'
foreach ($name in 'new', 'now') {
    Invoke-Blender (Join-Path $here 'look2_review.py') "review_$name" $looks[$name] @() $actions
    Invoke-Blender (Join-Path $here 'shafts_review.py') "shafts_$name" $looks[$name] @() $actions
}
$renderer = Join-Path $repo 'runtime\preview\tools\render_identity_sprites.py'
foreach ($name in 'new', 'now') {
    $out = Join-Path $work "identity_$name"
    Invoke-Blender $renderer "identity_$name" $looks[$name] (@('--unit', 'vanguard', '--out', $out, '--blocks') + $blocks + @('--keys') + $keys)
    & py -3.13 -B (Join-Path $repo 'art\hoplite\sprites\finish_sprites.py') --raw "$out\raw" --out "$out\frames" --groups @blocks
    if ($LASTEXITCODE -ne 0) { throw "finish_sprites.py failed for $name" }
    & py -3.13 -B (Join-Path $repo 'runtime\preview\tools\build_preview_assets.py') --unit Vanguard --replace "$out\frames" `
        --max-slot 2427 --preserve-team-colour --team-mask-strength 0.76 --out "$out\units"
    if ($LASTEXITCODE -ne 0) { throw "build_preview_assets.py failed for $name" }
}
& dotnet run -c Release --project (Join-Path $here 'teammask') -- "$work\identity_now\units\Vanguard\body_skirmisher" `
    "$work\identity_new\units\Vanguard\body_skirmisher" | Tee-Object -FilePath (Join-Path $work 'teammask.txt')
if ($LASTEXITCODE -ne 0) { throw 'TeamMaskChecks failed' }
& py -3.13 -B (Join-Path $here 'compose_look2.py')
if ($LASTEXITCODE -ne 0) { throw 'compose_look2.py failed' }
