# The opt-in Issue 71 transaction uses the current runner's two held leases.
function Get-S5ExtrasScope([string]$GamePath, [string]$FixtureLock) {
    $game = [IO.Path]::GetFullPath($GamePath).TrimEnd('\')
    $fixture = [bool]$FixtureLock
    if ($fixture) {
        if (-not $env:BYZ_SELFTEST_S5_EXTRAS_FIXTURE_PLAN) { return $null }
        $problem = Test-RunnerLockOverride $FixtureLock $game
        if ($problem) { throw $problem }
        $temp = [IO.Path]::GetFullPath($env:TEMP).TrimEnd('\') + '\'
        $plan = [IO.Path]::GetFullPath($env:BYZ_SELFTEST_S5_EXTRAS_FIXTURE_PLAN)
        if (-not $plan.StartsWith($temp, [StringComparison]::OrdinalIgnoreCase) -or
            (Split-Path -Leaf $game) -ne 'game' -or -not $env:BYZ_SELFTEST_S5_EXTRAS_FIXTURE_PYTHON) {
            throw 'Invalid owned extras trial fixture paths'
        }
        $python = $env:BYZ_SELFTEST_S5_EXTRAS_FIXTURE_PYTHON
    }
    else {
        if ($game -ine 'D:\SHCDE-rig\game') { return $null }
        $plan = Join-Path $PSScriptRoot 's5_extras_trial_plan.json'
        $python = $null
    }
    $rig = Split-Path -Parent $game
    return [ordered]@{ Game = $game; Rig = $rig; Hold = (Join-Path $rig 'state\HOLD'); Plan = $plan; Fixture = $fixture; Python = $python }
}

function Assert-S5ExtrasLegacyIdle($Scope) {
    foreach ($marker in @('state\ACTIVE_RUN.json', 'state\PAUSE', 'parked\apishared-before-rc')) {
        if (Test-Path -LiteralPath (Join-Path $Scope.Rig $marker)) { throw "The rig is busy or substituted ($marker)" }
    }
    if ($Scope.Fixture) { return }
    $legacy = @(Get-CimInstance Win32_Process -Filter "Name='pwsh.exe' OR Name='powershell.exe'" -ErrorAction Stop |
        Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -match '(?i)(?:run_rig|compose_profile|coinstall|copy_live)\.ps1(?:["'' ]|$)' })
    if ($legacy.Count -ne 0) { throw 'A legacy rig runner or provisioning process is active' }
}

function Get-S5ExtrasPackage($Scope) {
    if ($null -eq $Scope) { throw 'The extras trial is restricted to the exact D rig' }
    $bridge = Join-Path $PSScriptRoot 's5_extras_trial.py'
    $kernel = Join-Path $PSScriptRoot 's5_extras_trial_files.py'
    $planSha = Get-FileSha256 $Scope.Plan
    if ((-not $Scope.Fixture) -and $planSha -ne '784ecab6a72c723bf38f3df4fad90faf50d0396af8312710ffe05bc42179d5fd') {
        throw 'Extras trial plan differs from the qualified Issue 71 selection'
    }
    $kernelSha = Get-FileSha256 $kernel
    if ($kernelSha -ne 'f1813b915cf7ea2edc0a38582ca63a1ebca733ae495a240dc89ce89c150d96a8') {
        throw 'Extras trial kernel differs from its qualified managed proof'
    }
    return [ordered]@{ PlanSha256 = $planSha; KernelSha256 = $kernelSha; BridgeSha256 = (Get-FileSha256 $bridge); Bridge = $bridge }
}

function New-S5ExtrasTrialState($Scope, $Package, [string]$RunId) {
    if ($RunId -cnotmatch '^[a-zA-Z0-9][a-zA-Z0-9._-]{0,71}$') { throw 'Invalid extras trial run ID' }
    return [ordered]@{
        Schema = 'byz-selftest-s5-extras-binding/1'; Game = $Scope.Game; RunId = $RunId
        PlanSha256 = $Package.PlanSha256; KernelSha256 = $Package.KernelSha256; BridgeSha256 = $Package.BridgeSha256
        ParkName = "s5-d-extras-$RunId"; NativeRestoreComplete = $false; Closure = 'pending'; RecoveryAcquire = $null
    }
}

function Assert-S5ExtrasTrialState($Scope, $Package, $Context) {
    $owned = $Context.S5ExtrasTrial
    if ($null -eq $Scope -or $null -eq $owned -or $Context.Scenario -ne 'S5' -or
        $owned.Schema -cne 'byz-selftest-s5-extras-binding/1' -or $owned.Game -ine $Scope.Game -or
        $owned.RunId -cne $Context.RunId -or $owned.ParkName -cne "s5-d-extras-$($Context.RunId)" -or
        $owned.PlanSha256 -cne $Package.PlanSha256 -or $owned.KernelSha256 -cne $Package.KernelSha256 -or
        $owned.BridgeSha256 -cne $Package.BridgeSha256 -or $owned.Closure -cnotin @('pending', 'restored', 'never-armed')) {
        throw 'Stored extras trial binding differs from the exact run or package'
    }
}

function Test-S5ExtrasInstallLease($Context, $Lock) {
    if ($Lock.session -cne $Context.LockSession -or $Lock.token -cnotmatch '^[0-9a-f]{16}$') { return $false }
    if ($Lock.token -ceq $Context.Token) { return $true }
    # Survives a process loss between the maintained acquire returning its token
    # and our next state write. Only this run's unique advertised acquire can bind.
    $intent = $Context.S5ExtrasTrial.RecoveryAcquire
    return ($null -ne $intent -and $intent.Session -ceq $Context.LockSession -and
        $intent.RunId -ceq $Context.RunId -and $intent.Purpose -ceq $Lock.purpose)
}

function Invoke-S5ExtrasTrialFileOperation([ValidateSet('apply', 'recover')][string]$Action, $Scope, $Context, $RunnerLock) {
    if ($null -eq $RunnerLock -or -not $RunnerLock.Ok -or $null -eq $RunnerLock.Stream -or
        $RunnerLock.Stream.SafeFileHandle.IsClosed -or $RunnerLock.Stream.SafeFileHandle.IsInvalid -or
        $Context.RunnerPid -ne $PID -or $Context.Token -cnotmatch '^[0-9a-f]{16}$') {
        throw 'Extras file transaction requires the existing physical runner handle and D install token'
    }
    $pack = Get-S5ExtrasPackage $Scope
    Assert-S5ExtrasTrialState $Scope $pack $Context
    if ($Context.S5ExtrasTrial.Closure -ne 'pending') { throw 'Extras trial already closed' }
    if ($Action -eq 'recover' -and $Context.S5ExtrasTrial.NativeRestoreComplete -ne $true) { throw 'Ordinary game restore is still pending' }
    Assert-S5ExtrasLegacyIdle $Scope
    $payload = [ordered]@{
        action = $Action; game = $Scope.Game; run = $Context.Run; runId = $Context.RunId; session = $Context.LockSession
        machineLock = $RunnerLock.Path; runnerPid = $PID; fixture = $Scope.Fixture; planPath = $Scope.Plan
        runnerFileTimeUtc = [datetime]::new([long]$Context.RunnerStartTicks, [DateTimeKind]::Utc).ToFileTimeUtc()
        planSha256 = $pack.PlanSha256; kernelSha256 = $pack.KernelSha256
    }
    $si = [Diagnostics.ProcessStartInfo]::new()
    $si.FileName = if ($Scope.Fixture) { $Scope.Python } else { (Get-Command py -CommandType Application -ErrorAction Stop).Source }
    if (-not $Scope.Fixture) { $si.ArgumentList.Add('-3') }
    foreach ($arg in @('-I', '-S', '-B', '-X', 'utf8', $pack.Bridge)) { $si.ArgumentList.Add([string]$arg) }
    $si.UseShellExecute = $false; $si.CreateNoWindow = $true
    $si.RedirectStandardInput = $true; $si.RedirectStandardOutput = $true; $si.RedirectStandardError = $true
    $si.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
    $si.Environment['BYZ_S5_EXTRAS_TRIAL_TOKEN'] = [string]$Context.Token
    $child = [Diagnostics.Process]::Start($si)
    try {
        $stdout = $child.StandardOutput.ReadToEndAsync()
        $stderr = $child.StandardError.ReadToEndAsync()
        $child.StandardInput.Write(($payload | ConvertTo-Json -Compress))
        $child.StandardInput.Close()
        if (-not $child.WaitForExit(45000)) {
            $child.Kill($true)
            [void]$child.WaitForExit(3000)
            throw 'Extras file operation timed out with its intent retained'
        }
        $text = $stdout.GetAwaiter().GetResult()
        $problems = $stderr.GetAwaiter().GetResult()
        if ($child.ExitCode -ne 0 -or $text.Length -gt 8192) {
            throw "Extras file operation failed. $($problems.Substring(0, [Math]::Min(4000, $problems.Length)))"
        }
        $result = $text | ConvertFrom-Json -AsHashtable
        if ($result.schema -cne 'byz-selftest-s5-extras-operation/1' -or $result.action -cne $Action -or
            $result.planSha256 -cne $pack.PlanSha256 -or $result.parkedFiles -ne 37 -or
            ($Action -eq 'apply' -and $result.outcome -cne 'applied') -or
            ($Action -eq 'recover' -and $result.outcome -cnotin @('restored', 'never-armed'))) {
            throw 'Extras file operation produced an invalid receipt'
        }
        return [string]$result.outcome
    }
    finally { $child.Dispose() }
}
