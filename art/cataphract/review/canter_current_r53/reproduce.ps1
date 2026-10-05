param(
 [string]$PythonPath = "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe",
 [string]$BlenderPath = 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$base='art/cataphract/review/canter_current_r53'
function Run-Blend([string]$script,[string]$tag,[string[]]$extra=@()) {
 & ./art/varangian/gear/run_blender.ps1 -Script "$base/$script" -Tag "r53_repro_$tag" -ScriptArgs $extra -BlenderPath $BlenderPath -TimeoutSec 1800
}
function Run-Python([string]$script) {
 & $PythonPath "$base/$script"
 if ($LASTEXITCODE -ne 0) { throw "Failed: $script" }
}
Push-Location $repo
try {
 Run-Blend 'capture.py' 'capture'
 Run-Blend 'native_physics.py' 'setup' @('--setup-only')
 Run-Blend 'inspect_targets.py' 'inputs'
 Run-Blend 'simulate_armor.py' 'armor'
 Run-Python 'close_armor.py'
 Run-Blend 'render.py' 'contacts' @('--verify-only')
 Run-Blend 'build_preview.py' 'assembly'
 Run-Blend 'appearance_check.py' 'appearance'
 # First pass preserves R52 cape physics. Its plume is a retained trial only.
 Run-Blend 'secondary/simulate.py' 'cape'
 # Only plume is rebaked for the faster gait; the first-pass cape is retained.
 Run-Blend 'secondary/simulate.py' 'plume' @('--plume-only')
 Run-Python 'secondary/select_plume.py'
 Run-Python 'secondary/prepare_cache.py'
 Run-Blend 'secondary/render.py' 'render'
 Run-Blend 'secondary/verify.py' 'reopen'
 Run-Blend 'secondary/close_plume.py' 'detail'
 Run-Python 'secondary/compose.py'
} finally { Pop-Location }
