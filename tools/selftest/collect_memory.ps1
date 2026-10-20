# External observation only. Root starts the unchanged tools/selftest/run_headless.ps1.
# This collector never starts, suspends, terminates, or modifies the game/runner.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$EvidenceRoot,
    [Parameter(Mandatory=$true)][ValidateSet('before','after')][string]$Phase,
    [Parameter(Mandatory=$true)][ValidateRange(1,3)][int]$Ordinal,
    [string]$Repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..')),
    [string]$GamePath = 'C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition',
    [ValidateRange(300,3600)][int]$MaxWaitSeconds = 1800,
    [ValidateSet('batch','G0')][string]$Mode = 'batch',
    [string]$ExpectedSeSHA256 = '577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175',
    [string]$HarnessPath = '',
    [string]$ExpectedHarnessSHA256 = ''
)
$ErrorActionPreference = 'Stop'
$legacySe2142 = '577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175'
$started = [DateTime]::UtcNow
$deadline = $started.AddSeconds($MaxWaitSeconds)
$out = Join-Path $EvidenceRoot 'measurement'
if (Test-Path -LiteralPath $out) { throw 'Fresh measurement output required' }
[void][IO.Directory]::CreateDirectory($out)
function Write-Json($path,$value) {
    [IO.File]::WriteAllText($path,($value | ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
}
function Read-SharedText($path,[switch]$CompleteLinesOnly) {
    $stream=[IO.FileStream]::new($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
    try {
        $length=$stream.Length
        if($length -gt 4MB){throw "Oversized shared snapshot: $path"}
        # Read only the opening length: an appending publisher cannot make this read unbounded.
        $bytes=[byte[]]::new([int]$length);$offset=0
        while($offset -lt $bytes.Length){
            $read=$stream.Read($bytes,$offset,($bytes.Length-$offset))
            if($read -eq 0){throw [IO.EndOfStreamException]::new('Shared snapshot was truncated during read')}
            $offset+=$read
        }
        if($stream.Length -gt 4MB){throw "Oversized shared snapshot: $path"}
        $count=$bytes.Length
        if($CompleteLinesOnly){
            # Trim unfinished UTF-8 bytes before decoding the newline-complete JSONL prefix.
            while($count -gt 0 -and $bytes[$count-1] -ne 10){$count--}
        }
        [Text.UTF8Encoding]::new($false,$true).GetString($bytes,0,$count)
    } finally { $stream.Dispose() }
}
function Read-Json($path,[switch]$AllowTransient) {
    try { $text=Read-SharedText $path }
    catch {
        $cause=$_.Exception.GetBaseException()
        if($cause -is [IO.FileNotFoundException] -or $cause -is [IO.DirectoryNotFoundException]){return $null}
        if($AllowTransient -and ($cause -is [IO.EndOfStreamException] -or $cause -is [Text.DecoderFallbackException])){return $null}
        throw
    }
    try {
        if([string]::IsNullOrWhiteSpace($text)){throw 'Empty JSON snapshot'}
        ConvertFrom-Json -InputObject $text -ErrorAction Stop
    } catch { if($AllowTransient){return $null};throw }
}
function Read-SharedResultLines($path) {
    $text=Read-SharedText $path -CompleteLinesOnly
    # Only newline-complete records are observable; a trailing writer fragment is reread next poll.
    $lastNewline=$text.LastIndexOf("`n")
    if($lastNewline -ge 0){$text.Substring(0,$lastNewline).Split([char]"`n")}
}
function ConvertTo-UtcDate($value) {
    if ($value -is [DateTimeOffset]) { return $value.UtcDateTime }
    if ($value -is [DateTime]) {
        if ($value.Kind -eq [DateTimeKind]::Unspecified) { throw 'UTC/offset date kind required' }
        return $value.ToUniversalTime()
    }
    $parsed=[DateTime]::Parse([string]$value,[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::RoundtripKind)
    if ($parsed.Kind -eq [DateTimeKind]::Unspecified) { throw 'UTC/offset timestamp required' }
    return $parsed.ToUniversalTime()
}
function Pin($path) {
    $f=Get-Item -LiteralPath $path
    [ordered]@{path=$f.FullName;bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
# Pure profile/evidence helpers are extracted by the offline tests; they never start a process.
function Get-CollectorProfile([string]$mode,[string]$expectedSe,[string]$harnessPath,[string]$expectedHarness,[string]$repoPath) {
    if ($mode -notin @('batch','G0')) { throw 'Collector mode must be batch or G0' }
    $mode=if($mode -eq 'G0'){'G0'}else{'batch'}
    if ($expectedSe -cnotmatch '\A[0-9a-fA-F]{64}\z') { throw 'Expected SE SHA256 must contain exactly 64 hex characters' }
    $explicitPath = -not [string]::IsNullOrEmpty($harnessPath)
    if ($mode -eq 'G0' -and (-not $explicitPath -or [string]::IsNullOrEmpty($expectedHarness))) { throw 'G0 requires an explicit selected harness path and SHA256' }
    if ($explicitPath -and (-not [IO.Path]::IsPathFullyQualified($harnessPath) -or [string]::IsNullOrEmpty($expectedHarness))) { throw 'An explicit selected harness requires an absolute path and SHA256' }
    if (-not $explicitPath) { $harnessPath=Join-Path $repoPath 'runtime/selftest/bin/Release/net481/ByzantineSelfTest.dll' }
    if ($expectedHarness -and $expectedHarness -cnotmatch '\A[0-9a-fA-F]{64}\z') { throw 'Expected harness SHA256 must contain exactly 64 hex characters' }
    $selected=Pin ([IO.Path]::GetFullPath($harnessPath))
    if ($expectedHarness -and $selected.sha256 -cne $expectedHarness.ToLowerInvariant()) { throw 'Selected harness file hash differs from the declared profile' }
    [ordered]@{Mode=$mode;ExpectedSeSHA256=$expectedSe.ToLowerInvariant();HarnessPin=$selected;ExpectedHarnessSHA256=$selected.sha256;HarnessExpectationOrigin=$(if($expectedHarness){'explicit'}else{'legacy default file pinned at collector start'});LaunchMode=$(if($mode -eq 'G0'){'G0-private-desktop-graphics-startup'}else{'batch'})}
}
function Test-CollectorHarnessBookend($rows,$profile) {
    $selected=@($rows|Where-Object{[string]::Equals([string]$_.path,[string]$profile.HarnessPin.path,[StringComparison]::OrdinalIgnoreCase)})
    $selected.Count -eq 1 -and $selected[0].bytes -eq $profile.HarnessPin.bytes -and $selected[0].sha256 -ceq $profile.ExpectedHarnessSHA256
}
function Get-CollectorDeployedHarness([string]$gamePath,$profile) {
    $deployed=Pin ([IO.Path]::GetFullPath((Join-Path $gamePath 'BepInEx/plugins/ByzantineSelfTest/ByzantineSelfTest.dll')))
    if ($deployed.bytes -ne $profile.HarnessPin.bytes -or $deployed.sha256 -cne $profile.ExpectedHarnessSHA256) { throw 'Deployed harness file differs from the selected build identity' }
    $deployed
}
function Assert-CollectorStateProfile($state,[string]$run,$profile) {
    if (-not $state -or $state.Schema -cne 'byz-selftest-runner/1' -or $state.Scenario -cne 'S0' -or -not [IO.Path]::GetFullPath([string]$state.Run).Equals([IO.Path]::GetFullPath($run),[StringComparison]::OrdinalIgnoreCase)) { throw 'Runner state schema/path/scenario mismatch' }
    if ($state.RunId -cnotmatch '\A[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\z') { throw 'Runner run ID is invalid' }
    $graphics=$profile.Mode -eq 'G0'
    if ($state.GraphicsStartup -isnot [bool] -or $state.GraphicsStartup -ne $graphics -or $state.LaunchMode -cne $profile.LaunchMode) { throw 'Runner launch mode differs from the declared collector profile' }
    if ($state.PluginSha -cne $profile.ExpectedHarnessSHA256 -or $state.InstalledPluginSha -cne $profile.ExpectedHarnessSHA256) { throw 'Runner selected/installed harness hash differs from the declared profile' }
    $flags=if($graphics){'-screen-fullscreen 0 -nosound -silent-crashes -byz-graphics-startup'}else{'-batchmode -nosound -silent-crashes'}
    # Match only the maintained runner's complete grammar. A flag-looking quoted path is not a flag.
    $pattern='\A'+[regex]::Escape($flags)+' -byz-selftest "'+[regex]::Escape([string]$state.Run)+'" -byz-run '+[regex]::Escape([string]$state.RunId)+' -byz-scenario S0 -byz-deadline (?<deadline>[0-9]+) -byz-stall-ms (?<stall>[0-9]+) -logFile "'+[regex]::Escape((Join-Path ([string]$state.Run) 'unity.log'))+'"\z'
    $match=[regex]::Match([string]$state.LaunchArguments,$pattern)
    if (-not $match.Success -or [int64]$match.Groups['deadline'].Value -lt 60 -or [int64]$match.Groups['deadline'].Value -gt 3600 -or [int64]$match.Groups['stall'].Value -lt 20 -or [int64]$match.Groups['stall'].Value -gt 5000) { throw 'Runner launch arguments differ from the declared collector profile' }
    if ($graphics -and $state.PrivateDesktop -cnotmatch ('\AByzSelfTest-'+[regex]::Escape([string]$state.RunId)+'-[0-9a-f]{32}\z')) { throw 'G0 runner private desktop identity is invalid' }
    [string]$state.LaunchArguments
}
function Read-CollectorRuntimeHeader($row,$state,[string]$run,$profile) {
    $null=Assert-CollectorStateProfile $state $run $profile
    if ($row.schema -cne 'byz-selftest/1' -or $row.type -cne 'header' -or $row.run -cne $state.RunId) { throw 'Harness runtime header schema/run mismatch' }
    $pattern='\ARUN '+[regex]::Escape([string]$state.RunId)+' scenario S0 armed (?<utc>[0-9T:.Z-]+) \(batch mode (?<batch>True|False); deadline (?<deadline>[0-9]+) s\)\z'
    $match=[regex]::Match([string]$row.text,$pattern)
    if (-not $match.Success) { throw 'Harness runtime batch header is malformed' }
    $null=ConvertTo-UtcDate $match.Groups['utc'].Value
    $deadline=[regex]::Match([string]$state.LaunchArguments,' -byz-deadline ([0-9]+) -byz-stall-ms ').Groups[1].Value
    if ($match.Groups['deadline'].Value -cne $deadline) { throw 'Harness runtime header deadline differs from the runner' }
    $batch=$match.Groups['batch'].Value -ceq 'True'
    if ($batch -ne ($profile.Mode -eq 'batch')) { throw 'Harness runtime header batch mode differs from the declared profile' }
    $batch
}
function Assert-CollectorRunEvidence($row,$state,[string]$run,$profile,[bool]$headerSeen,[bool]$headerBatch) {
    $null=Assert-CollectorStateProfile $state $run $profile
    $graphics=$profile.Mode -eq 'G0'
    if ($row.schema -cne 'byz-selftest/1' -or $row.type -cne 'run' -or $row.run -cne $state.RunId -or -not [IO.Path]::GetFullPath([string]$row.run_dir).Equals([IO.Path]::GetFullPath($run),[StringComparison]::OrdinalIgnoreCase)) { throw 'Harness run metadata schema/path/run mismatch' }
    if (-not $headerSeen -or $headerBatch -ne (-not $graphics)) { throw 'Harness runtime batch header is missing or inconsistent' }
    if ($row.harness_sha256 -cne $profile.ExpectedHarnessSHA256) { throw 'Executing harness hash differs from the selected profile' }
    $modeProperties=@(@('mode','batch_mode','graphics_flag')|Where-Object{$null -ne $row.PSObject.Properties[$_]})
    if ($profile.Mode -eq 'batch' -and $modeProperties.Count -eq 0) { return } # Legacy default harness: actual runtime header + SHA, not invented typed fields.
    if ($modeProperties.Count -ne 3 -or $row.batch_mode -isnot [bool] -or $row.graphics_flag -isnot [bool] -or $row.batch_mode -ne (-not $graphics) -or $row.graphics_flag -ne $graphics -or $row.mode -cne $profile.LaunchMode) { throw 'Harness observed batch/graphics mode differs from the declared profile' }
    if ($graphics -and $row.private_desktop -cne $state.PrivateDesktop) { throw 'Harness private desktop differs from the runner identity' }
}
function Get-CollectorSamplePhase([string]$mode,[bool]$menuSeen,[bool]$editorSeen) {
    if ($mode -eq 'G0' -and $editorSeen) { throw 'G0 cannot contain disposable editor evidence' }
    if ($editorSeen) { return 'editor-map' }
    if ($menuSeen) { if($mode -eq 'G0'){return 'graphics-after-menu'}; return 'after-menu-before-editor-check' }
    'startup'
}
function Get-CollectorLimitations([string]$mode) {
    'Readiness event has no UTC in the original check row; last-absent/first-observed is an external poll interval, not an exact engine timestamp.'
    'Current memory is main game process only. Runner overall.txt/run-state.json supplies authoritative job committed peak and game/job working-set peaks.'
    if ($mode -eq 'G0') {
        'G0 opens no editor; later samples cover the bounded graphics-startup observation, not steady main-menu residency.'
        'G0 is windowed, muted and private-desktop. Join its separate graphics checks; this collector does not prove pixels, native Present completion, audio, input or whole-atlas readiness.'
    } else {
        'S0 enters a disposable editor map immediately after menu/census; later samples are mixed phases, never steady main-menu memory.'
        'Batchmode is a native game subset; no rendering/GPU-upload/interactive-ready or whole-atlas-ready claim.'
    }
    'No cache flushing. Runner before-state hashing itself warms installed files; first run is uncontrolled-cache, subsequent runs are warm-requested.'
}
function Get-CollectorCompletion([bool]$complete,$errorText,[bool]$stable,[string]$se,$profile,[int]$sampleCount,[bool]$menuSeen,[bool]$runWitness,[bool]$deploymentVerified,[string]$overall) {
    $seMatches=$se -and $se.ToLowerInvariant() -ceq $profile.ExpectedSeSHA256
    $dataComplete=[bool]($complete -and -not $errorText -and $stable -and $seMatches -and $sampleCount -gt 0 -and $menuSeen -and $runWitness -and $deploymentVerified)
    [ordered]@{SeMatchesExpected=[bool]$seMatches;ModeProfileValidated=[bool]($runWitness -and -not $errorText);MeasurementDataComplete=$dataComplete;ExitCode=$(if(-not $dataComplete){2}elseif($overall -cne 'OVERALL PASS'){3}else{0})}
}
$profile=Get-CollectorProfile $Mode $ExpectedSeSHA256 $HarnessPath $ExpectedHarnessSHA256 $Repo
$expectedSe=$profile.ExpectedSeSHA256
$sourcePaths = @($PSCommandPath,
    (Join-Path $Repo 'tools/selftest/run_headless.ps1'),
    (Join-Path $Repo 'tools/selftest/RunnerLib.ps1'),
    (Join-Path $Repo 'tools/selftest/HiddenDesktopProcess.cs'),
    (Join-Path $Repo 'tools/selftest/known_issues.json'),
    $profile.HarnessPin.path)
$sourcePaths += @(Get-ChildItem -LiteralPath (Join-Path $Repo 'runtime/selftest/src') -File -Filter '*.cs' | Sort-Object Name | ForEach-Object FullName)
$sourceBefore = @($sourcePaths | ForEach-Object { Pin $_ })
if(-not (Test-CollectorHarnessBookend $sourceBefore $profile)){throw 'Selected harness changed before the first source snapshot'}
Write-Json (Join-Path $out 'source-before.json') $sourceBefore
$csv = [IO.StreamWriter]::new((Join-Path $out 'memory.csv'),$false,[Text.UTF8Encoding]::new($false))
$csv.AutoFlush=$true
$csv.WriteLine('utc,launch_seconds,pid,private_bytes,working_set_bytes,process_peak_working_set_bytes,observed_phase')
$run=$null; $state=$null; $proc=$null; $pidStart=$null; $launch=$null
$boundRunId=$null; $boundPid=0; $boundLaunch=$null; $boundArguments=$null
$runWitness=$false; $harnessEvidence=$null; $deploymentHarnessPin=$null
$seen=@{}; $lastAbsent=@{}; $events=[Collections.Generic.List[object]]::new()
$samples=[Collections.Generic.List[object]]::new(); $errorText=$null; $complete=$false; $sourceAfter=@()
$checks=@('Script Extender LibraryLoaded','Main menu reached','Disposable editor map')
try {
    while ([DateTime]::UtcNow -lt $deadline) {
        $now=[DateTime]::UtcNow
        $dirs=@(Get-ChildItem -LiteralPath $EvidenceRoot -Directory -Filter 'run-*' -ErrorAction SilentlyContinue)
        if ($dirs.Count -gt 1) { throw 'Exactly one selftest run per evidence root required' }
        if ($dirs.Count -eq 1) {
            if ($run -and $run -ne $dirs[0].FullName) { throw 'Run identity changed' }
            $run=$dirs[0].FullName
            $state=Read-Json (Join-Path $run 'run-state.json') -AllowTransient
            if(-not $state){
                # Atomic replacement may briefly remove the name. Do not reuse a stale profile or finish.
                $runWitness=$false;$harnessEvidence=$null
                Start-Sleep -Milliseconds 250
                continue
            }
            if($state -and ($state.Schema -ne 'byz-selftest-runner/1' -or -not [IO.Path]::GetFullPath($state.Run).Equals([IO.Path]::GetFullPath($run),[StringComparison]::OrdinalIgnoreCase) -or $state.Scenario -ne 'S0')){throw 'Runner state schema/path/scenario mismatch'}
            $launch=$null
            if ($state -and $state.LaunchAtUtc) { $launch=ConvertTo-UtcDate $state.LaunchAtUtc }
            if($boundRunId -and ($state.RunId -ne $boundRunId -or $state.GamePid -ne $boundPid -or -not $launch -or $launch.Ticks -ne $boundLaunch)){throw 'Bound run/PID/launch identity changed'}
            if ($state -and $state.GamePid -gt 0) {
                $profileArguments=Assert-CollectorStateProfile $state $run $profile
                if($boundArguments -and $profileArguments -cne $boundArguments){throw 'Bound launch arguments changed'}
            }
            if ($state -and $state.GamePid -gt 0 -and -not $proc) {
                $deploymentHarnessPin=Get-CollectorDeployedHarness $GamePath $profile
                if ($state.Scenario -ne 'S0') { throw 'S0 only' }
                $proc=[Diagnostics.Process]::GetProcessById([int]$state.GamePid)
                $null=$proc.Handle # retain handle so exit checks are not PID-only
                $pidStart=$proc.StartTime.ToUniversalTime()
                $expectedExe=[IO.Path]::GetFullPath((Join-Path $GamePath 'Stronghold Crusader Definitive Edition.exe'))
                if (-not $proc.MainModule.FileName.Equals($expectedExe,[StringComparison]::OrdinalIgnoreCase)) { throw 'Owned PID executable mismatch' }
                if (-not $launch -or [Math]::Abs(($pidStart-$launch).TotalSeconds) -gt 10) { throw 'Owned PID start time differs from recorded launch' }
                $boundRunId=$state.RunId; $boundPid=$state.GamePid; $boundLaunch=$launch.Ticks; $boundArguments=$profileArguments
                Write-Json (Join-Path $out 'process-identity.json') ([ordered]@{run=$run;runId=$state.RunId;pid=$proc.Id;processStartUtc=$pidStart.ToString('o');runnerLaunchUtc=$launch.ToString('o');attachedUtc=$now.ToString('o');exe=$expectedExe})
            }
            $path=Join-Path $run 'result.jsonl'
            if (Test-Path -LiteralPath $path) {
                $present=@{}
                $readStarted=[DateTime]::UtcNow
                $lines=@(Read-SharedResultLines $path)
                $readCompleted=[DateTime]::UtcNow
                $runRows=0; $runWitness=$false; $headerRows=0; $headerSeen=$false; $headerBatchMode=$false; $harnessEvidence=$null
                foreach($line in $lines) {
                    if (-not $line.Trim()) { continue }
                    try { $row=$line|ConvertFrom-Json } catch { continue } # last line may still be being flushed
                    if ($row.type -eq 'header' -and ([string]$row.text).StartsWith('RUN ',[StringComparison]::Ordinal)) {
                        $headerRows++; if($headerRows -gt 1){throw 'Multiple harness runtime headers'}
                        if($state -and $state.GamePid -gt 0){$headerBatchMode=Read-CollectorRuntimeHeader $row $state $run $profile; $headerSeen=$true}
                    }
                    if ($row.type -eq 'run') {
                        $runRows++; if($runRows -gt 1){throw 'Multiple harness run metadata rows'}
                        if($state -and $state.GamePid -gt 0){
                            Assert-CollectorRunEvidence $row $state $run $profile $headerSeen $headerBatchMode
                            $runWitness=$true
                            $harnessEvidence=[ordered]@{run=$row.run;headerBatchMode=$headerBatchMode;runtimeMode=$row.mode;runtimeBatchMode=$row.batch_mode;runtimeGraphicsFlag=$row.graphics_flag;harnessSHA256=$row.harness_sha256;privateDesktop=$row.private_desktop;modeEvidence=$(if($null -eq $row.PSObject.Properties['mode']){'legacy runtime header + executing SHA'}else{'runtime header + typed run metadata'})}
                        }
                    }
                    if ($runWitness -and $row.schema -eq 'byz-selftest/1' -and $row.type -eq 'check' -and $row.status -eq 'PASS' -and $checks -contains $row.name) {
                        if($profile.Mode -eq 'G0' -and $row.name -eq 'Disposable editor map'){throw 'G0 cannot contain disposable editor evidence'}
                        if ($state -and $row.run -ne $state.RunId) { throw 'Readiness run id mismatch' }
                        $present[$row.name]=$true
                        if (-not $seen.ContainsKey($row.name)) {
                            $seen[$row.name]=$readCompleted
                            $low=if($lastAbsent.ContainsKey($row.name)){$lastAbsent[$row.name]}else{$launch}
                            $events.Add([ordered]@{name=$row.name;detail=$row.detail;lastAbsentUtc=if($low){$low.ToString('o')}else{$null};firstObservedUtc=$readCompleted.ToString('o');launchToObservedSeconds=if($launch){($readCompleted-$launch).TotalSeconds}else{$null};launchToLastAbsentSeconds=if($launch -and $low){[Math]::Max([double]0,($low-$launch).TotalSeconds)}else{$null}})
                        }
                    }
                }
                foreach($name in $checks){if(-not $present.ContainsKey($name)){$lastAbsent[$name]=$readStarted}}
            } else { $runWitness=$false; $harnessEvidence=$null; foreach($name in $checks){$lastAbsent[$name]=$now} }
            if ($proc -and -not $proc.HasExited) {
                $proc.Refresh()
                $sampleAt=[DateTime]::UtcNow
                $s=[ordered]@{utc=$sampleAt.ToString('o');launchSeconds=($sampleAt-$launch).TotalSeconds;pid=$proc.Id;privateBytes=$proc.PrivateMemorySize64;workingSetBytes=$proc.WorkingSet64;processPeakWorkingSetBytes=$proc.PeakWorkingSet64;phase=(Get-CollectorSamplePhase $profile.Mode ($seen.ContainsKey('Main menu reached')) ($seen.ContainsKey('Disposable editor map')))}
                if (-not $proc.HasExited) {
                    $samples.Add($s)
                    $csv.WriteLine(('{0},{1:F6},{2},{3},{4},{5},{6}' -f $s.utc,$s.launchSeconds,$s.pid,$s.privateBytes,$s.workingSetBytes,$s.processPeakWorkingSetBytes,$s.phase))
                }
            }
            if(Test-Path -LiteralPath (Join-Path $run 'overall.txt')){
                $head=Get-Content -LiteralPath (Join-Path $run 'overall.txt') -TotalCount 1
                # The verdict is written just before Save-State 'done'; wait for that state
                # so the next sequential runner cannot race ACTIVE_RUN.json cleanup.
                if(($state -and $state.Phase -eq 'done') -or (-not $state -and $head -eq 'OVERALL REFUSED')){$complete=$true;break}
            }
        }
        Start-Sleep -Milliseconds 250
    }
    if(-not $complete){throw 'Collector wait limit reached; game/runner left untouched'}
} catch { $errorText=$_.Exception.Message }
finally {
    $csv.Dispose()
    if($proc){$proc.Dispose()}
    $sourceAfter=@($sourcePaths|ForEach-Object{Pin $_})
    $selectedHarnessMatchesProfile=Test-CollectorHarnessBookend $sourceAfter $profile
    if(-not $selectedHarnessMatchesProfile -and -not $errorText){$errorText='Selected harness no longer matches the declared profile'}
    Write-Json (Join-Path $out 'source-after.json') $sourceAfter
    $stable=($sourceBefore|ConvertTo-Json -Depth 5 -Compress) -ceq ($sourceAfter|ConvertTo-Json -Depth 5 -Compress)
    $dlls=@(); $se=$null
    if($run){
        $hashes=Read-Json (Join-Path $run 'before/hashes.json')
        if($hashes){
            $dlls=@($hashes.PSObject.Properties|Where-Object{$_.Name -match '(?i)^BepInEx/plugins/.+\.dll$'}|ForEach-Object{[ordered]@{path=$_.Name;sha256=$_.Value}})
            $se=$hashes.'BepInEx/plugins/000shcdese/SHCDESE.dll'
            Write-Json (Join-Path $out 'installed-dlls-before.json') $dlls
        }
    }
    $readySample=$null
    if($seen.ContainsKey('Main menu reached') -and $samples.Count){
        $at=$seen['Main menu reached']
        $readySample=$samples|Sort-Object @{Expression={[Math]::Abs(((ConvertTo-UtcDate $_.utc)-$at).TotalMilliseconds)}}|Select-Object -First 1
    }
    $overall=if($run -and (Test-Path -LiteralPath (Join-Path $run 'overall.txt'))){Get-Content -LiteralPath (Join-Path $run 'overall.txt') -TotalCount 1}else{$null}
    $completion=Get-CollectorCompletion $complete $errorText $stable $se $profile $samples.Count ($seen.ContainsKey('Main menu reached')) $runWitness ($null -ne $deploymentHarnessPin) $overall
    $summary=[ordered]@{schema='dds_s0_external_measurement/1';phase=$Phase;ordinal=$Ordinal;run=$run;collectorStartedUtc=$started.ToString('o');collectorEndedUtc=[DateTime]::UtcNow.ToString('o');collectorComplete=$complete;error=$errorText;sourceStable=$stable;freshSe2142Baseline=($se -and $se.ToLowerInvariant() -eq $legacySe2142);installedSeSHA256=$se;runnerOverall=$overall;readinessObservationIntervals=@($events);nearestSampleToFirstMenuObservation=$readySample;sampleCount=$samples.Count;sampledPrivatePeakBytes=if($samples.Count){($samples|ForEach-Object {$_.privateBytes}|Measure-Object -Maximum).Maximum}else{$null};sampledWorkingSetPeakBytes=if($samples.Count){($samples|ForEach-Object {$_.workingSetBytes}|Measure-Object -Maximum).Maximum}else{$null};limitations=@(Get-CollectorLimitations $profile.Mode)}
    $summary['collectorRevision']='mode-profile-successor-1'
    $summary['declaredMode']=$profile.Mode
    $summary['expectedSeSHA256']=$expectedSe
    $summary['seMatchesExpected']=$completion.SeMatchesExpected
    $summary['selectedHarness']=$profile.HarnessPin
    $summary['deployedHarnessObserved']=$deploymentHarnessPin
    $summary['deploymentIdentityScope']='Expected game plugin destination hash/length matched the selected external build while attached; runtime executing SHA is joined separately. External build and deployment paths are deliberately different.'
    $summary['harnessExpectationOrigin']=$profile.HarnessExpectationOrigin
    $summary['modeProfileValidated']=$completion.ModeProfileValidated
    $summary['harnessRunEvidence']=$harnessEvidence
    $summary['sourceBookendScope']='Collector/runner files, selected DLL and observed repository source files; repository sources are not asserted to be the build inputs of an alternate selected DLL.'
    $summary['runnerMemoryFloor']=$state.MemoryFloor
    $summary['runnerGameExitCode']=$state.GameExitCode
    $summary['runnerPassed']=($overall -eq 'OVERALL PASS')
    $summary['runnerError']=if($overall -and $overall -ne 'OVERALL PASS'){"$overall; original runner checks/verdict retained; numeric observations are not QA acceptance"}elseif(-not $overall){'Runner verdict unavailable'}else{$null}
    $summary['measurementDataComplete']=$completion.MeasurementDataComplete
    Write-Json (Join-Path $out 'MEASUREMENT.json') $summary
}
exit $completion.ExitCode
