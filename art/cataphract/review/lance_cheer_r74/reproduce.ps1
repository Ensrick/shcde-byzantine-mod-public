$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
Push-Location $repo
try {
  foreach ($step in @('build','check','render')) {
    & art/varangian/gear/run_blender.ps1 -Script "art/cataphract/review/lance_cheer_r74/$step.py" -Tag "cataphract_lance_cheer_r74_$step" -TimeoutSec 1800
    if ($LASTEXITCODE -ne 0) { throw "Failed $step" }
  }
  py -3 art/cataphract/review/lance_cheer_r74/compose.py
  if ($LASTEXITCODE -ne 0) { throw 'Failed compose' }
  py -3 art/cataphract/review/lance_cheer_r74/audit_media.py
  if ($LASTEXITCODE -ne 0) { throw 'Failed media decode' }
} finally { Pop-Location }
