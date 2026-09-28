<#
.SYNOPSIS
    The banner's team-colour test (README.md, "The banner"): frames of every Icon Bearer state with the banner, a test
    atlas, TeamMaskChecks on it and the tint sheet review/ib_banner_team_colour.png.

.DESCRIPTION
    Everything but the sheet goes to art/icon_bearer/_work/banner_tc/ (git-ignored; an earlier run is set aside as
    .bak.v<n>, never runtime/preview/out/). Reads the data and ib_common as committed (UNIT_ICON_BEARER_REV, or HEAD),
    as the atlas does, so commit the states first. Headless Blender 4.4, one process, below-normal priority, with a
    timeout:
    1. The frames in KEYS, beauty and team mask (render_banner_frames.py, --unit icon_bearer_banner: carrier-measure's
       unit_icon_bearer.py with the banner posed per frame).
    2. finish_sprites.py, then build_preview_assets.py with --preserve-team-colour --team-mask-strength 0.76 into a
       test atlas.
    3. TeamMaskChecks (teammask/) on it, into _work/banner_tc/teammask.txt.
    4. The sheet (banner_tint_sheet.py): the frames in the game's palettes 1 and 2 by its shader equation, neutral and
       the mask.
#>
param([int]$TimeoutSec = 1800)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $here '..\..\..')).Path
$work = Join-Path $repo 'art\icon_bearer\_work\banner_tc'
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'

if (Test-Path -LiteralPath $work) {
    $n = 1
    while (Test-Path -LiteralPath "$work.bak.v$n") { $n++ }
    Rename-Item -LiteralPath $work -NewName ((Split-Path $work -Leaf) + ".bak.v$n")
}
$logs = Join-Path $work 'logs'
New-Item -ItemType Directory -Force $logs | Out-Null

$blocks = @('idle', 'walk', 'run', 'bless', 'death_arrow', 'death_struck', 'death_doubled')
$keys = @('idle_p01_f1', 'idle_p01_f3', 'idle_p01_f6', 'walk_p00_f3', 'walk_p04_f5', 'walk_p08x_f7', 'run_p00_f1',
    'run_p06_f3', 'bless_p16_f2', 'bless_p16_f6', 'death_arrow_p24_f1', 'death_struck_p12_f3', 'death_doubled_p24_f5')
$argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1', '--python',
    '"art/icon_bearer/banner/render_banner_frames.py"', '--', '--unit', 'icon_bearer_banner', '--out', "`"$work`"",
    '--blocks') + $blocks + @('--keys') + $keys
$p = Start-Process -FilePath $blender -ArgumentList $argList -WorkingDirectory $repo -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $logs 'render.log') -RedirectStandardError (Join-Path $logs 'render.err')
$null = $p.Handle
$p.PriorityClass = 'BelowNormal'
if (-not $p.WaitForExit($TimeoutSec * 1000)) { $p.Kill(); throw "render timed out after $TimeoutSec s" }
if ($p.ExitCode -ne 0) { throw "render failed ($($p.ExitCode)); see $logs\render.log" }
Write-Host 'render done'

& py -3.13 -B (Join-Path $repo 'art\hoplite\sprites\finish_sprites.py') --raw "$work\raw" --out "$work\frames" --groups $blocks
if ($LASTEXITCODE -ne 0) { throw 'finish_sprites.py failed' }
& py -3.13 -B (Join-Path $repo 'runtime\preview\tools\build_preview_assets.py') --unit IconBearer --replace "$work\frames" `
    --max-slot 1599 --preserve-team-colour --team-mask-strength 0.76 --out "$work\units"
if ($LASTEXITCODE -ne 0) { throw 'build_preview_assets.py failed' }
& dotnet run -c Release --project (Join-Path $here 'teammask') -- "$work\units\IconBearer\body_bedouin_healer" |
    Tee-Object -FilePath (Join-Path $work 'teammask.txt')
if ($LASTEXITCODE -ne 0) { throw 'TeamMaskChecks failed' }
& py -3 (Join-Path $here 'banner_tint_sheet.py')
if ($LASTEXITCODE -ne 0) { throw 'banner_tint_sheet.py failed' }
