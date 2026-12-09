#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory = $true)][string]$Packet)

# This host is admitted only by its immutable R43 packet and ready independent
# guardian. Merely reading this source does not qualify a native workload.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$helperSha = '62bac34b9e02f14ce3c706d88d02698a53b064e7a92898eb3c58ebe6f1e88408'
$hostClock = [Diagnostics.Stopwatch]::StartNew()
$packetStream = $null
$inputStreams = [Collections.Generic.Dictionary[string, IO.FileStream]]::new([StringComparer]::OrdinalIgnoreCase)
$child = $null
$request = $null
$outPath = $null
$packetSha = $null
$nonce = $null
$failure = $null
$cleanupFailures = [Collections.Generic.List[string]]::new()
$exitProven = $false
$childExit = $null
$childPid = $null
$actualCap = $null
$peakJob = $null
$peakWorkingSet = $null
$watchdogReason = $null
$disposed = $false
$packetUnchanged = $false
$inputsUnchanged = $false
$inputPinsComplete = $false
$childSeconds = $null
$childClock = $null
$startPublished = $false

function Require([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw [InvalidOperationException]::new($Message) }
}

function UtcMilliseconds {
    return [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
}

function AbsolutePath([object]$Value, [string]$Label) {
    Require ($Value -is [string] -and $Value.Length -gt 0 -and $Value.IndexOf([char]0) -lt 0) "$Label must be a nonempty NUL-free string"
    Require ([IO.Path]::IsPathFullyQualified($Value)) "$Label must be absolute"
    return [IO.Path]::GetFullPath($Value)
}

function IntegerValue([object]$Value, [string]$Label) {
    Require ($Value -is [long] -or $Value -is [int]) "$Label must be an integer"
    return [long]$Value
}

function StreamSha([IO.FileStream]$Stream) {
    $Stream.Position = 0
    # These APIs also exist in pwsh7.0's runtime; newer HashData/ToHexString
    # overloads would silently narrow the declared minimum host version.
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($algorithm.ComputeHash($Stream)).Replace('-', '').ToLowerInvariant() }
    finally { $algorithm.Dispose() }
}

function ReadSmallJson([string]$Path, [bool]$MissingAllowed = $false) {
    if ($MissingAllowed -and -not [IO.File]::Exists($Path)) { return $null }
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read,
        [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete)
    try {
        Require ($stream.Length -gt 0 -and $stream.Length -le 16384) 'Handshake record must be nonempty and at most16KiB'
        $reader = [IO.StreamReader]::new($stream, [Text.UTF8Encoding]::new($false, $true), $true, 4096, $true)
        try { $raw = $reader.ReadToEnd() } finally { $reader.Dispose() }
        Require ($raw.Length -le 16384) 'Handshake record grew beyond16KiB'
        $row = ConvertFrom-Json -InputObject $raw -AsHashtable -Depth 8
        Require ($row -is [Collections.IDictionary]) 'Handshake record must be an object'
        return $row
    }
    finally { $stream.Dispose() }
}

function CheckControllerHeartbeat {
    $row = ReadSmallJson $request.controller_heartbeat
    Require ($row.Contains('nonce') -and $row.nonce -ceq $nonce -and $row.Contains('utc_ms')) 'Controller heartbeat identity differs'
    $stamp = IntegerValue $row.utc_ms 'Controller heartbeat utc_ms'
    $age = (UtcMilliseconds) - $stamp
    Require ($age -ge 0 -and $age -le 5000) 'Controller heartbeat is stale or from the future'
}

function CheckGuardianReady {
    $row = ReadSmallJson $request.guardian_ready
    Require ($row.Contains('nonce') -and $row.nonce -ceq $nonce -and $row.Contains('ready') -and
        $row.ready -is [bool] -and $row.ready) 'Independent guardian is not ready for this nonce'
    CheckControllerHeartbeat
}

function Publish([string]$Name, [Collections.IDictionary]$Record, [bool]$Once = $false) {
    $Record['nonce'] = $nonce
    $Record['utc_ms'] = UtcMilliseconds
    $Record['host_pid'] = $PID
    $Record['fixture'] = $request.fixture
    $target = [IO.Path]::Combine($outPath, $Name)
    $temporary = $target + '.' + [Guid]::NewGuid().ToString('N') + '.pending'
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes((ConvertTo-Json -InputObject $Record -Depth 12 -Compress) + "`n")
    Require ($bytes.Length -le 262144) 'Host record exceeds256KiB'
    $stream = $null
    try {
        $stream = [IO.File]::Open($temporary, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::Read)
        $stream.Write($bytes, 0, $bytes.Length)
        $stream.Flush($true)
        $stream.Dispose(); $stream = $null
        [IO.File]::Move($temporary, $target, -not $Once)
    }
    finally {
        if ($null -ne $stream) { $stream.Dispose() }
        # Only this invocation's unique pending record is eligible for cleanup.
        if ([IO.File]::Exists($temporary)) { [IO.File]::Delete($temporary) }
    }
}

function WindowsArgument([AllowEmptyString()][string]$Value) {
    Require ($Value.IndexOf([char]0) -lt 0) 'A command argument contains NUL'
    if ($Value.Length -gt 0 -and $Value -notmatch '[\s"]') { return $Value }
    $text = [Text.StringBuilder]::new()
    [void]$text.Append([char]34)
    $slashes = 0
    foreach ($character in $Value.ToCharArray()) {
        if ($character -eq [char]92) { $slashes++; continue }
        if ($character -eq [char]34) {
            [void]$text.Append([char]92, 2 * $slashes + 1)
            [void]$text.Append([char]34)
        }
        else {
            [void]$text.Append([char]92, $slashes)
            [void]$text.Append($character)
        }
        $slashes = 0
    }
    [void]$text.Append([char]92, 2 * $slashes)
    [void]$text.Append([char]34)
    return $text.ToString()
}

function CheckPinnedInputs {
    Require ($inputPinsComplete -and $inputStreams.Count -eq $request.inputs.Count) 'Pinned input capture is incomplete'
    foreach ($entry in $inputStreams.GetEnumerator()) {
        Require ((StreamSha $entry.Value) -ceq $request.inputs[$entry.Key]) ('Pinned input changed: ' + $entry.Key)
    }
    Require ((StreamSha $packetStream) -ceq $packetSha) 'Immutable packet changed'
}

try {
    Require ($IsWindows -and $PSVersionTable.PSVersion.Major -ge 7 -and $PSVersionTable.PSEdition -eq 'Core') 'Windows pwsh7 or later is required'
    $packetPath = AbsolutePath $Packet 'Packet'
    $packetStream = [IO.File]::Open($packetPath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    Require ($packetStream.Length -gt 0 -and $packetStream.Length -le 262144) 'Packet must be nonempty and at most256KiB'
    $packetSha = StreamSha $packetStream
    $packetStream.Position = 0
    $reader = [IO.StreamReader]::new($packetStream, [Text.UTF8Encoding]::new($false, $true), $true, 4096, $true)
    try { $raw = $reader.ReadToEnd() } finally { $reader.Dispose() }
    $request = ConvertFrom-Json -InputObject $raw -AsHashtable -Depth 12
    Require ($request -is [Collections.IDictionary] -and $request.schema -ceq 'lord_r43_ps_host/1') 'Unexpected R43 host packet schema'
    Require ($request.nonce -is [string] -and $request.nonce -cmatch '\A[A-Za-z0-9_.-]{16,128}\z') 'A finite nonce is required'
    $nonce = $request.nonce
    $outPath = AbsolutePath $request.out 'Output directory'
    Require ([IO.Directory]::Exists($outPath)) 'Controller must create the owned output directory first'
    Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $request.guardian_ready 'Guardian ready'), [IO.Path]::Combine($outPath, 'GUARDIAN_READY.json'))) 'Guardian-ready path escapes its exact output leaf'
    Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $request.controller_heartbeat 'Controller heartbeat'), [IO.Path]::Combine($outPath, 'CONTROLLER_HEARTBEAT.json'))) 'Controller heartbeat path escapes its exact output leaf'
    Require ($request.fixture -is [bool]) 'Fixture must be a boolean'
    $jobBytes = IntegerValue $request.job_bytes 'Job bytes'
    $physicalFloor = IntegerValue $request.physical_floor_bytes 'Physical floor'
    $commitFloor = IntegerValue $request.commit_floor_bytes 'Commit floor'
    $childWall = IntegerValue $request.child_wall_seconds 'Child wall seconds'
    $guardianWall = IntegerValue $request.guardian_wall_seconds 'Guardian wall seconds'
    Require ($physicalFloor -eq 4GB -and $commitFloor -eq 6GB) 'Unchanged4GiB physical and6GiB commit floors are required'
    if ($request.fixture) {
        Require ($jobBytes -eq 128MB -and $childWall -eq 12 -and $guardianWall -eq 15) 'Fixture caps differ from the finite non-admission fixture'
    }
    else {
        Require ($jobBytes -eq 3GB -and $childWall -eq 1600 -and $guardianWall -eq 1650) 'Real R43 resource caps differ'
    }
    Require ($request.command -is [Collections.IDictionary]) 'Command must be an object'
    $exePath = AbsolutePath $request.command.exe 'Command executable'
    $cwdPath = AbsolutePath $request.command.cwd 'Command working directory'
    Require ([IO.File]::Exists($exePath) -and [IO.Directory]::Exists($cwdPath)) 'Command executable or working directory is missing'
    Require ($request.command.arguments -is [array] -and $request.command.arguments.Count -le 256) 'Command arguments must be a finite array'
    $quoted = [Collections.Generic.List[string]]::new()
    foreach ($argument in $request.command.arguments) {
        Require ($argument -is [string]) 'Every command argument must be a string'
        $quoted.Add((WindowsArgument $argument))
    }
    $argumentLine = [string]::Join(' ', $quoted)
    Require ($argumentLine.Length + $exePath.Length + 4 -lt 32767) 'Win32 command line is too long'
    Require ($request.inputs -is [Collections.IDictionary] -and $request.inputs.Count -ge 2 -and $request.inputs.Count -le 256) 'Finite pinned input map required'
    $ownPath = [IO.Path]::GetFullPath($PSCommandPath)
    $sourcePath = AbsolutePath $request.hidden_desktop_source 'HiddenDesktopProcess source'
    $expectedSource = [IO.Path]::GetFullPath([IO.Path]::Combine([string[]]@($PSScriptRoot, '..', '..', '..', '..', '..', '..', 'tools', 'selftest', 'HiddenDesktopProcess.cs')))
    Require ([StringComparer]::OrdinalIgnoreCase.Equals($sourcePath, $expectedSource)) 'Only the original repository HiddenDesktopProcess source is permitted'
    # Ready independent supervision MUST precede compilation and native creation.
    # It also precedes streaming potentially large pinned inputs. The independent
    # guardian covers a blocked hash read, Add-Type or native watchdog call.
    $readyClock = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        Require ($readyClock.Elapsed.TotalSeconds -lt 10) 'Independent guardian was not ready within10seconds'
        $ready = ReadSmallJson $request.guardian_ready $true
        if ($null -ne $ready) {
            Require ($ready.Contains('nonce') -and $ready.nonce -ceq $nonce) 'Guardian-ready nonce differs'
            Require ($ready.Contains('ready') -and $ready.ready -is [bool]) 'Guardian-ready status is malformed'
            if ($ready.ready) { CheckGuardianReady; break }
        }
        if ([IO.File]::Exists($request.controller_heartbeat)) { CheckControllerHeartbeat }
        Start-Sleep -Milliseconds 100
    }
    foreach ($entry in $request.inputs.GetEnumerator()) {
        $inputPath = AbsolutePath $entry.Key 'Pinned input'
        Require ($entry.Value -is [string] -and $entry.Value -cmatch '\A[0-9a-f]{64}\z') 'Pinned inputs require lowercase SHA256'
        Require ([StringComparer]::OrdinalIgnoreCase.Equals($inputPath, [string]$entry.Key)) 'Pinned paths must already be normalized'
        Require (-not $inputStreams.ContainsKey($inputPath)) 'Aliased pinned input path'
        $stream = [IO.File]::Open($inputPath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
        $inputStreams.Add($inputPath, $stream)
        Require ((StreamSha $stream) -ceq $entry.Value) ('Pinned input differs: ' + $inputPath)
        CheckControllerHeartbeat
    }
    Require ($inputStreams.ContainsKey($ownPath) -and $inputStreams.ContainsKey($sourcePath)) 'Host and original helper must both be pinned inputs'
    Require ((StreamSha $inputStreams[$sourcePath]) -ceq $helperSha) 'HiddenDesktopProcess differs from its reviewed immutable source'
    $inputPinsComplete = $true
    Require ((StreamSha $packetStream) -ceq $packetSha) 'Immutable packet changed before compilation'
    Add-Type -Path $sourcePath -ErrorAction Stop
    CheckGuardianReady
    Require ($hostClock.Elapsed.TotalSeconds -lt $guardianWall) 'Host preparation exceeded the guardian wall budget'
    CheckPinnedInputs

    $childEnvironment = @{}
    foreach ($entry in [Environment]::GetEnvironmentVariables().GetEnumerator()) {
        $childEnvironment[[string]$entry.Key] = [string]$entry.Value
    }
    # The helper merges host variables again. Null overrides remove entries;
    # merely deleting a key from this copy would silently inherit it again.
    foreach ($name in @('BYZ_SELFTEST_GRAPHICS', 'BYZ_SELFTEST_RUN', 'BYZ_SELFTEST_DESKTOP', 'PYTHONPATH', 'PYTHONHOME')) {
        $childEnvironment[$name] = $null
    }
    $childClock = [Diagnostics.Stopwatch]::StartNew()
    $child = [HiddenDesktopProcess]::Start($exePath, $argumentLine, $cwdPath, $childEnvironment,
        [ulong]$jobBytes, [ulong]$physicalFloor, [ulong]$commitFloor)
    $childPid = $child.Pid
    $actualCap = $child.JobMemoryLimitBytes
    Require ($childPid -gt 0 -and $actualCap -eq [ulong]$jobBytes) 'Native child identity or configured Job cap differs'
    Publish 'HOST_STARTED.json' ([ordered]@{schema = 'lord_r43_ps_host_started/1'; child_pid = $childPid;
        packet_sha256 = $packetSha; job_bytes = $actualCap; actual_job_cap_bytes = $actualCap; job_cap_evidence = 'Successful helper SetInformationJobObject plus configured property; not independent OS limit readback';
        physical_floor_bytes = $physicalFloor; commit_floor_bytes = $commitFloor; child_wall_seconds = $childWall;
        guardian_wall_seconds = $guardianWall; WatchdogReason = $child.WatchdogReason}) $true
    $startPublished = $true
    while ($true) {
        $watchdogReason = $child.WatchdogReason
        $peakJob = $child.PeakJobMemoryBytes()
        $peakWorkingSet = $child.PeakWorkingSetBytes()
        $exitProven = $child.WaitForExit([uint]0)
        Publish 'HOST_HEARTBEAT.json' ([ordered]@{schema = 'lord_r43_ps_host_heartbeat/1'; child_pid = $childPid;
            job_bytes = $actualCap; actual_job_cap_bytes = $actualCap;
            peak_job_commit_bytes = $peakJob; peak_working_set_bytes = $peakWorkingSet; child_seconds = $childClock.Elapsed.TotalSeconds;
            WatchdogReason = $watchdogReason; exit_proven = $exitProven})
        # Preserve actual positive Job evidence before any cancellation request;
        # a hard guardian stop cannot publish a final HOST_RESULT afterward.
        Require ($peakJob -gt 0 -and $peakWorkingSet -gt 0) 'OS peak memory query was zero/unknown'
        Require ($peakJob -le $actualCap) 'OS peak Job commit exceeded the configured cap'
        CheckControllerHeartbeat
        Require ($childClock.Elapsed.TotalSeconds -lt $childWall) 'Owned child exceeded its finite wall time'
        Require ($hostClock.Elapsed.TotalSeconds -lt $guardianWall) 'Host exceeded its total guardian wall time'
        Require ([string]::IsNullOrEmpty($watchdogReason)) ('Native memory watchdog stopped the owned Job: ' + $watchdogReason)
        if ($exitProven) { break }
        Start-Sleep -Milliseconds 200
    }
}
catch {
    $failure = $_.Exception.ToString()
}
finally {
    if ($null -ne $child) {
        try {
            if (-not $exitProven) {
                try { $child.Kill() } catch { $cleanupFailures.Add('Kill: ' + $_.Exception.Message) }
                # Kill ignores its native return values; independently prove exit.
                $exitProven = $child.WaitForExit([uint]3000)
            }
            if ($exitProven) {
                $childExit = $child.ExitCode
                if ($childExit -eq [uint]::MaxValue) { $cleanupFailures.Add('Exit code query failed') }
            }
            else { $cleanupFailures.Add('Owned child exit was not proven') }
            $watchdogReason = $child.WatchdogReason
            $peakJob = $child.PeakJobMemoryBytes()
            $peakWorkingSet = $child.PeakWorkingSetBytes()
            if ($peakJob -eq 0 -or $peakWorkingSet -eq 0) { $cleanupFailures.Add('OS peak memory query was zero/unknown') }
            if ($null -ne $actualCap -and $peakJob -gt $actualCap) { $cleanupFailures.Add('OS peak Job commit exceeded the configured cap') }
        }
        catch { $cleanupFailures.Add('Exit/accounting: ' + $_.Exception.Message) }
        finally {
            try { $child.Dispose(); $disposed = $true } catch { $cleanupFailures.Add('Dispose: ' + $_.Exception.Message) }
        }
    }
    if ($null -ne $childClock) { $childSeconds = $childClock.Elapsed.TotalSeconds }
    if ($null -ne $request -and $null -ne $packetStream) {
        try {
            $packetUnchanged = (StreamSha $packetStream) -ceq $packetSha
            Require $packetUnchanged 'Immutable packet changed at final bookend'
            CheckPinnedInputs
            $inputsUnchanged = $true
        }
        catch { $cleanupFailures.Add('Input bookend: ' + $_.Exception.Message) }
    }
    foreach ($stream in $inputStreams.Values) {
        try { $stream.Dispose() } catch { $cleanupFailures.Add('Input handle close: ' + $_.Exception.Message) }
    }
    if ($null -ne $packetStream) {
        try { $packetStream.Dispose() } catch { $cleanupFailures.Add('Packet handle close: ' + $_.Exception.Message) }
    }
}

$passed = $null -eq $failure -and $cleanupFailures.Count -eq 0 -and $startPublished -and $exitProven -and
    $disposed -and $childExit -eq 0 -and [string]::IsNullOrEmpty($watchdogReason) -and $packetUnchanged -and $inputsUnchanged
if ($null -ne $outPath -and $null -ne $nonce -and $null -ne $request -and [IO.Directory]::Exists($outPath)) {
    Publish 'HOST_RESULT.json' ([ordered]@{schema = 'lord_r43_ps_host_result/1'; status = $(if ($passed) { 'PASS' } else { 'FAILED' });
        child_pid = $childPid; job_bytes = $actualCap; actual_job_cap_bytes = $actualCap; job_cap_evidence = 'Configured helper property; no independent OS limit readback';
        packet_sha256 = $packetSha; packet_unchanged = $packetUnchanged; inputs_unchanged = $inputsUnchanged;
        exit_proven = $exitProven; exit_code = $childExit; disposed = $disposed; WatchdogReason = $watchdogReason;
        peak_job_commit_bytes = $peakJob; peak_working_set_bytes = $peakWorkingSet; child_seconds = $childSeconds;
        host_seconds = $hostClock.Elapsed.TotalSeconds; failure = $failure; cleanup_failures = @($cleanupFailures);
        real_mode = (-not $request.fixture); real_admission = ($passed -and -not $request.fixture);
        scope = $(if ($request.fixture) { 'Finite fixture only; does not qualify real R43 work' } else { 'Owned R43 headless CPU child only; no art/visual acceptance' })}) $true
}
if (-not $passed) { throw [InvalidOperationException]::new('R43 PowerShell host did not qualify; inspect its owned HOST_RESULT.json or outer guardian receipt') }
