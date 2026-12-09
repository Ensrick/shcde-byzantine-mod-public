param(
    [Parameter(Mandatory=$true)][string]$Python
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$work = Join-Path $repo '_work/hospitaller-thrust-cloth-r39'
$review = 'C:/CodexArtReviews/hospitaller-thrust-cloth-r39'
$render = Join-Path $review 'render'
$gif = Join-Path $review 'thrust_cloak_comparison.gif'
$receipt = Join-Path $work 'media.json'
$job = Get-Content -LiteralPath (Join-Path $work 'render_comparison_job/completed.json') -Raw | ConvertFrom-Json
if ($job.state -ne 'COMPLETE' -or -not $job.owned_job_closed) { throw 'Render did not complete' }
$arguments = @('--render', $render, '--out', $gif, '--receipt', $receipt,
    '--sheets', (Join-Path $review 'sheets'), '--palette',
    (Join-Path $repo 'art/sentinel/review/team_palette_r64/native_palette.json'))
& $Python (Join-Path $PSScriptRoot 'media.py') @arguments
if ($LASTEXITCODE) { throw 'Review composition failed' }
$media = Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $gif).Hash -ne $media.gif_sha256) { throw 'GIF readback mismatch' }
