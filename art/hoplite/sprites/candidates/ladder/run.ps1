<#
Build only the private Hoplite ladder atlas. Headless Blender; no game launch or install.
The output stays below this candidate's ignored out/ directory.
#>
[CmdletBinding()]
param([string]$BlenderUser = "$env:TEMP\byz_hoplite_ladder_blender")
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $here '..\..\..\..\..')).Path
$out = Join-Path $here 'out'
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
if (-not (Test-Path -LiteralPath $blender)) { throw "Blender 4.4 not found: $blender" }
New-Item -ItemType Directory -Force -Path $out, $BlenderUser | Out-Null
& py -3.13 -B (Join-Path $here 'prepare.py')
if ($LASTEXITCODE -ne 0) { throw 'Could not derive the private ladder action' }
$env:BLENDER_USER_RESOURCES = $BlenderUser
$stdout = Join-Path $out 'render.log'
$stderr = Join-Path $out 'render.err'
$argv = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
          '--python', "`"$(Join-Path $here 'render_private.py')`"", '--', '--resume')
$process = Start-Process -FilePath $blender -ArgumentList $argv -WorkingDirectory $repo `
    -WindowStyle Hidden -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$null = $process.Handle
try { $process.PriorityClass = 'BelowNormal' } catch {}
$process.WaitForExit()
if ($process.ExitCode -ne 0) {
    Get-Content -LiteralPath $stdout -Tail 30
    Get-Content -LiteralPath $stderr -Tail 30
    throw "Headless ladder render failed: $($process.ExitCode)"
}
& py -3.13 -B (Join-Path $repo 'art\hoplite\sprites\finish_sprites.py') `
    --raw (Join-Path $out 'raw') --out (Join-Path $out 'frames') --groups ladder_private
if ($LASTEXITCODE -ne 0) { throw 'Could not finish the private ladder frames' }
& py -3.13 -B (Join-Path $repo 'runtime\preview\tools\build_preview_assets.py') `
    --unit Hoplite --replace (Join-Path $out 'frames') --max-slot 95 --out (Join-Path $out 'units') `
    --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9
if ($LASTEXITCODE -ne 0) { throw 'Could not pack the private ladder atlas' }
& py -3.13 -B (Join-Path $here 'check_private.py')
if ($LASTEXITCODE -ne 0) { throw 'Private ladder atlas did not pass validation' }
Write-Host "Candidate ready at $out\units\Hoplite\body_pikeman_ladder"
