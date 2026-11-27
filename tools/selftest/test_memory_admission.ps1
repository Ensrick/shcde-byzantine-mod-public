<# Offline production-policy regression. Optional baseline paths permit the same checks against the failed policy.
   No game, Windows memory mutation, SDK build, or process launch. #>
param(
    [string]$RunnerLibPath = (Join-Path $PSScriptRoot 'RunnerLib.ps1'),
    [string]$RunnerPath = (Join-Path $PSScriptRoot 'run_headless.ps1')
)
$ErrorActionPreference = 'Stop'
. $RunnerLibPath
$pass = 0; $fail = 0
function T([string]$Name, [bool]$Ok) {
    if ($Ok) { $script:pass++ } else { $script:fail++ }
    Write-Output ("{0} {1}" -f $(if ($Ok) { 'PASS' } else { 'FAIL' }), $Name)
}
function Rejects([scriptblock]$Action) { try { & $Action | Out-Null; return $false } catch { return $true } }
$g0 = Get-ScenarioMemoryNeed 'S0' 0 0 $true
$s0 = Get-ScenarioMemoryNeed 'S0'
$s1 = Get-ScenarioMemoryNeed 'S1'
$s2 = Get-ScenarioMemoryNeed 'S2'
$s3 = Get-ScenarioMemoryNeed 'S3'
$s4 = Get-ScenarioMemoryNeed 'S4'
$s5 = Get-ScenarioMemoryNeed 'S5'
T 'G0 resident allowance exceeds measured 3.907 GiB and totals 8.5 with reserve' ($g0.WorkingSetGB -eq 4.5 -and $g0.ReserveGB -eq 4 -and $g0.JobGB -eq 12)
T 'S1 resident allowance exceeds measured 4.555 GiB and totals 9.5 with reserve' ($s1.WorkingSetGB -eq 5.5 -and $s1.ReserveGB -eq 4 -and $s1.JobGB -eq 12)
T 'S2 resident allowance exceeds measured 4.562 GiB and totals 9.5 with reserve' ($s2.WorkingSetGB -eq 5.5 -and $s2.ReserveGB -eq 4 -and $s2.JobGB -eq 16)
T 'unmeasured S0 preserves prior 11 GiB admission' ($s0.WorkingSetGB -eq 4 -and $s0.ReserveGB -eq 7 -and $s0.JobGB -eq 12)
T 'unmeasured S3 preserves prior 13 GiB admission' ($s3.WorkingSetGB -eq 6 -and $s3.ReserveGB -eq 7 -and $s3.JobGB -eq 16)
T 'S4 resident allowance exceeds its measured 4.63 GiB peak (2026-10-21) and totals 9.5 with reserve' ($s4.WorkingSetGB -eq 5.5 -and $s4.ReserveGB -eq 4 -and $s4.JobGB -eq 12 -and $s4.Basis -like '*4.63 GiB*')
T 'S4 budget keeps at least 15 percent over the measured S4 peak and the current-cohort S1 peak' ($s4.WorkingSetGB -ge 1.15 * 4.63 -and $s4.WorkingSetGB -ge 1.15 * 4.75)
T 'S4 commitment budget covers its measured 9.63 GiB job peak' ($s4.JobGB -ge 9.63)
$s4now = Get-PhysicalMemoryAdmission ([UInt64](8.9 * 1GB)) $s4 0 4
T 'S4 at the refused 2026-11-27 reading (8.9 GiB available) is still refused: 9.5 required' (-not $s4now.Ok -and $s4now.RequiredGB -eq 9.5)
T 'S4 admitted at 9.5 GiB available, kill floor unchanged' ((Get-PhysicalMemoryAdmission ([UInt64](9.5 * 1GB)) $s4 0 4).Ok -and (Get-PhysicalMemoryAdmission ([UInt64](9.5 * 1GB)) $s4 0 4).ReserveGB -eq 4)
T 'S4 explicit reserve below the kill floor is refused' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s4 3 })
T 'S5 entry uses the measured G0 profile plus margin: 9.5 GiB available, 12 GiB commitment' ($s5.WorkingSetGB -eq 5.5 -and $s5.ReserveGB -eq 4 -and $s5.JobGB -eq 12)
T 'explicit budgets cannot lower the S5 entry profile' ((Get-ScenarioMemoryNeed 'S5' 1 1).WorkingSetGB -eq 5.5 -and (Get-ScenarioMemoryNeed 'S5' 1 1).JobGB -eq 12)
$override = Get-ScenarioMemoryNeed 'S2' 20 8
T 'explicit positive scenario budgets remain supported' ($override.WorkingSetGB -eq 8 -and $override.JobGB -eq 20)
$lower = Get-ScenarioMemoryNeed 'S3' 1 1
T 'explicit budgets cannot lower unmeasured S3 safety' ($lower.WorkingSetGB -eq 6 -and $lower.JobGB -eq 16)
T 'negative resident budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' 0 -1 })
T 'negative commitment budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' -1 0 })
T 'NaN resident budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' 0 ([double]::NaN) })
T 'infinite commitment budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' ([double]::PositiveInfinity) 0 })
T 'unknown scenario refuses' (Rejects { Get-ScenarioMemoryNeed 'unknown' })
T 'graphics flag with non-S0 scenario refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' 0 0 $true })
$helper = Get-Command Get-PhysicalMemoryAdmission -ErrorAction SilentlyContinue
T 'production physical admission helper exists' ($null -ne $helper)
if ($helper) {
    foreach ($case in @(@('G0', $g0, 8.5), @('S1', $s1, 9.5), @('S2', $s2, 9.5), @('S3', $s3, 13), @('S5', $s5, 9.5))) {
        $bytes = [UInt64]($case[2] * 1GB)
        $at = Get-PhysicalMemoryAdmission $bytes $case[1]
        $below = Get-PhysicalMemoryAdmission ($bytes - 1) $case[1]
        T "$($case[0]) accepts exact physical boundary" ($at.Ok -and $at.RequiredGB -eq $case[2] -and $at.ShortfallGB -eq 0)
        T "$($case[0]) refuses one byte below boundary" (-not $below.Ok -and $below.ShortfallGB -gt 0)
    }
    $ample = Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s2
    T 'ample physical memory does not imply or alter commitment cap' ($ample.Ok -and $s2.JobGB -eq 16)
    $extra = Get-PhysicalMemoryAdmission ([UInt64](12GB)) $s2 7
    T 'explicit larger author reserve is additive and can refuse' (-not $extra.Ok -and $extra.RequiredGB -eq 12.5 -and $extra.ReserveGB -eq 7)
    $kill = Get-PhysicalMemoryAdmission ([UInt64](11GB)) $s2 0 6
    T 'raised runtime kill floor raises automatic reserve' (-not $kill.Ok -and $kill.RequiredGB -eq 11.5 -and $kill.ReserveGB -eq 6)
    T 'explicit reserve below runtime kill floor refuses' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s2 5 6 })
    T 'explicit reserve cannot lower unmeasured S3 reserve' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s3 4 })
    T 'explicit reserve cannot go below the S5 reserve and kill floor (4 GiB)' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s5 3 })
    T 'negative reserve refuses' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s2 -1 })
    T 'NaN reserve refuses' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s2 ([double]::NaN) })
    T 'infinite reserve refuses' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s2 ([double]::PositiveInfinity) })
}
# Check the maintained entrypoint consumes this production helper, rather than retaining an independent stale sum.
$tokens = $null; $parseErrors = $null
$ast = [Management.Automation.Language.Parser]::ParseFile($RunnerPath, [ref]$tokens, [ref]$parseErrors)
$calls = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -eq 'Get-PhysicalMemoryAdmission' }, $true))
T 'maintained runner parses and consumes the tested physical calculator' ($parseErrors.Count -eq 0 -and $calls.Count -eq 1)
$reserveParameter = @($ast.ParamBlock.Parameters | Where-Object { $_.Name.VariablePath.UserPath -eq 'RamFloorGB' })
T 'maintained runner selects automatic profile reserve by default' ($reserveParameter.Count -eq 1 -and $reserveParameter[0].DefaultValue.Value -eq 0)
T 'commit cap calculation retains headroom minus margin' ((Get-JobMemoryCap ([UInt64](30GB)) 8 0 32) -eq [UInt64](22GB))
T 'unchanged runtime kill floor safety is accepted' (@(Test-SafetyParameters 4 8 8 32 16).Count -eq 0)
Write-Output "test_memory_admission: $pass PASS, $fail FAIL"
exit $(if ($fail) { 1 } else { 0 })
