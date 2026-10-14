$ErrorActionPreference='Stop'
$progress=Join-Path $PSScriptRoot 'loops_gpu_progress.json'
$expected=@{scale_saber_relaxed=145;scale_saber_attentive=145;scale_saber_look=289;scale_lance_relaxed=145;scale_lance_attentive=145}
$deadline=(Get-Date).AddHours(1)
while ((Get-Date) -lt $deadline) {
    try { $rows=Get-Content -LiteralPath $progress -Raw | ConvertFrom-Json } catch { Start-Sleep -Seconds 1; continue }
    $complete=$true
    foreach ($key in $expected.Keys) {
        foreach ($view in @('game','quarter')) {
            $phases=@($rows | Where-Object { $_.preset -eq $key -and $_.view -eq $view } | Sort-Object frame | ForEach-Object { $_.frame })
            $want=@(1..($expected[$key]-1) | Where-Object { ($_-1)%4 -eq 0 })
            if (($phases -join ',') -ne ($want -join ',')) { $complete=$false }
        }
    }
    if ($complete) {
        $worker=Get-CimInstance Win32_Process -Filter 'ProcessId=51128'
        if ($worker -and ($worker.ParentProcessId -ne 49148 -or $worker.CommandLine -notlike '*design_r108*resume_loops.py*')) { throw 'Owned worker identity changed' }
        if ($worker) { Stop-Process -Id 51128 }
        'All432 scale images recorded; stopped only the exact owned worker. Independent lamellar worker supplies the other144.'
        exit 0
    }
    Start-Sleep -Seconds 1
}
throw 'Scale partition not complete within bounded monitor; no unrelated process was touched.'
