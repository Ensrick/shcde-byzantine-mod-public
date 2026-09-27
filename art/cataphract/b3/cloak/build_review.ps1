<#
.SYNOPSIS
    Rebuild the review sheet of the cloak and the shield: review/cat_cloak_review.png and data/cloak.json (README.md).

.DESCRIPTION
    Every output goes to this folder's git-ignored _work/ (never runtime/preview/out/); earlier results there are set
    aside as .bak.v<n>. Headless Blender 4.4, one process at a time, below-normal priority, with a timeout:
    1. The review's frames "now" (runtime/preview/tools/render_identity_sprites.py, --unit cataphract) and with the
       cloak and the shield (render_cloak_frames.py, --unit cataphract_cloak, CLOAK_CHECKS=1 so both are checked as
       rendered); the deaths in their own processes.
    2. The checks over every group of both families (cloak_review.py states and deaths) into _work/checks_all/.
    3. finish_sprites.py, then build_preview_assets.py with --preserve-team-colour --team-mask-strength 0.76 into two
       test atlases; TeamMaskChecks (teammask/) on both.
    4. The close-ups (cloak_review.py closeups), then the sheet (cloak_sheet.py).
    The shield needs art/cataphract/b3/gear/_source/prepared/shield.blend (prepare_shield.py, README.md).
#>
param([int]$TimeoutSec = 3600)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $here '..\..\..\..')).Path
$work = Join-Path $here '_work'
$logs = Join-Path $work 'logs'
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
New-Item -ItemType Directory -Force $logs | Out-Null

function Set-Aside([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return }
    $n = 1
    while (Test-Path -LiteralPath "$path.bak.v$n") { $n++ }
    Rename-Item -LiteralPath $path -NewName ((Split-Path $path -Leaf) + ".bak.v$n")
}

function Invoke-Blender([string]$script, [string]$tag, [string[]]$scriptArgs) {
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1', '--python', "`"$script`"", '--')
    $argList += @($scriptArgs | ForEach-Object { "`"$_`"" })
    $p = Start-Process -FilePath $blender -ArgumentList $argList -WorkingDirectory $repo -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs "$tag.log") -RedirectStandardError (Join-Path $logs "$tag.err")
    $null = $p.Handle
    $p.PriorityClass = 'BelowNormal'
    if (-not $p.WaitForExit($TimeoutSec * 1000)) { $p.Kill(); throw "$tag timed out after $TimeoutSec s" }
    if ($p.ExitCode -ne 0) { throw "$tag failed ($($p.ExitCode)); see $logs\$tag.log" }
    Write-Host "$tag done"
}

$states = @('idle_A', 'walk_A', 'gallop_B', 'melee_A', 'melee_B')
$stateKeys = @('idle_A_p01_f1', 'idle_A_p01_f3', 'idle_A_p01_f6', 'idle_A_p01_f7', 'walk_A_p00_f1', 'walk_A_p00_f3',
    'walk_A_p00_f5', 'walk_A_p00_f6', 'walk_A_p00_f7', 'gallop_B_p04_f1', 'gallop_B_p04_f3', 'gallop_B_p04_f5',
    'gallop_B_p04_f6', 'gallop_B_p04_f7', 'melee_A_p04_f6', 'melee_A_p08_f1', 'melee_B_p08_f1', 'melee_B_p08_f6')
$deathKeys = @('deathA_p11_f5', 'deathA_p12_f1', 'deathA_p16_f1', 'deathA_p24_f1', 'deathA_p24_f7')
foreach ($d in 'now', 'cloak', 'checks', 'checks_all', 'closeups') { Set-Aside (Join-Path $work $d) }
$renderer = 'runtime/preview/tools/render_identity_sprites.py'
$wrapper = 'art/cataphract/b3/cloak/render_cloak_frames.py'
Invoke-Blender $renderer 'now_states' (@('--unit', 'cataphract', '--out', "$work\now", '--blocks') + $states + @('--keys') + $stateKeys)
Invoke-Blender $renderer 'now_deaths' (@('--unit', 'cataphract', '--out', "$work\now", '--blocks', 'deathA', '--keys') + $deathKeys)
$env:CLOAK_CHECKS = '1'
try {
    Invoke-Blender $wrapper 'cloak_states' (@('--unit', 'cataphract_cloak', '--out', "$work\cloak", '--blocks') + $states + @('--keys') + $stateKeys)
    Invoke-Blender $wrapper 'cloak_deaths' (@('--unit', 'cataphract_cloak', '--out', "$work\cloak", '--blocks', 'deathA', '--keys') + $deathKeys)
} finally { $env:CLOAK_CHECKS = $null }
Invoke-Blender 'art/cataphract/b3/cloak/cloak_review.py' 'checks_states' @('states')
Invoke-Blender 'art/cataphract/b3/cloak/cloak_review.py' 'checks_deaths' @('deaths')
foreach ($v in 'now', 'cloak') {
    & py -3.13 -B (Join-Path $repo 'art\hoplite\sprites\finish_sprites.py') --raw "$work\$v\raw" --out "$work\$v\frames" `
        --groups @($states + 'deathA')
    if ($LASTEXITCODE -ne 0) { throw "finish_sprites.py failed for $v" }
    & py -3.13 -B (Join-Path $repo 'runtime\preview\tools\build_preview_assets.py') --unit Cataphract --replace "$work\$v\frames" `
        --max-slot 1823 --preserve-team-colour --team-mask-strength 0.76 --out "$work\$v\units"
    if ($LASTEXITCODE -ne 0) { throw "build_preview_assets.py failed for $v" }
}
& dotnet run -c Release --project (Join-Path $here 'teammask') -- "$work\now\units\Cataphract\body_knight" `
    "$work\cloak\units\Cataphract\body_knight" | Tee-Object -FilePath (Join-Path $work 'teammask.txt')
if ($LASTEXITCODE -ne 0) { throw 'TeamMaskChecks failed' }
Invoke-Blender 'art/cataphract/b3/cloak/cloak_review.py' 'closeups' @('closeups')
& py -3 (Join-Path $here 'cloak_sheet.py')
if ($LASTEXITCODE -ne 0) { throw 'cloak_sheet.py failed' }
