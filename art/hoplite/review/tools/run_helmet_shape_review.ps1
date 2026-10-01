param(
    [string]$Out = 'art/hoplite/actions/_work/helmet_shape_review_r1',
    [string]$Base = 'art/hoplite/helmet_shape_candidate/hoplite_slender_conical_r1.blend',
    [string]$Baseline = 'art/hoplite/actions/_work/beard_review_r1',
    [string]$BlenderPath = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$outputRoot = [IO.Path]::GetFullPath((Join-Path $repo $Out))
New-Item -ItemType Directory -Force -Path $outputRoot | Out-Null
# Reuse the selected baseline's exact pose/config/cameras (approved look or previous round).
foreach ($kind in @('head','native')) {
    $baselineRoot = Join-Path $repo "$Baseline/$($kind)_after"
    if (-not (Test-Path -LiteralPath (Join-Path $baselineRoot 'clip.json'))) { throw 'Baseline raw review is missing' }
    $target = Join-Path $outputRoot "$($kind)_before"
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Get-ChildItem -LiteralPath $baselineRoot -File | Where-Object { $_.Extension -in @('.png','.json') } |
        Copy-Item -Destination $target
}
$env:HOPLITE_HELMET = 'metal'
$env:HOPLITE_BEARD = ''
$jobs = @(
    @{Name='head_after'; Head=$true; Facings=@(3,2,1)},
    @{Name='native_after'; Head=$false; Facings=@(0,1,2,3,4,5,6,7)}
)
foreach ($job in $jobs) {
    $target = Join-Path $outputRoot $job.Name
    $arguments = @('--background','-t','2','--factory-startup','--python-exit-code','1',
        '--python','art/hoplite/review/tools/atlas_clip.py','--','--out',"`"$target`"",
        '--base',$Base,
        '--source','run_candidate/round2/run.json','--action','Hoplite_Run_Phases',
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
