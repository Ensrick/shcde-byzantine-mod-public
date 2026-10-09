$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
Push-Location $repo
try {
  foreach ($step in @('build','check','render')) {
    & art/varangian/gear/run_blender.ps1 -Script "art/cataphract/review/cheer_shields_r75/$step.py" -Tag "cataphract_cheer_shields_r75_$step" -TimeoutSec 2400
    if ($LASTEXITCODE -ne 0) { throw "Failed $step" }
  }
  py -3 art/cataphract/review/cheer_shields_r75/compose.py
  if ($LASTEXITCODE -ne 0) { throw 'Failed compose' }
  py -3 art/cataphract/review/cheer_shields_r75/audit_media.py
  if ($LASTEXITCODE -ne 0) { throw 'Failed media decode' }
} finally { Pop-Location }
