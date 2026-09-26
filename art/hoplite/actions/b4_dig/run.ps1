# Rebuild only the offline Hoplite B4 digging review candidate.
# Headless Blender, below-normal priority. No game launch or installation.
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$logDir = Join-Path $repoRoot 'art/hoplite/actions/_work/b4_dig_logs'
New-Item -ItemType Directory -Path $logDir -Force | Out-Null

Push-Location $repoRoot
try {
    $arguments = @(
        '--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
        '"art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"',
        '--python', '"art/hoplite/actions/b4_dig.py"'
    )
    $process = Start-Process -FilePath $blenderExe -ArgumentList $arguments -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logDir 'build.log') `
        -RedirectStandardError (Join-Path $logDir 'build.err')
    $null = $process.Handle
    $process.PriorityClass = 'BelowNormal'
    $process.WaitForExit()
    if ($process.ExitCode -ne 0) {
        throw "Headless B4 dig build failed (exit $($process.ExitCode)); see $logDir/build.err"
    }
    py -3 art/hoplite/actions/b4_dig/compose_facing_sheet.py
    if ($LASTEXITCODE -ne 0) { throw 'Eight-facing contact sheet failed' }
    py -3 art/hoplite/actions/b4_dig/compose_soil_comparison.py
    if ($LASTEXITCODE -ne 0) { throw 'Soil comparison failed' }
    py -3 art/hoplite/actions/b4_dig/verify_candidate.py
    if ($LASTEXITCODE -ne 0) { throw 'B4 dig verification failed' }
}
finally {
    Pop-Location
}
