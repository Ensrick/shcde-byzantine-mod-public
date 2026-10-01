param(
    [string]$Out = 'art/hoplite/actions/_work/run_review_r1',
    [string]$Source = 'run_candidate/run.json',
    [string]$BlenderPath = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$outputRoot = [IO.Path]::GetFullPath((Join-Path $repo $Out))
New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
$env:HOPLITE_HELMET = 'metal'
$jobs = @(
    @{ Name='native'; Action='Hoplite_Run_Phases'; Zoom=1; Suffix=''; Facings=@(2,5); Phases=@() },
    @{ Name='native_x'; Action='Hoplite_Run_X'; Zoom=1; Suffix='x'; Facings=@(2,5); Phases=@() },
    @{ Name='close'; Action='Hoplite_Run_Phases'; Zoom=2; Suffix=''; Facings=@(2,5); Phases=@() },
    @{ Name='close_x'; Action='Hoplite_Run_X'; Zoom=2; Suffix='x'; Facings=@(2,5); Phases=@() },
    @{ Name='proof'; Action='Hoplite_Run_Phases'; Zoom=1; Suffix=''; Facings=@(0,1,2,3,4,5,6,7); Phases=@(4,12) }
)
foreach ($job in $jobs) {
    $target = Join-Path $outputRoot $job.Name
    $arguments = @('--background','-t','2','--factory-startup','--python-exit-code','1',
        '--python','art/hoplite/review/tools/atlas_clip.py','--','--out',"`"$target`"",
        '--source',$Source,'--action',$job.Action,'--samples','32','--zoom',$job.Zoom,
        '--facings') + $job.Facings
    if ($job.Suffix) { $arguments += @('--key-suffix',$job.Suffix) }
    if ($job.Phases.Count) { $arguments += '--phases'; $arguments += $job.Phases }
    Write-Output "Starting $($job.Name)"
    $jobLog = Join-Path $outputRoot "$($job.Name).log"
    $jobError = Join-Path $outputRoot "$($job.Name).err"
    $process = Start-Process -FilePath $BlenderPath -ArgumentList $arguments -WorkingDirectory $repo `
        -WindowStyle Hidden -PassThru -RedirectStandardOutput $jobLog -RedirectStandardError $jobError
    $null = $process.Handle
    $process.PriorityClass = 'BelowNormal'
    if (-not $process.WaitForExit(1800000)) {
        $process.Kill()
        throw "Timed out: $($job.Name)"
    }
    if ($process.ExitCode -ne 0) {
        Get-Content -LiteralPath $jobError -Tail 25
        throw "Render failed: $($job.Name)"
    }
    Get-Content -LiteralPath $jobLog | Select-String '^## done'
}
