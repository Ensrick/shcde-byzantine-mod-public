# Committed candidate only; all game writes are locked, journaled and ABI-gated.
# Never launches/closes the game or changes dependencies/configuration.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$PlanPath,[string]$GamePath,
      [string]$Session='Sol (ChatGPT Codex, Fire Siphoner installer)')
$ErrorActionPreference='Stop'
$repo=Split-Path (Split-Path $PSScriptRoot)
$lockTool=Join-Path $repo 'tools/game_install/install_lock.py'
$abiTool=Join-Path $repo 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
$planFile=[IO.Path]::GetFullPath($PlanPath)
$plan=Get-Content -LiteralPath $planFile -Raw | ConvertFrom-Json
function Assert-FireCommittedPath([string]$relative,[string]$path){
    if($plan.sourceCommit -notmatch '^[a-f0-9]{40}$'){throw 'Committed source identity missing.'}
    if(-not(Test-Path -LiteralPath $path -PathType Leaf)){throw "Committed tool missing: $relative"}
    $savedErrorAction=$ErrorActionPreference; $ErrorActionPreference='Continue'
    try{
        $expected=@(& git -C $repo rev-parse ($plan.sourceCommit+':'+$relative) 2>&1 | ForEach-Object {"$_"})
        $expectedExit=$LASTEXITCODE
        $actual=@(& git -C $repo hash-object ('--path='+$relative) $path 2>&1 | ForEach-Object {"$_"})
        $actualExit=$LASTEXITCODE
    }finally{$ErrorActionPreference=$savedErrorAction}
    $expectedHash=@($expected | Where-Object {$_ -match '^[a-f0-9]{40}$'})
    $actualHash=@($actual | Where-Object {$_ -match '^[a-f0-9]{40}$'})
    if($expectedExit -or $actualExit -or $expectedHash.Count -ne 1 -or $actualHash.Count -ne 1 -or $expectedHash[0] -cne $actualHash[0]){
        throw "Invoked tool differs from the candidate source commit: $relative"
    }
}
# Verify helper bytes before dot-sourcing or executing any helper.
foreach($relative in @('runtime/units/install_fire_stream_incident.ps1','runtime/units/common.ps1',
                      'tools/dependencies/check_script_extender.ps1','tools/game_install/install_lock.py')){
    $invokedPath=if($relative -eq 'runtime/units/install_fire_stream_incident.ps1'){$PSCommandPath}else{Join-Path $repo $relative}
    Assert-FireCommittedPath $relative $invokedPath
}
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath
$planHash=Get-Sha $planFile
$token=$null; $backup=$null; $changed=$false; $restored=$false; $lastAbi='not run'
$transactionState='REFUSED'; $failureReason=$null; $lastStage='preflight'

function Assert-FireHash([string]$path,[string]$expected,[string]$label){
    if(-not $expected -or $expected -notmatch '^[a-fA-F0-9]{64}$' -or
       -not(Test-Path -LiteralPath $path -PathType Leaf) -or
       (Get-Sha $path) -cne $expected.ToUpperInvariant()){throw "$label hash missing, changed or invalid."}
}
function Read-FireHashedReceipt($pointer,[string]$label){
    if(-not $pointer -or -not $pointer.path){throw "$label receipt missing."}
    Assert-FireHash $pointer.path $pointer.sha256 $label
    Get-Content -LiteralPath $pointer.path -Raw | ConvertFrom-Json
}
function Assert-FireCandidateIdentity($receipt,[string]$label){
    if($receipt.candidateSha256 -cne $plan.dllSha256 -or
       $receipt.sourceCommit -cne $plan.sourceCommit -or
       $receipt.scriptExtenderSha256 -cne $plan.scriptExtender.installedSha256){throw "$label candidate/source/dependency mismatch."}
}
function Assert-FireGates {
    $names=@('startup','planner','incident','native-range','native-burn','scope','candidate-abi','production')
    if(@($plan.requiredChecks).Count -ne $names.Count){throw 'Required named check receipts missing or duplicated.'}
    foreach($name in $names){
        $matches=@($plan.requiredChecks | Where-Object {$_.name -ceq $name})
        if($matches.Count -ne 1){throw "Required check '$name' missing or duplicated."}
        $receipt=Read-FireHashedReceipt $matches[0] "Check $name"
        Assert-FireCandidateIdentity $receipt "Check $name"
        if($receipt.schema -cne 'fire-release-check/1' -or $receipt.name -cne $name -or
           $receipt.passed -isnot [bool] -or -not $receipt.passed -or @($receipt.scenarios).Count -eq 0){throw "Check $name is not a passing named scenario receipt."}
        if(($receipt.exitCode -isnot [int] -and $receipt.exitCode -isnot [long]) -or $receipt.exitCode -ne 0){
            throw "Check $name has no successful integer process exit code."
        }
        if($receipt.command -isnot [array] -or $receipt.command.Count -eq 0 -or
           @($receipt.command | Where-Object {$_ -isnot [string] -or [string]::IsNullOrWhiteSpace($_)}).Count){
            throw "Check $name has no nonempty command argv."
        }
        if($receipt.producer -isnot [array] -or $receipt.producer.Count -eq 0){throw "Check $name producer provenance missing."}
        foreach($producer in $receipt.producer){
            if($producer -isnot [pscustomobject] -or $producer.path -isnot [string] -or
               [string]::IsNullOrWhiteSpace($producer.path) -or $producer.sha256 -isnot [string] -or
               [string]::IsNullOrWhiteSpace($producer.sha256)){throw "Check $name producer entry must contain string path and sha256."}
            Assert-FireHash $producer.path $producer.sha256 "Check $name producer"
        }
        $seen=@{}
        foreach($scenario in $receipt.scenarios){
            if(-not $scenario.name -or $seen.ContainsKey([string]$scenario.name) -or
               $scenario.passed -isnot [bool] -or -not $scenario.passed){throw "Check $name has missing, duplicate or failed scenarios."}
            $seen[[string]$scenario.name]=$true
        }
        $requirements=@($releaseDescriptor.requiredScenarios.PSObject.Properties[$name].Value)
        if($requirements.Count -eq 0){throw "Committed scenario requirements missing for $name."}
        foreach($scenario in $requirements){
            if(-not $scenario -or -not $seen.ContainsKey([string]$scenario)){throw "Check $name lacks required scenario: $scenario"}
        }
        Assert-FireHash $receipt.raw.path $receipt.raw.sha256 "Check $name raw evidence"
    }
    $review=Read-FireHashedReceipt $plan.independentReview 'Independent review'
    Assert-FireCandidateIdentity $review 'Independent review'
    if($review.schema -cne 'fire-independent-review/1' -or $review.independent -isnot [bool] -or -not $review.independent -or
       $review.approved -isnot [bool] -or -not $review.approved -or -not $review.reviewer -or
       $null -eq $review.PSObject.Properties['unresolvedBlockingFindings'] -or @($review.unresolvedBlockingFindings).Count){
        throw 'Independent review approval missing or blocking findings unresolved.'
    }
}
function Get-FireEnvironment {
    $files=New-Object System.Collections.Generic.List[object]
    $skip=@('BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll','BepInEx/plugins/ByzantineUnits/info.json')
    foreach($relative in @('BepInEx/plugins','BepInEx/core','BepInEx/patchers','BepInEx/config',
                           'Stronghold Crusader Definitive Edition_Data/Managed')){
        $folder=Join-Path $paths.Game $relative
        if(-not(Test-Path -LiteralPath $folder -PathType Container)){continue}
        foreach($file in Get-ChildItem -LiteralPath $folder -Recurse -File -Force){
            $rel=$file.FullName.Substring($paths.Game.Length+1).Replace('\','/')
            if($skip -contains $rel){continue}
            $files.Add([pscustomobject]@{path=$rel;sha256=Get-Sha $file.FullName;bytes=$file.Length})
        }
    }
    foreach($relative in @('CrusaderDE.dll','winhttp.dll','.doorstop_version','doorstop_config.ini',
                           'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll')){
        $path=Join-Path $paths.Game $relative
        if(Test-Path -LiteralPath $path -PathType Leaf){
            $file=Get-Item -LiteralPath $path
            $files.Add([pscustomobject]@{path=$relative;sha256=Get-Sha $path;bytes=$file.Length})
        }
    }
    @($files | Sort-Object path)
}
function Assert-FireEnvironment($expected){
    if($expected.schema -cne 'fire-environment/1' -or @($expected.files).Count -eq 0){throw 'Build environment snapshot missing or invalid.'}
    $actual=@(Get-FireEnvironment); $wanted=@{}; $current=@{}
    foreach($file in $expected.files){
        $rel=[string]$file.path
        if(-not $rel -or [IO.Path]::IsPathRooted($rel) -or $rel.Contains(':') -or
           @($rel.Replace('\','/').Split('/') | Where-Object {$_ -eq '..'}).Count -or $wanted.ContainsKey($rel)){
            throw 'Build environment contains an invalid or duplicate relative path.'
        }
        $wanted[$rel]=$file
    }
    foreach($file in $actual){$current[$file.path]=$file}
    if($wanted.Count -ne $current.Count){throw 'Build environment file set changed; discard this stale plan.'}
    foreach($rel in $wanted.Keys){
        if(-not $current.ContainsKey($rel) -or $wanted[$rel].sha256 -cne $current[$rel].sha256 -or
           $wanted[$rel].bytes -ne $current[$rel].bytes){throw "Build environment changed: $rel; discard this stale plan."}
    }
}
function Invoke-FireAbi([string]$stage,[switch]$Candidate,[switch]$ExplicitCandidate){
    Assert-FireHash $abiTool $plan.abiCheckSha256 'AbiCheck tool'
    $arguments=@($abiTool,'--game',$paths.Game,'--native','--quiet','--json',(Join-Path $backup ($stage+'.json')))
    if($Candidate){$arguments+=@('--env',[string]$plan.dll)}
    if($ExplicitCandidate){$arguments+=@('--plugin',[string]$plan.dll)}
    $result=Invoke-Native 'dotnet' $arguments
    [IO.File]::WriteAllText((Join-Path $backup ($stage+'.log')),$result.Output,$Utf8NoBom)
    $line=@($result.Output -split '\r?\n' | Where-Object {$_ -match '^(PASS|FAIL):'} | Select-Object -Last 1)
    $script:lastAbi=if($line.Count){$line[0]}else{'ERROR: AbiCheck provided no verdict'}
    if($result.ExitCode -ne 0 -or $script:lastAbi -notmatch '^PASS:'){throw "Whole-install ABI gate failed ($stage): $($result.Output)"}
    $report=Get-Content -LiteralPath (Join-Path $backup ($stage+'.json')) -Raw | ConvertFrom-Json
    $native=@($environment.files | Where-Object {$_.path -ceq 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'})
    if($native.Count -ne 1 -or $report.NativeSha256 -cne $native[0].sha256 -or
       $report.SeSha256 -cne $plan.scriptExtender.installedSha256 -or $report.Summary.Targets -le 0 -or
       $report.Summary.Broken -ne 0 -or $report.Summary.Errors -ne 0 -or
       @($report.Plugins | Where-Object {$_.Status -in @('BROKEN','ERROR')}).Count){
        throw "ABI report lacks complete native/dependency/target coverage ($stage)."
    }
    $ownedPath=if($ExplicitCandidate){[string]$plan.dll}else{'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'}
    $owned=@($report.Plugins | Where-Object {$_.Path.Replace('\','/') -ieq $ownedPath.Replace('\','/')})
    $ownedHash=if($ExplicitCandidate){$plan.dllSha256}else{Get-Sha $dll}
    if($owned.Count -ne 1 -or $owned[0].Sha256 -cne $ownedHash -or $owned[0].Status -notin @('OK','OK-WITH-WARNINGS')){
        throw "ABI report did not analyze the expected troop assembly ($stage)."
    }
    if(-not $ExplicitCandidate){
        foreach($entry in $environment.files | Where-Object {$_.path -like 'BepInEx/plugins/*.dll' -and
                $_.path -notlike 'BepInEx/plugins/000shcdese/*' -and $_.path -notlike '*/ARM64/*'}){
            $target=@($report.Plugins | Where-Object {$_.Path.Replace('\','/') -ieq $entry.path})
            if($target.Count -ne 1 -or $target[0].Sha256 -cne $entry.sha256){throw "Whole-install ABI omitted or changed target $($entry.path) ($stage)."}
        }
    }
    $script:lastAbi
}
function Record-FireJournal([string]$summary,[string]$receipt){
    $journalArguments=@('-3',$lockTool,'record','--game',$paths.Game,'--session',$Session,'--summary',$summary,'--abicheck',$script:lastAbi)
    if($receipt){$journalArguments+=@('--receipt',$receipt)}
    $result=Invoke-Native 'py' $journalArguments
    if($result.ExitCode){throw "Install journal failed: $($result.Output)"}
}
function Assert-FireInputs {
    Assert-FireHash $planFile $planHash 'Plan'
    Assert-FireHash $plan.dll $plan.dllSha256 'Candidate assembly'
    Assert-FireHash $plan.info $plan.infoSha256 'Candidate metadata'
    Assert-FireGates
    Assert-FireHash $plan.environmentReceipt.path $plan.environmentReceipt.sha256 'Environment receipt'
    Assert-FireHash $plan.releaseDescriptor.path $plan.releaseDescriptor.sha256 'Release descriptor'
    Assert-FireEnvironment $environment
}
function Write-FireTransaction {
    if($backup){Write-Json (Join-Path $backup 'transaction.json') ([pscustomobject]@{
        schema='fire-install-transaction/1';state=$transactionState;lastCompletedStage=$lastStage;sourceCommit=$plan.sourceCommit;
        candidateSha256=$plan.dllSha256;baselineSha256=$plan.baselineSha256;payloadWriteAttempted=$changed;restored=$restored;
        failure=$failureReason;abiCheck=$lastAbi;backup=$backup;installedRecord=$RecordPath;gameStarted=$false;
        ownedFiles=@(
            [pscustomobject]@{target=$dll;backup=(Join-Path $backup 'ByzantineUnits.dll');before=$plan.baselineSha256;after=$plan.dllSha256},
            [pscustomobject]@{target=$info;backup=(Join-Path $backup 'info.json');before=$plan.baselineInfoSha256;after=$plan.infoSha256},
            [pscustomobject]@{target=$RecordPath;backup=(Join-Path $backup 'installed.json');before=$plan.baselineRecordSha256});
        liveAcceptance='pending author'})}
}
function Assert-FireBaseline {
    Assert-FireHash $dll $plan.baselineSha256 'Installed baseline assembly'
    Assert-FireHash $info $plan.baselineInfoSha256 'Installed baseline metadata'
    Assert-FireHash $RecordPath $plan.baselineRecordSha256 'Installed receipt'
}

try{
    Assert-GameClosed
    if($plan.promotable -isnot [bool] -or -not $plan.promotable -or $plan.workingCandidate -or $plan.offlineDependencyDiagnostic){
        throw 'Only a promotable committed-export plan can be installed; diagnostic builds are not installable.'
    }
    $status=Invoke-Native 'py' @('-3',$lockTool,'status','--game',$paths.Game,'--tail','3')
    if($status.ExitCode){throw "Cannot read install status: $($status.Output)"}
    Write-Host $status.Output
    $lock=Invoke-Native 'py' @('-3',$lockTool,'acquire','--game',$paths.Game,'--session',$Session,'--purpose',("Fire Siphoner "+$plan.version),'--minutes','30')
    if($lock.ExitCode){throw "Shared install lock refused: $($lock.Output)"}
    $token=@($lock.Output -split '\r?\n' | Where-Object {$_ -match '^(nested:)?[a-f0-9]{16}$'} | Select-Object -Last 1)[0]
    if(-not $token){throw 'Shared install lock returned no token.'}
    Assert-GameClosed
    . (Join-Path $repo 'tools/dependencies/check_script_extender.ps1')
    $seCurrency=Test-ScriptExtenderCurrency -GamePath $paths.Game
    if(-not $seCurrency.passed){throw "Required dependency currency blocked: $($seCurrency.reason)"}
    if(-not $plan.scriptExtender -or -not $plan.scriptExtender.passed -or
       $seCurrency.installedSha256 -cne $plan.scriptExtender.installedSha256){throw 'Build dependency receipt missing/stale; rebuild against current SE.'}
    $dll=Join-Path $paths.Target 'ByzantineUnits.dll'; $info=Join-Path $paths.Target 'info.json'
    $before=Read-Record
    if(-not $before -or $before.version -cne $plan.baselineVersion){throw 'Installed baseline version changed after build.'}
    Assert-FireBaseline
    $environment=Read-FireHashedReceipt $plan.environmentReceipt 'Environment'
    $releaseDescriptor=Read-FireHashedReceipt $plan.releaseDescriptor 'Release descriptor'
    Assert-FireCommittedPath 'runtime/units/fire-stream-incident-release.json' $plan.releaseDescriptor.path
    Assert-FireInputs
    Assert-FireHash $plan.compiledScope $plan.compiledScopeSha256 'Scope receipt'
    $scope=Get-Content -LiteralPath $plan.compiledScope -Raw | ConvertFrom-Json
    if($scope.baselineSha256 -cne $plan.baselineSha256 -or $scope.candidateSha256 -cne $plan.dllSha256){throw 'Scope receipt mismatch.'}
    $backup=New-BackupFolder 'fire-stream-incident'
    foreach($name in @('ByzantineUnits.dll','info.json')){Copy-Item -LiteralPath (Join-Path $paths.Target $name) -Destination (Join-Path $backup $name)}
    Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
    Assert-FireHash (Join-Path $backup 'ByzantineUnits.dll') $plan.baselineSha256 'Backup assembly'
    Assert-FireHash (Join-Path $backup 'info.json') $plan.baselineInfoSha256 'Backup metadata'
    Assert-FireHash (Join-Path $backup 'installed.json') $plan.baselineRecordSha256 'Backup receipt'
    Invoke-FireAbi 'abi-baseline' | Write-Host
    Invoke-FireAbi 'abi-candidate-whole' -Candidate | Write-Host
    Invoke-FireAbi 'abi-candidate-explicit' -Candidate -ExplicitCandidate | Write-Host
    Write-FireTransaction
    Record-FireJournal ("BEGIN Fire Siphoner "+$plan.version+"; preflight passed, no payload written") (Join-Path $backup 'transaction.json')
    Assert-GameClosed; Assert-FireBaseline; Assert-FireInputs
    $changed=$true; $transactionState='WRITING'
    $lastStage='assembly-write-pending'; Write-FireTransaction
    Copy-Item -LiteralPath $plan.dll -Destination $dll -Force
    $lastStage='assembly-written'; Write-FireTransaction
    Invoke-FireAbi 'abi-after-assembly' | Write-Host
    Assert-GameClosed
    Assert-FireHash $plan.dll $plan.dllSha256 'Candidate assembly'
    Assert-FireHash $plan.info $plan.infoSha256 'Candidate metadata'
    $lastStage='metadata-write-pending'; Write-FireTransaction
    Copy-Item -LiteralPath $plan.info -Destination $info -Force
    $lastStage='metadata-written'; Write-FireTransaction
    Invoke-FireAbi 'abi-after-metadata' | Write-Host
    Assert-FireHash $dll $plan.dllSha256 'Installed assembly'
    Assert-FireHash $info $plan.infoSha256 'Installed metadata'
    Assert-FireInputs
    $before.version=$plan.version; $before.sourceCommit=$plan.sourceCommit; $before.installedAt=(Get-Date).ToString('o')
    $before.scriptExtender=$seCurrency.installedVersion
    $before | Add-Member -NotePropertyName scriptExtenderCurrency -NotePropertyValue $seCurrency -Force
    $before.builtFrom="Committed Fire Siphoner scoped delta over exact installed $($plan.baselineVersion) source; protected units, dependencies, configuration and withdrawn attack audio preserved"
    $before.buildFolder=$plan.source; $before.gameStarted=$false
    $before.files=@($before.files | Where-Object {$_.path -notin @('ByzantineUnits.dll','info.json')})+@(
        foreach($name in @('ByzantineUnits.dll','info.json')){
            $file=Get-Item -LiteralPath (Join-Path $paths.Target $name)
            [pscustomobject]@{path=$name;sha256=Get-Sha $file.FullName;bytes=$file.Length}
        })
    $event=[pscustomobject]@{schema='fire-stream-install/2';version=$plan.version;sourceCommit=$plan.sourceCommit;assemblySha256=$plan.dllSha256;
        backup=$backup;requiredChecks=$plan.requiredChecks;independentReview=$plan.independentReview;environmentReceipt=$plan.environmentReceipt;
        abiCheck=$lastAbi;attackSounds='withdrawn';liveAcceptance='pending author';gameStarted=$false}
    $before | Add-Member -NotePropertyName fireStreamIncident -NotePropertyValue $event -Force
    Write-Json $RecordPath $before; Write-Json (Join-Path $backup 'receipt.json') $event
    $lastStage='installed-record-written'; Write-FireTransaction
    Copy-Item -LiteralPath $plan.compiledScope -Destination (Join-Path $backup 'compiled-scope.json')
    $transactionState='INSTALLED / AUTHOR QA PENDING'
    Record-FireJournal ("INSTALLED Fire Siphoner "+$plan.version+"; whole-install ABI PASS; author gameplay pending") (Join-Path $backup 'receipt.json')
    Write-Host "INSTALLED $($plan.version); rollback: $backup; whole-install ABI passed; author live QA pending."
}catch{
    $failureReason=$_.Exception.Message
    if($changed){
        $transactionState='ROLLBACK_REQUIRED'
        try{
            Assert-GameClosed
            Assert-FireHash (Join-Path $backup 'ByzantineUnits.dll') $plan.baselineSha256 'Recovery assembly'
            Assert-FireHash (Join-Path $backup 'info.json') $plan.baselineInfoSha256 'Recovery metadata'
            Assert-FireHash (Join-Path $backup 'installed.json') $plan.baselineRecordSha256 'Recovery receipt'
            $rollbackFailures=New-Object System.Collections.Generic.List[string]
            foreach($name in @('ByzantineUnits.dll','info.json')){
                Assert-GameClosed
                $recoveryHash=if($name -eq 'ByzantineUnits.dll'){$plan.baselineSha256}else{$plan.baselineInfoSha256}
                Assert-FireHash (Join-Path $backup $name) $recoveryHash 'Recovery input'
                Copy-Item -LiteralPath (Join-Path $backup $name) -Destination (Join-Path $paths.Target $name) -Force
                $lastStage='restored-'+$name; Write-FireTransaction
                try{Invoke-FireAbi ('abi-rollback-'+$name.Replace('.','-')) | Write-Host}
                catch{$rollbackFailures.Add($_.Exception.Message)}
            }
            Assert-FireHash (Join-Path $backup 'installed.json') $plan.baselineRecordSha256 'Recovery receipt'
            Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
            Assert-FireBaseline
            Assert-FireEnvironment $environment
            if($rollbackFailures.Count){throw ($rollbackFailures -join '; ')}
            $restored=$true; $transactionState='FAILED / RESTORED'
        }catch{$failureReason+='; rollback incomplete: '+$_.Exception.Message}
    }
    if($token){
        try{Record-FireJournal ("STOPPED Fire Siphoner "+$plan.version+"; "+$transactionState+"; "+$failureReason) $(if($backup){Join-Path $backup 'transaction.json'}else{$null})}
        catch{$failureReason+='; journal failure: '+$_.Exception.Message}
    }
    throw "Install $transactionState; $failureReason"
}finally{
    try{
        Write-FireTransaction
    }finally{
        if($token){
            $release=Invoke-Native 'py' @('-3',$lockTool,'release','--game',$paths.Game,'--token',$token)
            if($release.ExitCode){throw "Shared install lock release failed: $($release.Output)"}
        }
    }
}
