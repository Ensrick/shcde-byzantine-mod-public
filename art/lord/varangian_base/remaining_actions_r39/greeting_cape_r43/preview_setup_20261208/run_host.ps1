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
$manifestStream = $null
$manifestPath = $null
$manifestSha = $null
$manifestUnchanged = $false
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
$allowlistedStaleFixture = $false
$staleFixturePaused = $false
$admissionTicket = $null
$admissionGrant = $null
$hostProcess = $null
$hostWorkingSet = $null
$hostPeakWorkingSet = $null
$jobWorkingSet = $null
$sampledJobPeakWorkingSet = [ulong]0
$jobWorkingSetScope = 'Unchanged helper best-effort lower-bound/partial sum of accessible Job/descendant process working sets; shared pages may repeat. Not a complete Job census, unique physical usage, physical cap, or budget proof.'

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

function ValidateAllowedRequest(
    [Collections.IDictionary]$Request,
    [Collections.IDictionary]$Manifest,
    [string]$HostPath,
    [string]$RepoPath,
    [string]$PwshPath
) {
    # Pure command/role validation: the caller separately retains and hashes the
    # supporting manifest and every input. This function never starts a process,
    # compiles C#, reads assets, or writes files; AST contract tests can extract it.
    Require ($Request -is [Collections.IDictionary] -and $Manifest -is [Collections.IDictionary]) 'Request and supporting manifest must be objects'
    Require ($Request.fixture -is [bool]) 'Fixture selector must be boolean'
    Require ($Request.nonce -is [string] -and $Request.nonce -cmatch '\A[A-Za-z0-9_.-]{16,128}\z') 'Allowlisted command nonce differs'
    Require ($Request.Contains('manifest_path') -and $Request.Contains('manifest_sha256') -and $Request.Contains('fixture_case')) 'Supporting manifest identity and fixture case are required'
    $null = AbsolutePath $Request.manifest_path 'Supporting manifest'
    Require ($Request.manifest_sha256 -is [string] -and $Request.manifest_sha256 -cmatch '\A[0-9a-f]{64}\z') 'Supporting manifest SHA256 is invalid'
    $hostAbsolute = AbsolutePath $HostPath 'Actual host source'
    $repoAbsolute = AbsolutePath $RepoPath 'Actual repository'
    $actualPwsh = AbsolutePath $PwshPath 'Actual PowerShell executable'
    $own = [IO.Path]::GetDirectoryName($hostAbsolute)
    Require ([IO.Path]::GetFileName($hostAbsolute) -ceq 'run_host.ps1') 'Exact host source filename required'
    $fields = @('schema', 'input_files', 'python_path', 'pwsh_path', 'output_root', 'scope_process_minimum')
    if (-not $Request.fixture) { $fields += @('freeze_path', 'freeze_sha256') }
    $allowed = $fields + @('scope_evidence', 'review_output', 'preserved_appearance', 'stage', 'rendering_authorized_by_this_packet')
    foreach ($field in $fields) { Require ($Manifest.Contains($field)) ('Supporting manifest field missing: ' + $field) }
    foreach ($key in $Manifest.Keys) { Require ($key -is [string] -and $key -cin $allowed) ('Unexpected supporting manifest field: ' + $key) }
    $expectedSchema = if ($Request.fixture) { 'lord_r43_tiny_fixture_launch/1' } else { 'lord_r43_cpu_cloth_9gib_launch/1' }
    Require ($Manifest.schema -is [string] -and $Manifest.schema -ceq $expectedSchema) 'Supporting manifest role differs'
    Require (($Manifest.scope_process_minimum -is [long] -or $Manifest.scope_process_minimum -is [int]) -and
        $Manifest.scope_process_minimum -ge 341) 'Supporting manifest requires the unchanged341-process visibility floor'
    if ($Manifest.Contains('rendering_authorized_by_this_packet')) {
        Require ($Manifest.rendering_authorized_by_this_packet -is [bool] -and -not $Manifest.rendering_authorized_by_this_packet) 'This manifest cannot authorize rendering'
    }
    if ($Manifest.Contains('stage')) {
        $expectedStage = if ($Request.fixture) { 'tiny lifecycle fixture only' } else { 'CPU cloth solve only' }
        Require ($Manifest.stage -is [string] -and $Manifest.stage -ceq $expectedStage) 'Supporting manifest has no audit/render role'
    }
    $root = AbsolutePath $Manifest.output_root 'Manifest output root'
    $out = AbsolutePath $Request.out 'Request output'
    $prefix = $root.TrimEnd([char]92, [char]47) + [IO.Path]::DirectorySeparatorChar
    Require ($out.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) -and
        -not [StringComparer]::OrdinalIgnoreCase.Equals($out, $root)) 'Request output must be a strict child of the manifest output root'
    Require ($Manifest.input_files -is [Collections.IDictionary] -and $Manifest.input_files.Count -ge 2 -and
        $Manifest.input_files.Count -le 256 -and $Request.inputs -is [Collections.IDictionary]) 'Supporting manifest requires a finite input map'
    $manifestInputs = [Collections.Generic.Dictionary[string, string]]::new([StringComparer]::OrdinalIgnoreCase)
    $requestInputs = [Collections.Generic.Dictionary[string, string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($pair in @(@{source = $Manifest.input_files; target = $manifestInputs}, @{source = $Request.inputs; target = $requestInputs})) {
        foreach ($entry in $pair.source.GetEnumerator()) {
            $path = AbsolutePath $entry.Key 'Exact mapped input'
            Require ([StringComparer]::OrdinalIgnoreCase.Equals($path, [string]$entry.Key)) 'Mapped input path must already be normalized'
            Require ($entry.Value -is [string] -and $entry.Value -cmatch '\A[0-9a-f]{64}\z') 'Mapped input SHA256 is invalid'
            Require (-not $pair.target.ContainsKey($path)) 'Aliased mapped input path'
            $pair.target.Add($path, $entry.Value)
        }
    }
    Require ($manifestInputs.Count -eq $requestInputs.Count) 'Request inputs differ from supporting manifest inputs'
    foreach ($entry in $manifestInputs.GetEnumerator()) {
        Require ($requestInputs.ContainsKey($entry.Key) -and $requestInputs[$entry.Key] -ceq $entry.Value) 'Request input membership or SHA differs from supporting manifest'
    }
    $python = AbsolutePath $Manifest.python_path 'Manifest Python'
    $pwsh = AbsolutePath $Manifest.pwsh_path 'Manifest PowerShell'
    Require ([IO.Path]::GetFileName($python) -ieq 'python.exe') 'Only the manifest SHA-bound python.exe is permitted'
    Require ([IO.Path]::GetFileName($pwsh) -ieq 'pwsh.exe' -and
        [StringComparer]::OrdinalIgnoreCase.Equals($pwsh, $actualPwsh)) 'Actual PowerShell executable differs from its manifest identity'
    Require ($manifestInputs.ContainsKey($python) -and $manifestInputs.ContainsKey($pwsh)) 'Both actual executables require exact input SHA pins'
    if ($Request.Contains('pwsh_path')) {
        Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $Request.pwsh_path 'Request PowerShell'), $pwsh)) 'Request PowerShell identity differs'
    }
    $hidden = [IO.Path]::Combine($repoAbsolute, 'tools', 'selftest', 'HiddenDesktopProcess.cs')
    $probe = [IO.Path]::Combine($repoAbsolute, 'runtime', 'cataphract-export-speed-20261029', 'system_probe.py')
    Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $Request.hidden_desktop_source 'Requested helper'), $hidden)) 'Requested helper is not the exact original repository helper'
    Require ($manifestInputs.ContainsKey($hidden) -and $manifestInputs[$hidden] -ceq '62bac34b9e02f14ce3c706d88d02698a53b064e7a92898eb3c58ebe6f1e88408') 'Original helper SHA pin differs'
    Require ($manifestInputs.ContainsKey($probe) -and $manifestInputs[$probe] -ceq 'e230b8129d2e7c9284bfd61ff98996888238aaa7f6a01cda46f9939b0af97098') 'Original host MemoryProbe SHA pin differs'
    foreach ($name in @('envelope.py', 'run_host.ps1', 'tiny_fixture.py')) {
        Require ($manifestInputs.ContainsKey([IO.Path]::Combine($own, $name))) ('Required owned source SHA pin missing: ' + $name)
    }
    Require ($Request.command -is [Collections.IDictionary] -and $Request.command.arguments -is [array]) 'Exact command object and argument array required'
    Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $Request.command.exe 'Requested executable'), $python)) 'Requested executable differs from SHA-bound manifest Python'
    Require ([StringComparer]::OrdinalIgnoreCase.Equals((AbsolutePath $Request.command.cwd 'Requested working directory'), $repoAbsolute)) 'Requested working directory differs from the exact repository'
    if ($Request.fixture) {
        Require ($Request.fixture_case -is [string] -and $Request.fixture_case -cin @('natural', 'cancel', 'stale')) 'Only the three exact tiny lifecycle fixture cases are permitted'
        $expectedArgs = @('-I', '-B', [IO.Path]::Combine($own, 'tiny_fixture.py'), '--out',
            [IO.Path]::Combine($out, 'fixture'), '--nonce', $Request.nonce, '--case', $Request.fixture_case)
    }
    else {
        Require ($null -eq $Request.fixture_case) 'Real cloth solve cannot select a fixture case'
        $freeze = AbsolutePath $Manifest.freeze_path 'Tailored freeze'
        $exactFreeze = [IO.Path]::GetFullPath('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2/FREEZE.json')
        Require ([StringComparer]::OrdinalIgnoreCase.Equals($freeze, $exactFreeze) -and
            $Manifest.freeze_sha256 -ceq '355717075d1d51616560f67a4298c6b822838e0e68c052c8dc6fd906cb977372') 'Only the exact original tailored freeze is permitted'
        $legacy = [IO.Path]::Combine([IO.Path]::GetDirectoryName($own), 'retry_quiet_capacity.py')
        $adapter = [IO.Path]::Combine($own, 'cpu_cloth_dispatch.py')
        Require ($manifestInputs.ContainsKey($freeze) -and $manifestInputs[$freeze] -ceq $Manifest.freeze_sha256) 'Tailored freeze input SHA pin differs'
        Require ($manifestInputs.ContainsKey($legacy) -and $manifestInputs[$legacy] -ceq '1798fec6de14c89cdb1057d5c39a45048c97f3c1aac0cbebe7cac8f887c6cd30') 'Unchanged quiet-capacity source SHA pin differs'
        Require ($manifestInputs.ContainsKey($adapter) -and $manifestInputs[$adapter] -ceq '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6') 'Separate CPU-cloth9GiB adapter SHA pin differs'
        $expectedArgs = @('-I', '-B', $adapter, '--freeze', $freeze, '--stage', 'solve',
            '--resource-grant', ('R43_ENVELOPE_' + $Request.nonce))
    }
    Require ($Request.command.arguments.Count -eq $expectedArgs.Count) 'Command argument count differs from the exact allowed role'
    for ($index = 0; $index -lt $expectedArgs.Count; $index++) {
        Require ($Request.command.arguments[$index] -is [string] -and
            [string]::Equals($Request.command.arguments[$index], $expectedArgs[$index], [StringComparison]::Ordinal)) 'Command arguments differ from the exact allowed role'
    }
    return $true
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
    # Dynamic atomic publications can briefly disappear or remain share-locked
    # between Exists and Open. One absolute budget covers every retry; static
    # packet/manifest/source opens do not use this function.
    $retryClock = [Diagnostics.Stopwatch]::StartNew()
    $lastReadError = $null
    while ($true) {
        if ($null -ne $lastReadError -and $retryClock.Elapsed.TotalMilliseconds -ge 250) { throw $lastReadError }
        $stream = $null
        $retryDelay = 0
        try {
            $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read,
                [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete)
            Require ($stream.Length -gt 0 -and $stream.Length -le 16384) 'Handshake record must be nonempty and at most16KiB'
            $reader = [IO.StreamReader]::new($stream, [Text.UTF8Encoding]::new($false, $true), $true, 4096, $true)
            try { $raw = $reader.ReadToEnd() } finally { $reader.Dispose() }
            Require ($raw.Length -le 16384) 'Handshake record grew beyond16KiB'
            $row = ConvertFrom-Json -InputObject $raw -AsHashtable -Depth 8
            Require ($row -is [Collections.IDictionary]) 'Handshake record must be an object'
            Require ($retryClock.Elapsed.TotalMilliseconds -le 250) 'Dynamic JSON read exceeded250ms'
            return $row
        }
        catch {
            $cause = $_.Exception
            while ($null -ne $cause.InnerException) { $cause = $cause.InnerException }
            $nativeCode = $cause.HResult -band 0xFFFF
            $remaining = 250 - $retryClock.Elapsed.TotalMilliseconds
            if ($nativeCode -notin @(2, 32, 33) -or $remaining -le 0) { throw }
            $lastReadError = $_
            $retryDelay = [int][Math]::Min(10, [Math]::Ceiling($remaining))
        }
        finally {
            if ($null -ne $stream) { $stream.Dispose() }
        }
        [Threading.Thread]::Sleep($retryDelay)
    }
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

function ValidateAdmissionGrant(
    [Collections.IDictionary]$Grant, [string]$Ticket, [string]$PacketSha,
    [string]$ExpectedNonce, [long]$MinimumProcessCount, [long]$NowMilliseconds
) {
    $fields = @('nonce', 'utc_ms', 'ticket', 'packet_sha256', 'eligible', 'sample', 'census')
    Require ($Grant.Count -eq $fields.Count) 'Fresh admission grant fields differ'
    foreach ($field in $fields) { Require ($Grant.Contains($field)) ('Fresh admission grant field missing: ' + $field) }
    Require ($Grant.nonce -is [string] -and $Grant.ticket -is [string] -and $Grant.packet_sha256 -is [string] -and
        $Grant.nonce -ceq $ExpectedNonce -and $Grant.ticket -ceq $Ticket -and
        $Grant.packet_sha256 -ceq $PacketSha -and $Grant.eligible -is [bool] -and $Grant.eligible) 'Fresh admission identity or decision differs'
    $stamp = IntegerValue $Grant.utc_ms 'Fresh admission utc_ms'
    $age = $NowMilliseconds - $stamp
    Require ($age -ge 0 -and $age -le 1000) 'Fresh admission grant is stale or from the future'
    Require ($MinimumProcessCount -ge 341 -and $Grant.sample -is [Collections.IDictionary] -and
        $Grant.census -is [Collections.IDictionary]) 'Fresh admission scope is missing'
    $sample = $Grant.sample
    $census = $Grant.census
    Require ($sample.schema -is [string] -and $sample.schema -ceq 'cat-native-memory-probe/1') 'Fresh admission sample schema differs'
    foreach ($name in @('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit', 'scopeProcessCount')) {
        Require ($sample.Contains($name)) ('Fresh admission counter missing: ' + $name)
        $counter = IntegerValue $sample[$name] ('Fresh admission ' + $name)
        Require ($counter -ge 0) 'Fresh admission counter is negative'
    }
    Require ($sample.availablePhysical -ge 9GB -and $sample.processAvailableCommit -ge 16GB -and
        $sample.systemAvailableCommit -ge 16GB) 'Fresh9GiB physical/both16GiB commit admission refused'
    Require ($sample.querySeconds -is [double] -or $sample.querySeconds -is [float] -or
        $sample.querySeconds -is [long] -or $sample.querySeconds -is [int]) 'Fresh admission query time is unknown'
    $query = [double]$sample.querySeconds
    Require (-not [double]::IsNaN($query) -and -not [double]::IsInfinity($query) -and
        $query -ge 0 -and $query -le 0.5) 'Fresh admission memory query was slow or invalid'
    Require ($sample.monotonicSeconds -is [double] -or $sample.monotonicSeconds -is [float] -or
        $sample.monotonicSeconds -is [long] -or $sample.monotonicSeconds -is [int]) 'Fresh admission sample clock is not a numeric scalar'
    $observed = [double]$sample.monotonicSeconds
    Require (-not [double]::IsNaN($observed) -and -not [double]::IsInfinity($observed) -and
        $observed -ge 0) 'Fresh admission sample clock is invalid'
    $count = IntegerValue $census.count 'Fresh admission census count'
    Require ($census.blenders -is [array] -and $census.blenders.Count -eq 0 -and
        $count -ge $MinimumProcessCount -and $sample.scopeProcessCount -ge $MinimumProcessCount -and
        [Math]::Abs($count - $sample.scopeProcessCount) -le [Math]::Max(8, [Math]::Floor($sample.scopeProcessCount / 20.0))) 'Fresh full-host zero-Blender visibility is unproved'
    return $true
}

function MeasureWorkingSets([bool]$SampleChild = $true) {
    Require ($null -ne $hostProcess) 'Current PS process measurement is unavailable'
    $hostProcess.Refresh()
    $script:hostWorkingSet = [long]$hostProcess.WorkingSet64
    $script:hostPeakWorkingSet = [Math]::Max([long]$hostPeakWorkingSet, [long]$hostProcess.PeakWorkingSet64)
    Require ($hostWorkingSet -gt 0 -and $hostPeakWorkingSet -gt 0) 'Current PS working-set measurement is unknown'
    if ($SampleChild -and $null -ne $child) {
        # This unchanged helper silently skips inaccessible process queries.
        # Its sum is therefore partial, not a physical cap or a budget proof.
        $script:jobWorkingSet = [ulong]$child.JobWorkingSetBytes()
        $script:sampledJobPeakWorkingSet = [Math]::Max([ulong]$sampledJobPeakWorkingSet, [ulong]$jobWorkingSet)
    }
}

function Publish([string]$Name, [Collections.IDictionary]$Record, [bool]$Once = $false) {
    $ioClock = [Diagnostics.Stopwatch]::StartNew()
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
        while ($true) {
            Require ($ioClock.Elapsed.TotalMilliseconds -lt 250) 'JSON publication exceeded250ms'
            try {
                if (-not $Once -and [IO.File]::Exists($target)) {
                    # File.Move(overwrite) uses MoveFileEx, which rejects some
                    # open destinations despite SHARE_DELETE. Keep first/once
                    # publication distinct from existing-target replacement.
                    [IO.File]::Replace($temporary, $target, [System.Management.Automation.Language.NullString]::Value)
                }
                else { [IO.File]::Move($temporary, $target, $false) }
                Require ($ioClock.Elapsed.TotalMilliseconds -le 250) 'JSON publication exceeded250ms'
                break
            }
            catch {
                $nativeError = $_.Exception
                while ($null -ne $nativeError.InnerException) { $nativeError = $nativeError.InnerException }
                $code = $nativeError.HResult -band 0xffff
                $remaining = 250 - $ioClock.Elapsed.TotalMilliseconds
                if ($code -notin @(32, 33) -or $remaining -le 0) { throw }
                Start-Sleep -Milliseconds ([int][Math]::Min(10, $remaining))
            }
        }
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
    Require ($null -ne $manifestStream -and (StreamSha $manifestStream) -ceq $manifestSha) 'Supporting manifest changed'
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
    # A direct PS invocation must independently bind the supporting manifest and
    # exact allowed command. The request cannot authorize its own executable,
    # argv, working directory, source roles, output root, or fixture selector.
    $manifestPath = AbsolutePath $request.manifest_path 'Supporting manifest'
    Require ($request.manifest_sha256 -is [string] -and $request.manifest_sha256 -cmatch '\A[0-9a-f]{64}\z') 'Supporting manifest SHA256 is invalid'
    $manifestStream = [IO.File]::Open($manifestPath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    Require ($manifestStream.Length -gt 0 -and $manifestStream.Length -le 2MB) 'Supporting manifest must be nonempty and at most2MiB'
    $manifestSha = StreamSha $manifestStream
    Require ($manifestSha -ceq $request.manifest_sha256) 'Supporting manifest SHA256 differs from the requested frozen manifest'
    $manifestStream.Position = 0
    $reader = [IO.StreamReader]::new($manifestStream, [Text.UTF8Encoding]::new($false, $true), $true, 4096, $true)
    try { $manifestRaw = $reader.ReadToEnd() } finally { $reader.Dispose() }
    $supportingManifest = ConvertFrom-Json -InputObject $manifestRaw -AsHashtable -Depth 12
    $repoPath = [IO.Path]::GetDirectoryName([IO.Path]::GetDirectoryName([IO.Path]::GetDirectoryName($expectedSource)))
    $hostProcess = [Diagnostics.Process]::GetCurrentProcess()
    $actualPwshPath = $hostProcess.MainModule.FileName
    $null = ValidateAllowedRequest $request $supportingManifest $ownPath $repoPath $actualPwshPath
    $allowlistedStaleFixture = $request.fixture -and $request.fixture_case -ceq 'stale'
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
    Require ((StreamSha $manifestStream) -ceq $manifestSha) 'Supporting manifest changed before compilation'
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
    MeasureWorkingSets $false
    if (-not $request.fixture) {
        # Compilation and ALL source/input hashes are complete. This one-use
        # ticket requests a new observation of the host that already contains PS.
        # After accepting the grant, do not read/hash any asset before Start.
        $admissionTicket = [Guid]::NewGuid().ToString('N')
        Publish 'HOST_ADMISSION_REQUEST.json' ([ordered]@{ticket = $admissionTicket; packet_sha256 = $packetSha;
            physical_admission_bytes = 9GB; process_commit_admission_bytes = 16GB; system_commit_admission_bytes = 16GB;
            scope_process_minimum = $supportingManifest.scope_process_minimum}) $true
        $admissionClock = [Diagnostics.Stopwatch]::StartNew()
        while ($true) {
            CheckControllerHeartbeat
            Require ($admissionClock.Elapsed.TotalSeconds -lt 5) 'Fresh real-work admission grant did not arrive within5seconds'
            $grant = ReadSmallJson ([IO.Path]::Combine($outPath, 'HOST_ADMISSION_READY.json')) $true
            if ($null -ne $grant) {
                $null = ValidateAdmissionGrant $grant $admissionTicket $packetSha $nonce $supportingManifest.scope_process_minimum (UtcMilliseconds)
                $admissionGrant = $grant
                break
            }
            Start-Sleep -Milliseconds 50
        }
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
        guardian_wall_seconds = $guardianWall; fresh_admission_ticket = $admissionTicket;
        ps_host_working_set_bytes = $hostWorkingSet; ps_host_peak_working_set_bytes = $hostPeakWorkingSet;
        WatchdogReason = $child.WatchdogReason}) $true
    $startPublished = $true
    while ($true) {
        $watchdogReason = $child.WatchdogReason
        $peakJob = $child.PeakJobMemoryBytes()
        $peakWorkingSet = $child.PeakWorkingSetBytes()
        MeasureWorkingSets
        $exitProven = $child.WaitForExit([uint]0)
        Publish 'HOST_HEARTBEAT.json' ([ordered]@{schema = 'lord_r43_ps_host_heartbeat/1'; child_pid = $childPid;
            job_bytes = $actualCap; actual_job_cap_bytes = $actualCap;
            peak_job_commit_bytes = $peakJob; peak_working_set_bytes = $peakWorkingSet; child_seconds = $childClock.Elapsed.TotalSeconds;
            ps_host_working_set_bytes = $hostWorkingSet; ps_host_peak_working_set_bytes = $hostPeakWorkingSet;
            job_working_set_sample_bytes_best_effort = $jobWorkingSet;
            sampled_peak_job_working_set_bytes_best_effort = $sampledJobPeakWorkingSet; job_working_set_scope = $jobWorkingSetScope;
            WatchdogReason = $watchdogReason; exit_proven = $exitProven})
        # Preserve actual positive Job evidence before any cancellation request;
        # a hard guardian stop cannot publish a final HOST_RESULT afterward.
        Require ($peakJob -gt 0 -and $peakWorkingSet -gt 0) 'OS peak memory query was zero/unknown'
        Require ($peakJob -le $actualCap) 'OS peak Job commit exceeded the configured cap'
        if ($allowlistedStaleFixture -and -not $staleFixturePaused) {
            # Deliberately stop only this exact allowlisted fixture's heartbeat,
            # after a positive retained measurement. The independent guardian
            # must stop its original PS handle and the kill-on-close child Job.
            # This sleep uses no CPU and never applies to a real R43 workload.
            $staleFixturePaused = $true
            [Threading.Thread]::Sleep(30000)
        }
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
            MeasureWorkingSets $false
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
    if ($null -ne $manifestStream) {
        try {
            $manifestUnchanged = (StreamSha $manifestStream) -ceq $manifestSha
            Require $manifestUnchanged 'Supporting manifest changed at final bookend'
        }
        catch { $cleanupFailures.Add('Manifest bookend: ' + $_.Exception.Message) }
        finally {
            try { $manifestStream.Dispose() } catch { $cleanupFailures.Add('Manifest handle close: ' + $_.Exception.Message) }
        }
    }
    foreach ($stream in $inputStreams.Values) {
        try { $stream.Dispose() } catch { $cleanupFailures.Add('Input handle close: ' + $_.Exception.Message) }
    }
    if ($null -ne $packetStream) {
        try { $packetStream.Dispose() } catch { $cleanupFailures.Add('Packet handle close: ' + $_.Exception.Message) }
    }
    if ($null -ne $hostProcess) {
        try { MeasureWorkingSets $false } catch { $cleanupFailures.Add('PS working-set measurement: ' + $_.Exception.Message) }
        finally {
            try { $hostProcess.Dispose() } catch { $cleanupFailures.Add('PS process handle close: ' + $_.Exception.Message) }
        }
    }
}

$passed = $null -eq $failure -and $cleanupFailures.Count -eq 0 -and $startPublished -and $exitProven -and
    $disposed -and $childExit -eq 0 -and [string]::IsNullOrEmpty($watchdogReason) -and $packetUnchanged -and $inputsUnchanged -and $manifestUnchanged
if ($null -ne $outPath -and $null -ne $nonce -and $null -ne $request -and [IO.Directory]::Exists($outPath)) {
    Publish 'HOST_RESULT.json' ([ordered]@{schema = 'lord_r43_ps_host_result/1'; status = $(if ($passed) { 'PASS' } else { 'FAILED' });
        child_pid = $childPid; job_bytes = $actualCap; actual_job_cap_bytes = $actualCap; job_cap_evidence = 'Configured helper property; no independent OS limit readback';
        packet_sha256 = $packetSha; packet_unchanged = $packetUnchanged; inputs_unchanged = $inputsUnchanged;
        manifest_path = $manifestPath; manifest_sha256 = $manifestSha; manifest_unchanged = $manifestUnchanged;
        exit_proven = $exitProven; exit_code = $childExit; disposed = $disposed; WatchdogReason = $watchdogReason;
        peak_job_commit_bytes = $peakJob; peak_working_set_bytes = $peakWorkingSet; child_seconds = $childSeconds;
        ps_host_working_set_bytes = $hostWorkingSet; ps_host_peak_working_set_bytes = $hostPeakWorkingSet;
        job_working_set_last_sample_bytes_best_effort = $jobWorkingSet;
        sampled_peak_job_working_set_bytes_best_effort = $sampledJobPeakWorkingSet; job_working_set_scope = $jobWorkingSetScope;
        fresh_admission_ticket = $admissionTicket; fresh_admission_grant = $admissionGrant;
        host_seconds = $hostClock.Elapsed.TotalSeconds; failure = $failure; cleanup_failures = @($cleanupFailures);
        real_mode = (-not $request.fixture); real_admission = ($passed -and -not $request.fixture);
        scope = $(if ($request.fixture) { 'Finite fixture only; does not qualify real R43 work' } else { 'Owned R43 headless CPU child only; no art/visual acceptance' })}) $true
}
if (-not $passed) { throw [InvalidOperationException]::new('R43 PowerShell host did not qualify; inspect its owned HOST_RESULT.json or outer guardian receipt') }
