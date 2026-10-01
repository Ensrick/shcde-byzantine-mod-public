param(
    [string]$Out = 'art/hoplite/actions/_work/beard_review_r1',
    [string]$BlenderPath = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$outputRoot = [IO.Path]::GetFullPath((Join-Path $repo $Out))
New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
$env:HOPLITE_HELMET = 'metal'
$env:HOPLITE_BEARD = ''
$jobs = @(
    @{Name='head_before'; Base='art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'; Head=$true; Facings=@(3,2,1)},
    @{Name='head_after'; Base='art/hoplite/beard_candidate/hoplite_black_beard_r1.blend'; Head=$true; Facings=@(3,2,1)},
    @{Name='native_before'; Base='art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'; Head=$false; Facings=@(0,1,2,3,4,5,6,7)},
    @{Name='native_after'; Base='art/hoplite/beard_candidate/hoplite_black_beard_r1.blend'; Head=$false; Facings=@(0,1,2,3,4,5,6,7)}
)
foreach ($job in $jobs) {
    $target = Join-Path $outputRoot $job.Name
    $arguments = @('--background','-t','2','--factory-startup','--python-exit-code','1',
        '--python','art/hoplite/review/tools/atlas_clip.py','--','--out',"`"$target`"",
        '--base',$job.Base,'--source','run_candidate/round2/run.json','--action','Hoplite_Run_Phases',
        '--phases','0','--samples','32','--facings') + $job.Facings
    if ($job.Head) { $arguments += @('--head-close','--hide-shield') }
    Write-Output "Starting $($job.Name)"
    $process = Start-Process -FilePath $BlenderPath -ArgumentList $arguments -WorkingDirectory $repo `
        -WindowStyle Hidden -PassThru -RedirectStandardOutput "$outputRoot/$($job.Name).log" `
        -RedirectStandardError "$outputRoot/$($job.Name).err"
    $null = $process.Handle
    $process.PriorityClass = 'BelowNormal'
    $process.WaitForExit()
    if ($process.ExitCode -ne 0) {
        Get-Content "$outputRoot/$($job.Name).err" -Tail 25
        throw "Render failed: $($job.Name)"
    }
    Get-Content "$outputRoot/$($job.Name).log" | Select-String '^## done'
}
