[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Collector,[Parameter(Mandatory=$true)][string]$Out,[string]$BaselineCollector='',[string]$HistoricalState='')
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Out){throw 'Fresh bounded test output required'}
[void][IO.Directory]::CreateDirectory($Out)
$checks=[Collections.Generic.List[object]]::new()
function Check($name,$ok){$checks.Add([ordered]@{name=$name;passed=[bool]$ok});if(-not $ok){throw ('Check failed: '+$name)}}
$tokens=$null;$parseErrors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($Collector,[ref]$tokens,[ref]$parseErrors)
Check 'actual collector syntax' ($parseErrors.Count -eq 0)
foreach($name in @('Pin','ConvertTo-UtcDate','Read-SharedText','Read-Json','Read-SharedResultLines','Get-CollectorProfile','Test-CollectorHarnessBookend','Get-CollectorDeployedHarness','Assert-CollectorStateProfile','Read-CollectorRuntimeHeader','Assert-CollectorRunEvidence','Get-CollectorSamplePhase','Get-CollectorLimitations','Get-CollectorCompletion')){
    $nodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name},$true))
    if($nodes.Count -ne 1){throw ('Exact helper not unique: '+$name)}
    . ([scriptblock]::Create($nodes[0].Extent.Text))
}
$historicalPin=$null
if($HistoricalState){
    $historicalPin=(Get-FileHash -Algorithm SHA256 -LiteralPath $HistoricalState).Hash.ToLowerInvariant()
    if($historicalPin -ne 'fbb9dae8ac76d2530f9fde30c6ec443122ab69ab9dfd4cfb32819c37e0193521'){throw 'Actual historical UTC test input changed'}
    $historical=Get-Content -Raw -LiteralPath $HistoricalState|ConvertFrom-Json
}else{
    # Declared typed fixture, not a new game observation. Optional original historical fixture remains supported.
    $historical=[pscustomobject]@{LaunchAtUtc=[DateTime]::Parse('2026-10-17T20:36:17.5415769Z',[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::RoundtripKind)}
}
$rawUtc='2026-10-17T20:36:17.5415769Z'
$expected=[DateTime]::Parse($rawUtc,[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::RoundtripKind)
Check 'typed declared LaunchAtUtc preserves UTC ticks' ((ConvertTo-UtcDate $historical.LaunchAtUtc).Ticks -eq $expected.Ticks)
Check 'raw Z string preserves UTC ticks' ((ConvertTo-UtcDate $rawUtc).Ticks -eq $expected.Ticks)
Check 'DateTimeOffset minus05 preserves UTC ticks' ((ConvertTo-UtcDate ([DateTimeOffset]::Parse('2026-10-17T15:36:17.5415769-05:00'))).Ticks -eq $expected.Ticks)
$unspecifiedRefused=$false
try{$null=ConvertTo-UtcDate ([DateTime]::SpecifyKind($expected,[DateTimeKind]::Unspecified))}catch{$unspecifiedRefused=$_.Exception.Message -like '*UTC/offset*required*'}
Check 'unspecified DateTime remains refused' $unspecifiedRefused
$file=Join-Path $Out 'held-writer.jsonl';$writer=[IO.FileStream]::new($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$legacyRefusal=$null
try{
    $first='{"schema":"byz-selftest/1","type":"check","status":"PASS","name":"Script Extender LibraryLoaded","run":"fixture"}'
    $tail='{"schema":"byz-selftest/1","type":"check","status":"PASS","name":"Main menu reached","run":"fixture"'
    $bytes=[Text.Encoding]::UTF8.GetBytes($first+"`n"+$tail);$writer.Write($bytes,0,$bytes.Length);$writer.Flush()
    try{$null=[IO.File]::ReadAllLines($file)}catch{$legacyRefusal=$_.Exception.InnerException.GetType().FullName}
    Check 'historical ReadAllLines is RED with actual held writer' ($legacyRefusal -eq 'System.IO.IOException')
    $one=@(Read-SharedResultLines $file)
    Check 'shared reader retains complete record while writer stays open' ($one.Count -eq 1 -and ($one[0]|ConvertFrom-Json).name -eq 'Script Extender LibraryLoaded')
    Check 'partially written tail does not become observable record' ($one.Count -eq 1)
    $bytes=[Text.Encoding]::UTF8.GetBytes('}');$writer.Write($bytes,0,$bytes.Length);$writer.Flush()
    $noNewline=@(Read-SharedResultLines $file)
    Check 'complete JSON without final newline waits for writer commit' ($noNewline.Count -eq 1)
    $writer.WriteByte(10);$writer.Flush();$two=@(Read-SharedResultLines $file)
    Check 'next poll recovers tail without losing first complete record' ($two.Count -eq 2 -and ($two[0]|ConvertFrom-Json).name -eq 'Script Extender LibraryLoaded' -and ($two[1]|ConvertFrom-Json).name -eq 'Main menu reached')
    $utfTail=[Text.Encoding]::UTF8.GetBytes('{"name":"')
    $writer.Write($utfTail,0,$utfTail.Length);$writer.WriteByte(0xE2);$writer.Flush()
    $utfPartial=@(Read-SharedResultLines $file)
    Check 'incomplete UTF8 in unfinished JSONL tail preserves complete earlier records' ($utfPartial.Count -eq 2)
    $writer.WriteByte(0x82);$writer.WriteByte(0xAC)
    $utfEnd=[Text.Encoding]::UTF8.GetBytes('"}'+"`n");$writer.Write($utfEnd,0,$utfEnd.Length);$writer.Flush()
    $utfComplete=@(Read-SharedResultLines $file)
    Check 'later poll recovers completed multibyte UTF8 tail' ($utfComplete.Count -eq 3 -and ($utfComplete[2]|ConvertFrom-Json).name -ceq [string][char]0x20AC)
    $writer.Write($utfTail,0,$utfTail.Length);$writer.WriteByte(0xE2);$writer.Flush()
    $unicodePrefix=@(Read-SharedResultLines $file)
    Check 'complete Unicode record survives a subsequent partial multibyte tail' ($unicodePrefix.Count -eq 3 -and ($unicodePrefix[2]|ConvertFrom-Json).name -ceq [string][char]0x20AC)
    $writer.WriteByte(10);$writer.Flush();$invalidUtfRefused=$false
    try{$null=Read-SharedResultLines $file}catch{$invalidUtfRefused=$_.Exception.GetBaseException() -is [Text.DecoderFallbackException]}
    Check 'newline-complete invalid UTF8 record remains refused' $invalidUtfRefused
}finally{$writer.Dispose()}
$exclusive=[IO.FileStream]::new($file,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None);$exclusive.Dispose()
Check 'reader stream handles released after held writer closes' $true
# JSON state snapshots use the same bounded shared reader while publishers keep files open.
$statePath=Join-Path $Out 'run-state.json'
$stateWriter=[IO.FileStream]::new($statePath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
try{
    $bytes=[Text.Encoding]::UTF8.GetBytes('{"generation":1}');$stateWriter.Write($bytes,0,$bytes.Length);$stateWriter.Flush()
    Check 'actual JSON reader works with publisher writer held open' ((Read-Json $statePath).generation -eq 1)
}finally{$stateWriter.Dispose()}
$sharedTextNodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Read-SharedText'},$true))
$streamOpenNodes=@($sharedTextNodes[0].FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$stream'},$true))
if($streamOpenNodes.Count -ne 1){throw 'Actual shared stream opening expression not unique'}
$path=$statePath;$retainedReader=Invoke-Expression $streamOpenNodes[0].Right.Extent.Text
try{
    $replacement=Join-Path $Out 'replacement-state.json';[IO.File]::WriteAllText($replacement,'{"generation":2}')
    # This actual replacement must succeed with the actual reader-open expression still held.
    Move-Item -LiteralPath $replacement -Destination $statePath -Force
    Check 'shared-delete state handle permits maintained publisher replacement' ((Read-Json $statePath).generation -eq 2 -and $retainedReader.Length -eq 16)
}finally{$retainedReader.Dispose()}
[IO.File]::Delete($statePath)
Check 'missing state snapshot is pending' ($null -eq (Read-Json $statePath -AllowTransient))
[IO.File]::WriteAllText($statePath,'{"generation":')
Check 'truncated state snapshot is pending' ($null -eq (Read-Json $statePath -AllowTransient))
$jsonRefused=$false;try{$null=Read-Json $statePath}catch{$jsonRefused=$true}
Check 'malformed immutable JSON is refused' $jsonRefused
[IO.File]::WriteAllBytes($statePath,[byte[]]::new(4MB+1))
$oversizedRefused=$false;try{$null=Read-Json $statePath -AllowTransient}catch{$oversizedRefused=$_.Exception.Message -like '*Oversized shared snapshot*'}
Check 'oversized state cannot hide as transient missing' $oversizedRefused
[IO.File]::Delete($statePath)
$pendingNodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.IfStatementAst] -and $n.Extent.Text.StartsWith('if(-not $state){')},$true))
$pendingText=if($pendingNodes.Count -eq 1){$pendingNodes[0].Extent.Text}else{''}
Check 'actual pending-state branch clears witness, waits and continues before launch math' ($pendingNodes.Count -eq 1 -and $pendingText.Contains('$runWitness=$false;$harnessEvidence=$null') -and $pendingText.Contains('Start-Sleep -Milliseconds 250') -and $pendingText.Contains('continue') -and $pendingNodes[0].Extent.StartOffset -lt $ast.Extent.Text.IndexOf('$launch=$null', $pendingNodes[0].Extent.EndOffset))
Check 'portable canonical repo default is relative to tools/selftest' ($ast.ParamBlock.Parameters.Where({$_.Name.VariablePath.UserPath -eq 'Repo'}).DefaultValue.Extent.Text -ceq '[IO.Path]::GetFullPath((Join-Path $PSScriptRoot ''../..''))')
$peakNodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.HashtableAst]},$true)|ForEach-Object {$_.KeyValuePairs}|Where-Object {$_.Item1.Extent.Text -in @('sampledPrivatePeakBytes','sampledWorkingSetPeakBytes')})
if($peakNodes.Count -ne 2){throw 'Actual peak expressions not unique'}
$peakExpressions=@{};foreach($node in $peakNodes){$peakExpressions[$node.Item1.Extent.Text]=$node.Item2.Extent.Text}
$samples=[Collections.Generic.List[object]]::new();$samples.Add([ordered]@{privateBytes=[int64]20;workingSetBytes=[int64]40});$samples.Add([ordered]@{privateBytes=[int64]30;workingSetBytes=[int64]25})
$private=Invoke-Expression $peakExpressions['sampledPrivatePeakBytes'];$working=Invoke-Expression $peakExpressions['sampledWorkingSetPeakBytes']
Check 'actual peak expressions preserve Int64 byte samples and yield30/40' ($samples[0].privateBytes -is [int64] -and $private -eq 30 -and $working -eq 40)
$samples=[Collections.Generic.List[object]]::new();$zeroPrivate=Invoke-Expression $peakExpressions['sampledPrivatePeakBytes'];$zeroWorking=Invoke-Expression $peakExpressions['sampledWorkingSetPeakBytes']
Check 'zero samples retain null peaks' ($null -eq $zeroPrivate -and $null -eq $zeroWorking)
# Execute the actual production event Add expression; never run the collector loop.
$eventNodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.InvokeMemberExpressionAst] -and $n.Expression.Extent.Text -ceq '$events' -and $n.Member.Extent.Text -ceq 'Add' -and $n.Extent.Text.Contains('launchToLastAbsentSeconds=')},$true))
Check 'actual readiness event construction is unique' ($eventNodes.Count -eq 1)
$script:eventExpression=$eventNodes[0].Extent.Text
function New-TimingFixtureEvent($launch,$low,$observed) {
    $events=[Collections.Generic.List[object]]::new()
    $row=[pscustomobject]@{name='Main menu reached';detail='declared fractional timing fixture, not a game observation'}
    $readCompleted=$observed
    $null=Invoke-Expression $script:eventExpression
    if($events.Count -ne 1){throw 'Actual event construction did not add exactly one row'}
    $events[0]
}
$timingLaunch=[DateTime]::SpecifyKind([DateTime]::new(2026,10,20,0,0,0),[DateTimeKind]::Utc)
# Lower37.75 and upper37.9048679 reproduce the real rounding/inverted-bound shape.
# These are declared inputs, not a rewrite or repair of the historical MEASUREMENT.json.
$timingObserved=$timingLaunch.AddTicks(379048679)
$fraction=New-TimingFixtureEvent $timingLaunch ($timingLaunch.AddTicks(377500000)) $timingObserved
$negative=New-TimingFixtureEvent $timingLaunch ($timingLaunch.AddTicks(-1)) ($timingLaunch.AddTicks(2500000))
$atLaunch=New-TimingFixtureEvent $timingLaunch $timingLaunch $timingObserved
$noLaunch=New-TimingFixtureEvent $null ($timingLaunch.AddTicks(377500000)) $timingObserved
$noLow=New-TimingFixtureEvent $timingLaunch $null $timingObserved
$timingRows=@(
    [ordered]@{case='fractional';event=$fraction;lowerType=$fraction.launchToLastAbsentSeconds.GetType().FullName},
    [ordered]@{case='negative';event=$negative;lowerType=$negative.launchToLastAbsentSeconds.GetType().FullName},
    [ordered]@{case='at-launch';event=$atLaunch;lowerType=$atLaunch.launchToLastAbsentSeconds.GetType().FullName},
    [ordered]@{case='no-launch';event=$noLaunch;lowerType=$null},
    [ordered]@{case='no-low';event=$noLow;lowerType=$null}
)
[IO.File]::WriteAllText((Join-Path $Out 'TIMING_OBSERVATIONS.json'),($timingRows|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
Check 'actual event fractional lower stays Double37.75 rather than rounded38' ($fraction.launchToLastAbsentSeconds -is [double] -and $fraction.launchToLastAbsentSeconds -eq 37.75)
Check 'actual event lower stays within unchanged fractional upper' ($fraction.launchToLastAbsentSeconds -le $fraction.launchToObservedSeconds -and $fraction.launchToObservedSeconds -eq 37.9048679)
Check 'actual event timestamps and descriptive fields remain exact' ($fraction.lastAbsentUtc -ceq $timingLaunch.AddTicks(377500000).ToString('o') -and $fraction.firstObservedUtc -ceq $timingObserved.ToString('o') -and $fraction.name -ceq 'Main menu reached')
Check 'actual event negative lower clamps to Double zero' ($negative.launchToLastAbsentSeconds -is [double] -and $negative.launchToLastAbsentSeconds -eq 0 -and $negative.launchToLastAbsentSeconds -le $negative.launchToObservedSeconds)
Check 'actual event equal launch yields Double zero' ($atLaunch.launchToLastAbsentSeconds -is [double] -and $atLaunch.launchToLastAbsentSeconds -eq 0)
Check 'actual event absent launch retains both null numeric bounds' ($null -eq $noLaunch.launchToLastAbsentSeconds -and $null -eq $noLaunch.launchToObservedSeconds -and $noLaunch.lastAbsentUtc -ceq $timingLaunch.AddTicks(377500000).ToString('o'))
Check 'actual event absent lower retains null while upper stays fractional' ($null -eq $noLow.launchToLastAbsentSeconds -and $null -eq $noLow.lastAbsentUtc -and $noLow.launchToObservedSeconds -eq 37.9048679)

# New profile controls execute actual extracted collector helpers only. All binaries below are tiny fake files.
function Refuses([string]$name,[scriptblock]$action,[string]$contains){
    $refused=$false;try{$null=& $action}catch{$refused=$_.Exception.Message -like ('*'+$contains+'*')}
    Check $name $refused
}
function Copy-Fixture($row){$row|ConvertTo-Json -Depth 6|ConvertFrom-Json}
function New-FixtureState($profile,[string]$runPath){
    $graphics=$profile.Mode -eq 'G0';$runId=if($graphics){'fixture-g0'}else{'fixture-batch'}
    $flags=if($graphics){'-screen-fullscreen 0 -nosound -silent-crashes -byz-graphics-startup'}else{'-batchmode -nosound -silent-crashes'}
    [pscustomobject][ordered]@{Schema='byz-selftest-runner/1';Scenario='S0';Run=$runPath;RunId=$runId;GamePid=42;GraphicsStartup=$graphics;LaunchMode=$profile.LaunchMode;PluginSha=$profile.ExpectedHarnessSHA256;InstalledPluginSha=$profile.ExpectedHarnessSHA256;PrivateDesktop=('ByzSelfTest-'+$runId+'-0123456789abcdef0123456789abcdef');LaunchArguments=('{0} -byz-selftest "{1}" -byz-run {2} -byz-scenario S0 -byz-deadline 90 -byz-stall-ms 100 -logFile "{3}"' -f $flags,$runPath,$runId,(Join-Path $runPath 'unity.log'))}
}
function New-FixtureHeader($state,[bool]$batch){[pscustomobject]@{schema='byz-selftest/1';type='header';run=$state.RunId;text=('RUN {0} scenario S0 armed 2026-10-20T00:00:00.000Z (batch mode {1}; deadline 90 s)' -f $state.RunId,$batch)}}
function New-FixtureRun($state,$profile){$graphics=$profile.Mode -eq 'G0';[pscustomobject]@{schema='byz-selftest/1';type='run';run=$state.RunId;run_dir=$state.Run;mode=$profile.LaunchMode;batch_mode=(-not $graphics);graphics_flag=$graphics;private_desktop=$state.PrivateDesktop;harness_sha256=$profile.ExpectedHarnessSHA256}}
$fixtureRepo=Join-Path $Out 'fake repo';$defaultDll=Join-Path $fixtureRepo 'runtime/selftest/bin/Release/net481/ByzantineSelfTest.dll'
$selectedDll=Join-Path $Out 'selected -batchmode build/ByzantineSelfTest.dll';$fakeGame=Join-Path $Out 'fake game';$deployedDll=Join-Path $fakeGame 'BepInEx/plugins/ByzantineSelfTest/ByzantineSelfTest.dll'
foreach($path in @($defaultDll,$selectedDll,$deployedDll)){[void][IO.Directory]::CreateDirectory((Split-Path -Parent $path))}
$defaultBytes=[Text.Encoding]::ASCII.GetBytes('default-harness-fixture');$selectedBytes=[Text.Encoding]::ASCII.GetBytes('selected-harness-fixture')
[IO.File]::WriteAllBytes($defaultDll,$defaultBytes);[IO.File]::WriteAllBytes($selectedDll,$selectedBytes);[IO.File]::WriteAllBytes($deployedDll,$selectedBytes)
$selectedSha=(Pin $selectedDll).sha256;$legacySe='577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175';$alternateSe=('a'*64)
$batchProfile=Get-CollectorProfile 'batch' $legacySe '' '' $fixtureRepo
$g0Profile=Get-CollectorProfile 'G0' $alternateSe.ToUpperInvariant() $selectedDll $selectedSha.ToUpperInvariant() $fixtureRepo
Check 'legacy default batch selects the default DLL and SE577' ($batchProfile.Mode -ceq 'batch' -and $batchProfile.ExpectedSeSHA256 -ceq $legacySe -and $batchProfile.HarnessPin.path -eq $defaultDll -and $batchProfile.HarnessExpectationOrigin -ceq 'legacy default file pinned at collector start')
Check 'explicit G0 normalizes uppercase declared hashes' ($g0Profile.ExpectedSeSHA256 -ceq $alternateSe -and $g0Profile.ExpectedHarnessSHA256 -ceq $selectedSha -and $g0Profile.HarnessPin.path -eq $selectedDll)
Refuses 'G0 missing selected path refuses' {Get-CollectorProfile 'G0' $legacySe '' $selectedSha $fixtureRepo} 'explicit selected harness'
Refuses 'G0 missing selected hash refuses' {Get-CollectorProfile 'G0' $legacySe $selectedDll '' $fixtureRepo} 'explicit selected harness'
Refuses 'malformed expected SE refuses' {Get-CollectorProfile 'G0' 'not-a-hash' $selectedDll $selectedSha $fixtureRepo} 'Expected SE SHA256'
Refuses 'wrong selected build hash refuses' {Get-CollectorProfile 'G0' $legacySe $selectedDll ('f'*64) $fixtureRepo} 'Selected harness file hash'
Refuses 'drive-relative selected path refuses' {Get-CollectorProfile 'G0' $legacySe 'C:relative.dll' $selectedSha $fixtureRepo} 'absolute path'
Refuses 'root-relative selected path refuses' {Get-CollectorProfile 'G0' $legacySe '\relative.dll' $selectedSha $fixtureRepo} 'absolute path'
$deployment=Get-CollectorDeployedHarness $fakeGame $g0Profile
Check 'deployed destination matches bytes but is not the external build path' ($deployment.sha256 -ceq $selectedSha -and $deployment.bytes -eq $g0Profile.HarnessPin.bytes -and $deployment.path -ne $g0Profile.HarnessPin.path)
[IO.File]::WriteAllBytes($deployedDll,[Text.Encoding]::ASCII.GetBytes('corrupt'))
Refuses 'wrong deployed file refuses' {Get-CollectorDeployedHarness $fakeGame $g0Profile} 'Deployed harness file differs'
[IO.File]::WriteAllBytes($deployedDll,$selectedBytes)
$bookend=@(Pin $selectedDll)
Check 'selected source bookend matches the profile pin' (Test-CollectorHarnessBookend $bookend $g0Profile)
Check 'duplicate selected source bookend refuses' (-not (Test-CollectorHarnessBookend @($bookend[0],$bookend[0]) $g0Profile))
[IO.File]::WriteAllBytes($selectedDll,[Text.Encoding]::ASCII.GetBytes('replacement-between-profile-and-snapshot'))
Check 'replacement before first source snapshot refuses profile equality' (-not (Test-CollectorHarnessBookend @(Pin $selectedDll) $g0Profile))
[IO.File]::WriteAllBytes($selectedDll,$selectedBytes)
$runPath=Join-Path $Out 'run -batchmode quoted path';$batchState=New-FixtureState $batchProfile $runPath;$g0State=New-FixtureState $g0Profile $runPath
$batchHeader=New-FixtureHeader $batchState $true;$g0Header=New-FixtureHeader $g0State $false
$batchHeaderValue=Read-CollectorRuntimeHeader $batchHeader $batchState $runPath $batchProfile;$g0HeaderValue=Read-CollectorRuntimeHeader $g0Header $g0State $runPath $g0Profile
Check 'actual header false stays typed false' ($g0HeaderValue -is [bool] -and $g0HeaderValue -eq $false)
Check 'quoted flag-looking path does not become a batch flag' ((Assert-CollectorStateProfile $g0State $runPath $g0Profile) -ceq $g0State.LaunchArguments)
$g0Run=New-FixtureRun $g0State $g0Profile;$batchRun=New-FixtureRun $batchState $batchProfile
Assert-CollectorRunEvidence $g0Run $g0State $runPath $g0Profile $true $g0HeaderValue
Assert-CollectorRunEvidence $batchRun $batchState $runPath $batchProfile $true $batchHeaderValue
Check 'current G0 and batch typed runtime evidence validate' $true
$legacyRun=[pscustomobject]@{schema='byz-selftest/1';type='run';run=$batchState.RunId;run_dir=$runPath;harness_sha256=$batchProfile.ExpectedHarnessSHA256}
Assert-CollectorRunEvidence $legacyRun $batchState $runPath $batchProfile $true $batchHeaderValue
Check 'legacy harness is supported on extended current runner with actual batch header' $true
$bad=Copy-Fixture $g0State;$bad.GraphicsStartup='false';Refuses 'string runner graphics boolean refuses' {Assert-CollectorStateProfile $bad $runPath $g0Profile} 'Runner launch mode'
$bad=Copy-Fixture $g0State;$bad.LaunchMode='batch';Refuses 'wrong runner launch mode refuses' {Assert-CollectorStateProfile $bad $runPath $g0Profile} 'Runner launch mode'
$bad=Copy-Fixture $g0State;$bad.PluginSha=('b'*64);Refuses 'wrong selected runner hash refuses' {Assert-CollectorStateProfile $bad $runPath $g0Profile} 'selected/installed harness'
$bad=Copy-Fixture $g0State;$bad.InstalledPluginSha=('b'*64);Refuses 'wrong installed runner hash refuses' {Assert-CollectorStateProfile $bad $runPath $g0Profile} 'selected/installed harness'
$bad=Copy-Fixture $g0State;$bad.LaunchArguments=$bad.LaunchArguments.Replace('-byz-graphics-startup','-byz-graphics-startupExtra');Refuses 'flag prefix is not the genuine graphics flag' {Assert-CollectorStateProfile $bad $runPath $g0Profile} 'launch arguments'
$bad=Copy-Fixture $g0State;$bad.LaunchArguments=$bad.LaunchArguments.Replace('-screen-fullscreen 0 -nosound -silent-crashes -byz-graphics-startup','-batchmode -nosound -silent-crashes');Refuses 'declared G0 with batch argv refuses' {Assert-CollectorStateProfile $bad $runPath $g0Profile} 'launch arguments'
$bad=Copy-Fixture $batchState;$bad.PSObject.Properties.Remove('LaunchArguments');Refuses 'historical runner lacking actual argv is not claimed compatible' {Assert-CollectorStateProfile $bad $runPath $batchProfile} 'launch arguments'
$bad=Copy-Fixture $g0Run;$bad.batch_mode='false';Refuses 'string runtime batch boolean refuses' {Assert-CollectorRunEvidence $bad $g0State $runPath $g0Profile $true $false} 'observed batch/graphics'
$bad=Copy-Fixture $g0Run;$bad.PSObject.Properties.Remove('graphics_flag');Refuses 'partial G0 runtime mode fields refuse' {Assert-CollectorRunEvidence $bad $g0State $runPath $g0Profile $true $false} 'observed batch/graphics'
$bad=Copy-Fixture $g0Run;$bad.harness_sha256=('b'*64);Refuses 'wrong executing harness hash refuses' {Assert-CollectorRunEvidence $bad $g0State $runPath $g0Profile $true $false} 'Executing harness hash'
$bad=Copy-Fixture $g0Run;$bad.run='foreign';Refuses 'foreign runtime run ID refuses' {Assert-CollectorRunEvidence $bad $g0State $runPath $g0Profile $true $false} 'schema/path/run'
$bad=Copy-Fixture $g0Run;$bad.private_desktop='Default';Refuses 'wrong runtime private desktop refuses' {Assert-CollectorRunEvidence $bad $g0State $runPath $g0Profile $true $false} 'private desktop'
$bad=New-FixtureHeader $g0State $true;Refuses 'contradictory actual runtime header refuses' {Read-CollectorRuntimeHeader $bad $g0State $runPath $g0Profile} 'header batch mode'
Refuses 'absent runtime header cannot validate run evidence' {Assert-CollectorRunEvidence $g0Run $g0State $runPath $g0Profile $false $false} 'header is missing'
Check 'G0 post-menu label is graphics-specific' ((Get-CollectorSamplePhase 'G0' $true $false) -ceq 'graphics-after-menu')
Check 'batch post-menu label is preserved' ((Get-CollectorSamplePhase 'batch' $true $false) -ceq 'after-menu-before-editor-check')
Refuses 'G0 editor evidence refuses' {Get-CollectorSamplePhase 'G0' $true $true} 'cannot contain disposable editor'
Check 'G0 limitations do not call the run batch or editor' ((@(Get-CollectorLimitations 'G0') -join ' ') -like '*G0 opens no editor*' -and (@(Get-CollectorLimitations 'G0') -join ' ') -notlike '*S0 enters a disposable editor*')
$pass=Get-CollectorCompletion $true $null $true $alternateSe $g0Profile 2 $true $true $true 'OVERALL PASS'
$qaFail=Get-CollectorCompletion $true $null $true $alternateSe $g0Profile 2 $true $true $true 'OVERALL FAIL'
Check 'alternate expected SE can yield complete numbers and exit0' ($pass.SeMatchesExpected -and $pass.MeasurementDataComplete -and $pass.ExitCode -eq 0)
Check 'QA failure remains exit3 while complete numbers remain distinct' ($qaFail.MeasurementDataComplete -and $qaFail.ExitCode -eq 3)
foreach($case in @(
    @{name='wrong installed SE';complete=$true;error=$null;stable=$true;se=$legacySe;count=2;menu=$true;witness=$true;deployment=$true},
    @{name='missing runtime evidence';complete=$true;error=$null;stable=$true;se=$alternateSe;count=2;menu=$true;witness=$false;deployment=$true},
    @{name='missing deployment observation';complete=$true;error=$null;stable=$true;se=$alternateSe;count=2;menu=$true;witness=$true;deployment=$false},
    @{name='source changed';complete=$true;error=$null;stable=$false;se=$alternateSe;count=2;menu=$true;witness=$true;deployment=$true},
    @{name='zero samples';complete=$true;error=$null;stable=$true;se=$alternateSe;count=0;menu=$true;witness=$true;deployment=$true},
    @{name='no menu';complete=$true;error=$null;stable=$true;se=$alternateSe;count=2;menu=$false;witness=$true;deployment=$true},
    @{name='collector incomplete';complete=$false;error=$null;stable=$true;se=$alternateSe;count=2;menu=$true;witness=$true;deployment=$true},
    @{name='profile error';complete=$true;error='profile mismatch';stable=$true;se=$alternateSe;count=2;menu=$true;witness=$true;deployment=$true}
)){$got=Get-CollectorCompletion $case.complete $case.error $case.stable $case.se $g0Profile $case.count $case.menu $case.witness $case.deployment 'OVERALL PASS';Check ($case.name+' cannot become complete under QA PASS') (-not $got.MeasurementDataComplete -and $got.ExitCode -eq 2)}
# Source-established REDs use exact original expressions, not a rewritten old collector.
$basePin=$null
$baselineControls=[ordered]@{executed=$false;reason='Optional original collector not supplied; historical AST RED controls were not executed'}
if($BaselineCollector){
    $basePin=(Get-FileHash -LiteralPath $BaselineCollector -Algorithm SHA256).Hash.ToLowerInvariant()
    if($basePin -cne 'b061b762beb579fe24aea4784c42bc8f75ca03b6426df38ea5ff20ad78f1730f'){throw 'Original collector identity changed'}
    $baseTokens=$null;$baseErrors=$null;$baseAst=[Management.Automation.Language.Parser]::ParseFile($BaselineCollector,[ref]$baseTokens,[ref]$baseErrors)
    $baseComplete=@($baseAst.FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$summary[''measurementDataComplete'']'},$true))
    if($baseComplete.Count -ne 1){throw 'Original completion expression not unique'}
    $complete=$true;$errorText=$null;$stable=$true;$se=$alternateSe;$expectedSe=$legacySe;$samples=[Collections.Generic.List[object]]::new();$samples.Add([ordered]@{privateBytes=20;workingSetBytes=40});$seen=@{'Main menu reached'=$true}
    $baselineNewSe=Invoke-Expression $baseComplete[0].Right.Extent.Text
    Check 'original completion refuses alternate SE: required RED control' (-not $baselineNewSe -and $pass.MeasurementDataComplete)
    $basePhase=@($baseAst.FindAll({param($n)$n -is [Management.Automation.Language.HashtableAst]},$true)|ForEach-Object{$_.KeyValuePairs}|Where-Object{$_.Item1.Extent.Text -eq 'phase' -and $_.Item2.Extent.Text -like '*Disposable editor map*'})
    if($basePhase.Count -ne 1){throw 'Original sample phase expression not unique'}
    $baselineG0Label=Invoke-Expression $basePhase[0].Item2.Extent.Text
    Check 'original G0 phase is misleading: required RED control' ($baselineG0Label -ceq 'after-menu-before-editor-check' -and (Get-CollectorSamplePhase 'G0' $true $false) -ceq 'graphics-after-menu')
    $baseSources=@($baseAst.FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -eq '$sourcePaths' -and $n.Right.Extent.Text.StartsWith('@($PSCommandPath,')},$true))
    $newSources=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -eq '$sourcePaths' -and $n.Right.Extent.Text.StartsWith('@($PSCommandPath,')},$true))
    if($baseSources.Count -ne 1 -or $newSources.Count -ne 1){throw 'Source bookend expressions not unique'}
    $Repo=$fixtureRepo;$profile=$g0Profile;$oldPaths=@(Invoke-Expression $baseSources[0].Right.Extent.Text);$newPaths=@(Invoke-Expression $newSources[0].Right.Extent.Text)
    Check 'original pins canonical DLL while successor pins selected build: required RED control' ($oldPaths -contains $defaultDll -and $oldPaths -notcontains $selectedDll -and $newPaths -contains $selectedDll -and $newPaths -notcontains $defaultDll)
    $baselineControls=[ordered]@{executed=$true;alternateSeComplete=$baselineNewSe;g0Phase=$baselineG0Label;selectedBuildPresent=($oldPaths -contains $selectedDll)}
}
$report=[ordered]@{schema='selftest_collector_profile_tests/1';passed=$true;collector=(Get-Item -LiteralPath $Collector).FullName;collectorSHA256=(Get-FileHash -Algorithm SHA256 -LiteralPath $Collector).Hash.ToLowerInvariant();testSHA256=(Get-FileHash -Algorithm SHA256 -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();historicalStateSHA256=$historicalPin;legacyHeldWriterRefusal=$legacyRefusal;checks=@($checks);baselineCollectorSHA256=$basePin;baselineControls=$baselineControls;scope='Actual extracted collector helpers and actual original expressions; tiny declared file/state/header/run fixtures plus retained UTC/shared-reader/peak cases. Optional pinned historical UTC fixture is separate. No full collector loop, process query, game, harness loading, plugin, codec or installer executed.'}
[IO.File]::WriteAllText((Join-Path $Out 'RESULT.json'),($report|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{passed=$true;checks=$checks.Count;report=(Join-Path $Out 'RESULT.json')}|ConvertTo-Json -Compress
