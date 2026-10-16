param([ValidateSet('Retention','Check')][string]$Mode='Check',[double]$RequiredGiB=0.20)
$ErrorActionPreference='Stop'
$review='C:/CodexArtReviews/shcde-mameluke-r116'
& powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File 'C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1' -Mode $Mode -ProtectPath $review -RequiredGiB $RequiredGiB
if($LASTEXITCODE -ne 0){throw 'Required review storage/retention gate failed; no media generation allowed'}
