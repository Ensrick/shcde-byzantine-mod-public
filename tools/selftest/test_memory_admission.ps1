<# Offline production-policy regression. Optional baseline paths permit the same checks against the failed policy.
   No game, Windows memory mutation, SDK build, or process launch. #>
param(
    [string]$RunnerLibPath = (Join-Path $PSScriptRoot 'RunnerLib.ps1'),
    [string]$RunnerPath = (Join-Path $PSScriptRoot 'run_headless.ps1'),
    [string]$WorkDir = (Join-Path ([IO.Path]::GetTempPath()) ('byz-memory-admission-' + [guid]::NewGuid().ToString('N').Substring(0, 8)))
)
$ErrorActionPreference = 'Stop'
. $RunnerLibPath
$pass = 0; $fail = 0
function T([string]$Name, [bool]$Ok) {
    if ($Ok) { $script:pass++ } else { $script:fail++ }
    Write-Output ("{0} {1}" -f $(if ($Ok) { 'PASS' } else { 'FAIL' }), $Name)
}
function Rejects([scriptblock]$Action) { try { & $Action | Out-Null; return $false } catch { return $true } }
# Receipts are read back the same way under Windows PowerShell 5.1 and pwsh 7: pwsh 7 converts ISO-8601 strings to
# DateTime in ConvertFrom-Json, and DateTime -eq "<...Z>" then casts the string to a local-time DateTime (7 false FAILs
# on 2026-12-03). -DateKind String (pwsh 7.5+) keeps the text; Test-UtcText accepts the text exactly, or a DateTime by
# its UTC instant (pwsh 7.0-7.4).
function Read-JsonFile([string]$Path) {
    $options = @{}
    if ((Get-Command ConvertFrom-Json).Parameters.ContainsKey('DateKind')) { $options.DateKind = 'String' }
    return (Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json @options)
}
function Test-UtcText($Value, [string]$Expected) {
    if ($Value -is [datetime]) {
        $want = [datetime]::Parse($Expected, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind)
        return $Value.ToUniversalTime().Ticks -eq $want.ToUniversalTime().Ticks
    }
    return ($null -ne $Value -and [string]$Value -ceq $Expected)
}
T 'UTC text: the exact text matches, other text does not' ((Test-UtcText '2026-12-01T01:22:05.8950000Z' '2026-12-01T01:22:05.8950000Z') -and -not (Test-UtcText '2026-12-01T01:22:05.8960000Z' '2026-12-01T01:22:05.8950000Z') -and -not (Test-UtcText $null '2026-12-01T01:22:05.8950000Z'))
T 'UTC text: a parsed date counts by its UTC instant (pwsh 7.0-7.4)' ((Test-UtcText ([datetime]::new(2026, 12, 1, 1, 22, 5, 895, [DateTimeKind]::Utc)) '2026-12-01T01:22:05.8950000Z') -and -not (Test-UtcText ([datetime]::new(2026, 12, 1, 1, 22, 6, 0, [DateTimeKind]::Utc)) '2026-12-01T01:22:05.8950000Z') -and (Test-UtcText ([datetime]::new(2026, 12, 1, 1, 22, 5, 895, [DateTimeKind]::Utc).ToLocalTime()) '2026-12-01T01:22:05.8950000Z'))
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
T 'S3 measured (run-20261204-034850) admits at 9.5 GiB: 5.5 GiB resident plus the 4 GiB reserve, 12 GiB commit' ($s3.WorkingSetGB -eq 5.5 -and $s3.ReserveGB -eq 4 -and $s3.JobGB -eq 12)
$s3c = Get-ScenarioMemoryNeed 'S3' 0 0 $false $true
T 'S3 retained cargo admits at 10 GiB on its unmeasured 16/6 floors' ($s3c.WorkingSetGB -eq 6 -and $s3c.ReserveGB -eq 4 -and $s3c.JobGB -eq 16)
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
T 'explicit budgets cannot lower S3''s measured 12/5.5 floors' ($lower.WorkingSetGB -eq 5.5 -and $lower.JobGB -eq 12)
T 'negative resident budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' 0 -1 })
T 'negative commitment budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' -1 0 })
T 'NaN resident budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' 0 ([double]::NaN) })
T 'infinite commitment budget refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' ([double]::PositiveInfinity) 0 })
T 'unknown scenario refuses' (Rejects { Get-ScenarioMemoryNeed 'unknown' })
T 'graphics flag with non-S0 scenario refuses' (Rejects { Get-ScenarioMemoryNeed 'S1' 0 0 $true })
$helper = Get-Command Get-PhysicalMemoryAdmission -ErrorAction SilentlyContinue
T 'production physical admission helper exists' ($null -ne $helper)
if ($helper) {
    foreach ($case in @(@('G0', $g0, 8.5), @('S1', $s1, 9.5), @('S2', $s2, 9.5), @('S3', $s3, 9.5), @('S3-cargo', $s3c, 10), @('S5', $s5, 9.5))) {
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
    T 'explicit reserve cannot go below the S3 reserve and kill floor (4 GiB)' (Rejects { Get-PhysicalMemoryAdmission ([UInt64](20GB)) $s3 3 })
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
# Exercise the actual runner assertion with synthetic OS readings and the production JSON writer.
# Save-State is a recording boundary; no native Start, game process, OS pressure or restore transaction runs.
# The AST checks below bind this tested assertion to the maintained pre-launch call; they are wiring guardrails,
# not proof of atomic OS readings, CreateProcess ordering under all races, watchdog behavior or live capacity.
$freshHelper = Get-Command Get-PreLaunchMemoryAdmission -ErrorAction SilentlyContinue
$assertions = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Assert-PreLaunchMemoryAdmission' }, $true))
T 'fresh pre-launch production calculator and assertion exist' ($null -ne $freshHelper -and $assertions.Count -eq 1)
if ($freshHelper -and $assertions.Count -eq 1) {
    if ((Test-Path -LiteralPath $WorkDir) -and @(Get-ChildItem -LiteralPath $WorkDir -Force).Count) { throw "WorkDir must be new or empty: $WorkDir" }
    [IO.Directory]::CreateDirectory($WorkDir) | Out-Null
    & {
        param($Definition, $FixtureRoot)
        . ([scriptblock]::Create($Definition))
        function Save-State([string]$Phase) { $script:lastAdmissionPhase = $Phase }
        function Get-RunnerProcessMemorySnapshot {
            [pscustomobject]@{ ProcessId = 321; PrivateBytes = [long]123456; WorkingSetBytes = $null; TelemetryOk = $false
                SampleStartedAtUtc = $at.AddSeconds(1).ToString('o'); SampleCompletedAtUtc = $at.AddSeconds(2).ToString('o')
                Error = [pscustomobject]@{ Phase = 'counters'; Type = 'System.IO.IOException'; Message = 'controlled optional process telemetry failure' }; CleanupError = $null }
        }
        $memNeed = Get-ScenarioMemoryNeed 'S0' 0 0 $true
        $cap = [UInt64](13GB); $CommitMarginGB = 8; $RamFloorGB = 0; $RamKillFloorGB = 4; $CommitKillFloorGB = 8
        $at = [datetime]::Parse('2026-12-01T01:22:05.895Z').ToUniversalTime()
        $entryProcess = [pscustomobject]@{ ProcessId = 321; PrivateBytes = [long]70000; WorkingSetBytes = [long]40000; TelemetryOk = $true
            SampleStartedAtUtc = $at.AddMinutes(-1).ToString('o'); SampleCompletedAtUtc = $at.AddSeconds(-59).ToString('o'); Error = $null; CleanupError = $null }
        $cases = @(
            @('healthy', [UInt64](8.5GB), [UInt64](21GB), 'admit'),
            @('resident-dropped', [UInt64](8.5GB - 1), [UInt64](24.7GB), 'environment'),
            @('commit-dropped', [UInt64](9GB), [UInt64](21GB - 1), 'shrink'),
            @('commit-below-minimum', [UInt64](9GB), [UInt64](20GB - 1), 'environment'),
            @('telemetry-zero', [UInt64]0, [UInt64]0, 'telemetry'),
            @('physical-telemetry-zero', [UInt64]0, [UInt64](21GB), 'telemetry'),
            @('commit-telemetry-zero', [UInt64](9GB), [UInt64]0, 'telemetry')
        )
        foreach ($case in $cases) {
            $fixture = Join-Path $FixtureRoot $case[0]
            [IO.Directory]::CreateDirectory($fixture) | Out-Null
            $ctx = [ordered]@{ Run = $fixture; Launched = $false; MemoryFloor = $null; EndReason = 'not launched'; PreLaunchMemoryAdmission = $null; PreparationEntryRunnerProcess = $entryProcess }
            $script:lastAdmissionPhase = $null
            $startReached = 0; $caught = $null
            try {
                Assert-PreLaunchMemoryAdmission $case[1] $case[2] $at
                # Sentinel for the caller continuation; not an invocation/emulation of the native Start.
                $startReached++
            } catch { $caught = $_.Exception }
            $receiptPath = Join-Path $fixture 'prelaunch-memory.json'
            $receipt = if (Test-Path -LiteralPath $receiptPath) { Read-JsonFile $receiptPath } else { $null }
            T "$($case[0]): persisted exact fresh raw counters and UTC" ($null -ne $receipt -and [UInt64]$receipt.AvailablePhysicalBytes -eq $case[1] -and [UInt64]$receipt.AvailableCommitBytes -eq $case[2] -and (Test-UtcText $receipt.MeasuredAtUtc $at.ToString('o')))
            T "$($case[0]): persisted existing budgets, fixed cap, margins and kill floors" ($null -ne $receipt -and $receipt.RequiredPhysicalBytes -eq 8.5GB -and $receipt.ResidentBudgetBytes -eq 4.5GB -and $receipt.PhysicalReserveBytes -eq 4GB -and $receipt.SelectedJobCapBytes -eq 13GB -and $receipt.MinimumJobCapBytes -eq 12GB -and $receipt.CommitMarginBytes -eq 8GB -and $receipt.RequiredCommitHeadroomBytes -eq 21GB -and $receipt.PhysicalKillFloorBytes -eq 4GB -and $receipt.CommitKillFloorBytes -eq 8GB -and $cap -eq 13GB)
            if ($case[3] -eq 'admit') {
                T 'fresh healthy boundary reaches caller continuation without an environment abort' ($startReached -eq 1 -and $null -eq $caught -and $receipt.Ok -and -not $ctx.MemoryFloor -and -not $ctx.Launched)
                T 'fresh healthy boundary keeps the selected cap (exact fit of cap plus margin)' (-not $receipt.JobCapShrunk -and [UInt64]$receipt.EffectiveJobCapBytes -eq 13GB -and $null -eq $receipt.JobCapAdjustment)
            } elseif ($case[3] -eq 'shrink') {
                T "$($case[0]): headroom one byte short of cap plus margin shrinks the cap instead of refusing" ($startReached -eq 1 -and $null -eq $caught -and $receipt.Ok -and $receipt.JobCapShrunk -and [UInt64]$receipt.EffectiveJobCapBytes -eq ([UInt64](13GB) - 1) -and -not $ctx.MemoryFloor -and $null -eq $script:lastAdmissionPhase)
                T "$($case[0]): both caps are recorded" ([UInt64]$receipt.SelectedJobCapBytes -eq 13GB -and $receipt.JobCapAdjustment -like 'job cap shrunk at the fresh recheck from 13.00 to 13.00 GiB (fresh commit headroom 21.00 GiB minus margin 8.00; scenario minimum 12.00)') $receipt.JobCapAdjustment
            } elseif ($case[3] -eq 'telemetry') {
                T "$($case[0]): unreadable counters deny continuation as ordinary error" ($startReached -eq 0 -and $caught -is [InvalidOperationException] -and $caught -isnot [OperationCanceledException] -and -not $receipt.Ok -and -not $receipt.TelemetryOk -and -not $ctx.Launched -and -not $ctx.MemoryFloor -and $null -eq $script:lastAdmissionPhase)
                T "$($case[0]): missing driver remains FAIL instead of environment INCOMPLETE" ((Get-OverallVerdict @('PASS runner') @() $false $ctx.MemoryFloor) -eq 'FAIL')
            } else {
                T "$($case[0]): failed fresh admission never reaches Start continuation" ($startReached -eq 0 -and $caught -is [OperationCanceledException] -and -not $receipt.Ok -and -not $ctx.Launched -and $script:lastAdmissionPhase -eq 'launch-refused-memory')
                T "$($case[0]): missing driver is environment INCOMPLETE, restore failure remains FAIL" ((Get-OverallVerdict @('PASS runner') @() $false $ctx.MemoryFloor) -eq 'INCOMPLETE' -and (Get-OverallVerdict @('FAIL restore') @() $false $ctx.MemoryFloor) -eq 'FAIL')
            }
        }
        $early = Get-PhysicalMemoryAdmission ([UInt64](8.65GB)) $memNeed 0 4
        $late = Get-PreLaunchMemoryAdmission ([UInt64](8.49GB)) ([UInt64](24.7GB)) $memNeed $cap 8 0 4 8 $at
        $healthyReceipt = Read-JsonFile (Join-Path $FixtureRoot 'healthy/prelaunch-memory.json')
        T 'optional own-runner telemetry failure is recorded without changing a healthy launch admission' ($null -ne $healthyReceipt.RunnerProcessMemory.PreLaunch.Error -and $healthyReceipt.Ok)
        $entryRead = $healthyReceipt.RunnerProcessMemory.PreparationEntry; $prelaunchRead = $healthyReceipt.RunnerProcessMemory.PreLaunch
        T 'receipt retains entry and prelaunch process counters/UTC separately from system admission' ($entryRead.ProcessId -eq 321 -and $entryRead.PrivateBytes -eq 70000 -and $entryRead.WorkingSetBytes -eq 40000 -and (Test-UtcText $entryRead.SampleStartedAtUtc $at.AddMinutes(-1).ToString('o')) -and $prelaunchRead.ProcessId -eq 321 -and $prelaunchRead.PrivateBytes -eq 123456 -and $null -eq $prelaunchRead.WorkingSetBytes -and (Test-UtcText $prelaunchRead.SampleStartedAtUtc $at.AddSeconds(1).ToString('o')) -and (Test-UtcText $prelaunchRead.SampleCompletedAtUtc $at.AddSeconds(2).ToString('o')) -and (Test-UtcText $healthyReceipt.MeasuredAtUtc $at.ToString('o')))
        T 'an earlier 8.65 GiB PASS cannot admit a later resident shortfall' ($early.Ok -and -not $late.Ok)
        $smallCap = Get-PreLaunchMemoryAdmission ([UInt64](9GB)) ([UInt64](30GB)) $memNeed ([UInt64](11GB)) 8 0 4 8 $at
        T 'fresh headroom cannot admit a selected cap below the existing scenario commitment budget' (-not $smallCap.Ok -and $smallCap.SelectedJobCapBytes -eq 11GB -and $smallCap.EffectiveJobCapBytes -eq 0 -and ($smallCap.Problems -join ';') -like '*below the scenario minimum*')
        # run-20261203-164702 (S1, 2026-12-03 16:47:25): cap 23.71 GiB sized at preflight, fresh headroom 31.59 GiB, 13.7 GiB RAM.
        $s1Need = Get-ScenarioMemoryNeed 'S1'
        $r164702 = Get-PreLaunchMemoryAdmission ([UInt64]14733254656) ([UInt64]33922174976) $s1Need ([UInt64]25456115712) 8 0 4 8 $at
        T 'run-20261203-164702: the fresh recheck now shrinks the cap to headroom minus margin (23.59 GiB) and admits' ($r164702.Ok -and $r164702.JobCapShrunk -and $r164702.EffectiveJobCapBytes -eq ([UInt64]33922174976 - [UInt64]8589934592) -and $r164702.SelectedJobCapBytes -eq 25456115712 -and $r164702.Problems.Count -eq 0) ($r164702.Problems -join '; ')
        T 'run-20261203-164702: the shrink is recorded with both caps' ($r164702.JobCapAdjustment -eq 'job cap shrunk at the fresh recheck from 23.71 to 23.59 GiB (fresh commit headroom 31.59 GiB minus margin 8.00; scenario minimum 12.00)') $r164702.JobCapAdjustment
        $r164702low = Get-PreLaunchMemoryAdmission ([UInt64]14733254656) ([UInt64](20GB - 1)) $s1Need ([UInt64]25456115712) 8 0 4 8 $at
        T 'run-20261203-164702 numbers with headroom under minimum plus margin still refuse, naming the minimum' (-not $r164702low.Ok -and $r164702low.EffectiveJobCapBytes -eq 0 -and ($r164702low.Problems -join ';') -like 'even the scenario minimum job cap 12.00 GiB plus margin 8.00 GiB does not fit fresh commit headroom 20.00 GiB (selected cap 23.71 GiB)') ($r164702low.Problems -join '; ')
        $r164702ram = Get-PreLaunchMemoryAdmission ([UInt64](9GB)) ([UInt64]33922174976) $s1Need ([UInt64]25456115712) 8 0 4 8 $at
        T 'a shrunk cap never overrides the physical RAM refusal' (-not $r164702ram.Ok -and $r164702ram.JobCapShrunk -and ($r164702ram.Problems -join ';') -like 'available physical RAM*')
        $runnerText = $ast.Extent.Text
        $iAssert = $runnerText.IndexOf('    Assert-PreLaunchMemoryAdmission ([HiddenDesktopProcess]::AvailablePhysicalBytes())')
        $iShrink = $runnerText.IndexOf('$cap = [UInt64]$ctx.PreLaunchMemoryAdmission.EffectiveJobCapBytes')
        $iIntent = $runnerText.IndexOf('    $ctx.Launched = $true')
        T 'the maintained runner launches with the cap the fresh recheck admitted (after the recheck, before the launch intent)' ($iAssert -gt 0 -and $iShrink -gt $iAssert -and $iIntent -gt $iShrink -and $runnerText.Contains('$ctx.Cap = $cap') -and $runnerText.Contains("if (`$ctx.JobCapAdjustment) { Add-RunnerLine 'NOTE' `$ctx.JobCapAdjustment }"))
        # A failed receipt write is a runner error, not a memory cancellation or launch permission.
        $blocked = Join-Path $FixtureRoot 'blocked-receipt'
        [IO.Directory]::CreateDirectory((Join-Path $blocked 'prelaunch-memory.json.tmp')) | Out-Null
        $ctx = [ordered]@{ Run = $blocked; Launched = $false; MemoryFloor = $null; EndReason = 'not launched'; PreLaunchMemoryAdmission = $null; PreparationEntryRunnerProcess = $entryProcess }
        $startReached = 0; $caught = $null
        try { Assert-PreLaunchMemoryAdmission ([UInt64](8.49GB)) ([UInt64](24.7GB)) $at; $startReached++ } catch { $caught = $_.Exception }
        T 'receipt persistence failure blocks continuation and is not classified as environment memory abort' ($startReached -eq 0 -and $null -ne $caught -and $caught -isnot [OperationCanceledException] -and -not $ctx.MemoryFloor -and (Get-OverallVerdict @('PASS runner') @() $false $ctx.MemoryFloor) -eq 'FAIL')
    } $assertions[0].Extent.Text $WorkDir
}

# Execute the actual launch-intent/state-publication segment, ending immediately before native Start.
# Save-State is a controlled success/failure boundary; the continuation counter is a Start sentinel only.
# This proves the in-process synchronous exception path. It does not launch a process, simulate process
# death, execute restoration, or resolve a state write/rename that succeeded before another write threw.
$launchIntent = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$ctx.Launched' -and $n.Right.Extent.Text -ceq '$true' }, $true))
$nativeStart = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.InvokeMemberExpressionAst] -and $n.Expression.Extent.Text -eq '[HiddenDesktopProcess]' -and $n.Member.Extent.Text -eq 'Start' }, $true))
T 'launch-intent fixture selects one production handoff before native Start' ($launchIntent.Count -eq 1 -and $nativeStart.Count -eq 1 -and $launchIntent[0].Extent.EndOffset -lt $nativeStart[0].Extent.StartOffset)
if ($launchIntent.Count -eq 1 -and $nativeStart.Count -eq 1 -and $launchIntent[0].Extent.EndOffset -lt $nativeStart[0].Extent.StartOffset) {
    # The member call is inside an assignment. Stop at that statement's beginning so the extracted
    # production text remains a complete script, with no native call or dangling '$game ='.
    $startStatement = $nativeStart[0]
    while ($startStatement -and $startStatement -isnot [Management.Automation.Language.AssignmentStatementAst]) { $startStatement = $startStatement.Parent }
    if (-not $startStatement) { throw 'Native Start has no assignment boundary for this fixture.' }
    $segment = $ast.Extent.Text.Substring($launchIntent[0].Extent.StartOffset, $startStatement.Extent.StartOffset - $launchIntent[0].Extent.StartOffset)
    foreach ($stateWriteFails in @($true, $false)) {
        & {
            param($Definition, $ShouldFail)
            $ctx = [ordered]@{ Launched = $false; MemoryFloor = $null }
            $boundary = [ordered]@{ Calls = 0; Phase = $null; SawIntent = $false }
            function Save-State([string]$Phase) {
                $boundary.Calls++; $boundary.Phase = $Phase; $boundary.SawIntent = $ctx.Launched
                if ($ShouldFail) { throw [IO.IOException]::new('controlled launch-state publication failure') }
            }
            $startReached = 0; $caught = $null
            try { . ([scriptblock]::Create($Definition)); $startReached++ } catch { $caught = $_.Exception }
            T "launch state publication ($ShouldFail failure): existing launch-intent ordering retained" ($boundary.Calls -eq 1 -and $boundary.Phase -ceq 'launching' -and $boundary.SawIntent)
            if ($ShouldFail) {
                T 'launch state write failure blocks Start continuation and clears in-memory lifetime attribution' ($startReached -eq 0 -and -not $ctx.Launched -and $caught -is [IO.IOException] -and $caught.Message -eq 'controlled launch-state publication failure')
                T 'launch state write failure is an ordinary FAIL, never an environment memory abort' (-not $ctx.MemoryFloor -and $caught -isnot [OperationCanceledException] -and (Get-OverallVerdict @('PASS runner') @() $false $ctx.MemoryFloor) -eq 'FAIL')
            } else {
                T 'successful launch state publication preserves intent and reaches Start continuation once' ($startReached -eq 1 -and $ctx.Launched -and $null -eq $caught)
            }
        } $segment $stateWriteFails
    }
}
# Own-runner memory is diagnostic only. These process wrappers are explicit boundary doubles;
# no host process census, actual process metrics, memory mutation or child launch runs here.
$processHelper = Get-Command Get-RunnerProcessMemorySnapshot -ErrorAction SilentlyContinue
T 'own-runner process telemetry helper exists' ($null -ne $processHelper)
if ($processHelper) {
    function New-MemoryProcessBoundary {
        $value = [pscustomobject]@{ Id = 321; PrivateMemorySize64 = [long]123456; WorkingSet64 = [long]65432; Refreshed = 0; Disposed = 0 }
        $value | Add-Member -MemberType ScriptMethod -Name Refresh -Value { $this.Refreshed++ }
        $value | Add-Member -MemberType ScriptMethod -Name Dispose -Value { $this.Disposed++ }
        return $value
    }
    $processBoundary = New-MemoryProcessBoundary
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'own-runner snapshot preserves PID and exact private/resident byte units' ($sample.TelemetryOk -and $sample.ProcessId -eq 321 -and $sample.PrivateBytes -eq 123456 -and $sample.WorkingSetBytes -eq 65432 -and $null -eq $sample.Error -and $null -eq $sample.CleanupError)
    $begin = [datetime]::Parse($sample.SampleStartedAtUtc, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind)
    $end = [datetime]::Parse($sample.SampleCompletedAtUtc, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind)
    T 'own-runner read has its actual ordered UTC window, not the system-admission timestamp' ($begin.Kind -eq [DateTimeKind]::Utc -and $end.Kind -eq [DateTimeKind]::Utc -and $end -ge $begin)
    T 'own-runner process wrapper is refreshed once and disposed once' ($processBoundary.Refreshed -eq 1 -and $processBoundary.Disposed -eq 1)
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { throw [IO.IOException]::new('controlled current-process failure') }
    T 'process-reader failure records unknown counters and original diagnostic without throwing' (-not $sample.TelemetryOk -and $null -eq $sample.ProcessId -and $null -eq $sample.PrivateBytes -and $null -eq $sample.WorkingSetBytes -and $sample.Error.Phase -eq 'current-process' -and $sample.Error.Message -like '*controlled current-process failure*')
    $processBoundary = New-MemoryProcessBoundary
    $processBoundary | Add-Member -MemberType ScriptProperty -Name WorkingSet64 -Value { throw [IO.IOException]::new('controlled working-set read failure') } -Force
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'counter-read failure retains actual earlier fields and disposes its wrapper' (-not $sample.TelemetryOk -and $sample.ProcessId -eq 321 -and $sample.PrivateBytes -eq 123456 -and $null -eq $sample.WorkingSetBytes -and $sample.Error.Phase -eq 'counters' -and $sample.Error.Message -like '*controlled working-set read failure*' -and $sample.Error.BaseType -eq 'System.IO.IOException' -and $sample.Error.BaseMessage -eq 'controlled working-set read failure' -and $processBoundary.Disposed -eq 1)
    $processBoundary | Add-Member -MemberType ScriptMethod -Name Dispose -Value { $this.Disposed++; throw [IO.IOException]::new('controlled process dispose failure') } -Force
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'cleanup failure cannot replace the earlier read diagnostic' (-not $sample.TelemetryOk -and $sample.Error.Message -like '*controlled working-set read failure*' -and $sample.CleanupError.Phase -eq 'dispose' -and $sample.CleanupError.Message -like '*controlled process dispose failure*' -and $sample.Error.BaseMessage -eq 'controlled working-set read failure' -and $sample.CleanupError.BaseMessage -eq 'controlled process dispose failure')
    $processBoundary = New-MemoryProcessBoundary; $processBoundary.PrivateMemorySize64 = 0
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'nonpositive process observation is retained as diagnostic data without a memory verdict' (-not $sample.TelemetryOk -and $sample.PrivateBytes -eq 0 -and $sample.WorkingSetBytes -eq 65432 -and $sample.Error.Phase -eq 'counters')
    # This CLR property boundary demonstrates the same production adapter failure
    # as ScriptProperty: dotted reads suppress its exception. The fixture compiles
    # this tiny managed double only, never queries a real process or calls native code.
    Add-Type -TypeDefinition @"
using System;
using System.IO;
public sealed class ByzRunnerTelemetryGetterBoundary {
 public int Id { get { return 321; } }
 public long PrivateMemorySize64 { get { return 123456; } }
 public long WorkingSet64 { get { throw new IOException("controlled CLR working-set read failure"); } }
 public bool FailDispose;
 public int Disposed;
 public void Refresh() {}
 public void Dispose() { Disposed++; if (FailDispose) throw new IOException("controlled CLR dispose failure"); }
}
"@
    $processBoundary = [ByzRunnerTelemetryGetterBoundary]::new()
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'CLR getter failure preserves original IOException instead of manufacturing a zero counter' (-not $sample.TelemetryOk -and $sample.ProcessId -eq 321 -and $sample.PrivateBytes -eq 123456 -and $null -eq $sample.WorkingSetBytes -and $sample.Error.Phase -eq 'counters' -and $sample.Error.BaseType -eq 'System.IO.IOException' -and $sample.Error.BaseMessage -eq 'controlled CLR working-set read failure' -and $processBoundary.Disposed -eq 1)
    $processBoundary.FailDispose = $true
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'CLR read and disposal failures retain their separate original diagnostics' (-not $sample.TelemetryOk -and $sample.Error.BaseType -eq 'System.IO.IOException' -and $sample.Error.BaseMessage -eq 'controlled CLR working-set read failure' -and $sample.CleanupError.BaseType -eq 'System.IO.IOException' -and $sample.CleanupError.BaseMessage -eq 'controlled CLR dispose failure' -and $processBoundary.Disposed -eq 2)
    $processBoundary = New-MemoryProcessBoundary; $processBoundary.WorkingSet64 = $null
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'null process counter remains unknown with a distinct diagnostic and released wrapper' (-not $sample.TelemetryOk -and $null -eq $sample.WorkingSetBytes -and $sample.Error.BaseType -eq 'System.InvalidOperationException' -and $sample.Error.BaseMessage -like '*returned null*' -and $processBoundary.Disposed -eq 1)
    $processBoundary = New-MemoryProcessBoundary; $processBoundary.PSObject.Properties.Remove('WorkingSet64')
    $sample = Get-RunnerProcessMemorySnapshot -ReadCurrentProcess { $processBoundary }
    T 'absent process counter remains unknown and distinguishable from zero or null' (-not $sample.TelemetryOk -and $null -eq $sample.WorkingSetBytes -and $sample.Error.BaseType -eq 'System.MissingMemberException' -and $sample.Error.BaseMessage -like '*is absent*' -and $processBoundary.Disposed -eq 1)

}
$entrySamples = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$runnerPreparationEntry' }, $true))
$preflightSamples = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -eq 'Get-PhysicalMemoryAdmission' }, $true))
T 'entry process sample is wired before preflight, not a retrospective after-preparation reading' ($entrySamples.Count -eq 1 -and $preflightSamples.Count -eq 1 -and $entrySamples[0].Extent.EndOffset -lt $preflightSamples[0].Extent.StartOffset)
$processReads = @($ast.FindAll({ param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -eq 'Get-RunnerProcessMemorySnapshot' }, $true))
T 'maintained runner contains only entry and immediate-prelaunch process observations, no polling' ($processReads.Count -eq 2 -and @($assertions[0].Body.FindAll({ param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -eq 'Get-RunnerProcessMemorySnapshot' }, $true)).Count -eq 1)

Write-Output "test_memory_admission: $pass PASS, $fail FAIL"
exit $(if ($fail) { 1 } else { 0 })
