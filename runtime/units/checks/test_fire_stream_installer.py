"""Exercise the production installer in isolated fake game/repository folders.

Real install_lock.py acquires/releases/journals the fixture; actual Git provenance
is checked in a fixture repo. Network currency, process state and AbiCheck
verdicts are explicitly stubbed.
This verifies transaction/gate wiring; it is not gameplay, real ABI or network QA.
No live game path is accepted and fixtures remain under ignored _work/.
"""
import hashlib
import importlib.util
import json
import pathlib
import shutil
import subprocess
import uuid

REPO = pathlib.Path(__file__).resolve().parents[3]
ROOT = REPO / '_work' / 'fire-siphoner' / ('installer-fixtures-' + uuid.uuid4().hex[:10])
NAMES = ['startup', 'planner', 'incident', 'native-range', 'native-burn', 'scope', 'candidate-abi', 'production']
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest().upper()


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def save(path, data):
    write(path, json.dumps(data, indent=2) + '\n')


SPEC = importlib.util.spec_from_file_location('fire_receipts', REPO / 'runtime/units/checks/fire_release_receipts.py')
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)

STUBS = r'''
# Fixture-only controlled boundaries; this file is never copied into the real repo.
$script:FixtureNative=(Get-Command Invoke-Native).ScriptBlock
$script:FixtureCase=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'fixture-case.txt') -Raw
$script:FixtureGuardCalls=0; $script:FixtureAbiCalls=0
function Assert-GameClosed {
    $script:FixtureGuardCalls++
    if($script:FixtureCase -eq 'running' -or ($script:FixtureCase -eq 'launch-race' -and $script:FixtureGuardCalls -ge 4)){
        throw 'The game is running (simulated fixture boundary).'
    }
}
function Invoke-Native([string]$program,[string[]]$arguments){
    $entry=[pscustomobject]@{program=$program;arguments=$arguments}
    Add-Content -LiteralPath (Join-Path $PSScriptRoot 'calls.jsonl') -Value ($entry | ConvertTo-Json -Compress)
    if($program -eq 'dotnet'){
        if(-not(Test-Path -LiteralPath (Join-Path $paths.Game 'BepInEx/byzantine-install.lock'))){throw 'ABI ran without shared lock.'}
        $script:FixtureAbiCalls++
        $at=[Array]::IndexOf($arguments,'--json');$report=$arguments[$at+1]
        $label=[IO.Path]::GetFileNameWithoutExtension($report)
        $failure=($script:FixtureCase -eq 'candidate-abi-fail' -and $label -eq 'abi-candidate-explicit') -or
            ($script:FixtureCase -eq 'whole-candidate-fail' -and $label -eq 'abi-candidate-whole') -or
            ($script:FixtureCase -eq 'after-assembly-fail' -and $label -eq 'abi-after-assembly') -or
            ($script:FixtureCase -eq 'after-metadata-fail' -and $label -eq 'abi-after-metadata') -or
            ($script:FixtureCase -eq 'baseline-abi-fail' -and $label -eq 'abi-baseline') -or
            ($script:FixtureCase -eq 'backup-drift' -and $label -eq 'abi-after-assembly')
        if($script:FixtureCase -eq 'prewrite-environment-race' -and $label -eq 'abi-candidate-explicit'){
            [IO.File]::WriteAllText((Join-Path $paths.Config 'Other.cfg'),'outside owner changed protected input')
        }
        if($script:FixtureCase -eq 'postwrite-environment-race' -and $label -eq 'abi-after-assembly'){
            [IO.File]::WriteAllText((Join-Path $paths.Config 'Other.cfg'),'outside owner changed protected input')
        }
        if($script:FixtureCase -eq 'candidate-input-race' -and $label -eq 'abi-candidate-explicit'){
            [IO.File]::WriteAllText($plan.dll,'changed candidate after validation')
        }
        if(($script:FixtureCase -eq 'producer-input-race' -and $label -eq 'abi-candidate-explicit') -or
           ($script:FixtureCase -eq 'producer-postwrite-race' -and $label -eq 'abi-after-assembly')){
            $check=Get-Content -LiteralPath $plan.requiredChecks[0].path -Raw | ConvertFrom-Json
            [IO.File]::WriteAllText($check.producer[0].path,'changed test producer after validation')
        }
        if($script:FixtureCase -eq 'backup-drift' -and $label -eq 'abi-after-assembly'){
            [IO.File]::WriteAllText((Join-Path $backup 'ByzantineUnits.dll'),'corrupted recovery input')
        }
        if($label -eq 'abi-after-assembly'){
            $checkpoint=Get-Content -LiteralPath (Join-Path $backup 'transaction.json') -Raw | ConvertFrom-Json
            if($checkpoint.state -ne 'WRITING' -or $checkpoint.lastCompletedStage -ne 'assembly-written'){throw 'Durable recovery checkpoint missing after payload write.'}
        }
        $explicit=$arguments -contains '--plugin'
        $plugins=@()
        if($explicit){$plugins+=@([pscustomobject]@{Path=$plan.dll;Sha256=Get-Sha $plan.dll;Status='OK'})}
        else{
            foreach($file in Get-ChildItem -LiteralPath $paths.Plugins -Recurse -File -Filter '*.dll'){
                if($file.FullName -like '*\000shcdese\*'){continue}
                $plugins+=@([pscustomobject]@{Path=$file.FullName.Substring($paths.Game.Length+1).Replace('\','/');Sha256=Get-Sha $file.FullName;Status='OK'})
            }
        }
        $abiReport=[pscustomobject]@{Summary=[pscustomobject]@{Targets=$plugins.Count;Broken=[int]$failure;Errors=[int]$failure};Plugins=$plugins;
            SeSha256=Get-Sha (Join-Path $paths.Plugins '000shcdese/SHCDESE.dll');
            NativeSha256=Get-Sha (Join-Path $paths.Game 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll')}
        if($script:FixtureCase -eq 'native-skipped'){$abiReport.NativeSha256=$null}
        if($script:FixtureCase -eq 'zero-targets'){$abiReport.Summary.Targets=0}
        if($script:FixtureCase -eq 'missing-target'){$abiReport.Plugins=@($plugins | Where-Object {$_.Path -notlike '*ByzantineUnits.dll'})}
        [IO.File]::WriteAllText($report,($abiReport | ConvertTo-Json -Depth 8))
        return [pscustomobject]@{ExitCode=$(if($failure){2}else{0});Output=$(if($failure){'FAIL: fixture broken plugin'}else{'PASS: fixture assemblies link; controlled ABI verdict'})}
    }
    & $script:FixtureNative $program $arguments
}
'''

CURRENCY = r'''
function Test-ScriptExtenderCurrency([string]$GamePath){
    [pscustomobject]@{passed=($script:FixtureCase -ne 'outdated');reason='fixture outdated dependency';installedVersion='2.14.1';
        installedSha256=Get-Sha (Join-Path $GamePath 'BepInEx/plugins/000shcdese/SHCDESE.dll')}
}
'''


def fixture(case):
    repo = ROOT / case / 'repo'
    units = repo / 'runtime' / 'units'
    game = ROOT / case / 'game'
    candidate = ROOT / case / 'candidate'
    units.mkdir(parents=True)
    (units / 'backups').mkdir()
    shutil.copyfile(REPO / 'runtime/units/install_fire_stream_incident.ps1', units / 'install_fire_stream_incident.ps1')
    common = (REPO / 'runtime/units/common.ps1').read_text(encoding='utf-8-sig')
    write(units / 'common.ps1', common + '\n' + STUBS)
    write(units / 'fixture-case.txt', case)
    write(repo / 'tools/dependencies/check_script_extender.ps1', CURRENCY)
    write(repo / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll', 'fake ABI tool, verdict controlled in fixture')
    lock = repo / 'tools/game_install/install_lock.py'
    lock.parent.mkdir(parents=True)
    shutil.copyfile(REPO / 'tools/game_install/install_lock.py', lock)
    target = game / 'BepInEx/plugins/ByzantineUnits'
    write(target / 'ByzantineUnits.dll', 'previous troop binary')
    write(target / 'info.json', '{"version":"0.1.58"}')
    write(target / 'units/Hoplite/page0.png', 'protected art')
    write(game / 'BepInEx/plugins/Other/Other.dll', 'protected plugin')
    write(game / 'BepInEx/plugins/000shcdese/SHCDESE.dll', 'fixture current SE')
    write(game / 'BepInEx/config/ByzantineUnits.cfg', 'protected own config')
    write(game / 'BepInEx/config/Other.cfg', 'protected other config')
    write(game / 'BepInEx/core/BepInEx.dll', 'protected core')
    write(game / 'Stronghold Crusader Definitive Edition_Data/Managed/game.dll', 'protected game assembly')
    write(game / 'Stronghold Crusader Definitive Edition_Data/Managed/data.txt', 'protected managed sidecar')
    write(game / 'CrusaderDE.dll', 'protected native')
    write(game / 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll', 'protected native canonical')
    write(game / 'winhttp.dll', 'protected bootstrap')
    write(candidate / 'ByzantineUnits.dll', 'new troop binary')
    write(candidate / 'info.json', '{"version":"0.1.59"}')
    descriptor = repo / 'runtime/units/fire-stream-incident-release.json'
    save(descriptor, dict(requiredScenarios={name: ['fixture-' + name] for name in NAMES}))
    subprocess.run(['git', '-C', str(repo), 'init', '-q'], check=True)
    committed_paths = ['runtime/units/install_fire_stream_incident.ps1', 'runtime/units/common.ps1',
                       'runtime/units/fire-stream-incident-release.json', 'tools/dependencies/check_script_extender.ps1',
                       'tools/game_install/install_lock.py']
    subprocess.run(['git', '-C', str(repo), 'add', '--'] + committed_paths, check=True, capture_output=True)
    subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Offline Fixture', '-c', 'user.email=fixture@example.invalid',
                    'commit', '-q', '-m', 'Offline committed installer fixture'], check=True, capture_output=True)
    source = subprocess.run(['git', '-C', str(repo), 'rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
    exported_descriptor = candidate / 'fire-stream-incident-release.json'
    shutil.copyfile(descriptor, exported_descriptor)
    se_hash = sha(game / 'BepInEx/plugins/000shcdese/SHCDESE.dll')
    candidate_hash = sha(candidate / 'ByzantineUnits.dll')
    baseline_hash = sha(target / 'ByzantineUnits.dll')
    save(units / 'installed.json', dict(version='0.1.58', sourceCommit='b' * 40, installedAt='fixture',
        scriptExtender='2.14.1', builtFrom='fixture baseline', buildFolder=str(candidate), gameStarted=False, files=[]))
    environment = candidate / 'environment.json'
    save(environment, MOD.environment(game))
    scope = candidate / 'compiled-scope.json'
    save(scope, dict(baselineSha256=baseline_hash, candidateSha256=candidate_hash))
    gates = []
    for name in NAMES:
        raw = candidate / (name + '.log')
        write(raw, 'PASS controlled fixture ' + name)
        producer = candidate / (name + '-producer.dll')
        write(producer, 'controlled fixture producer ' + name)
        path = candidate / (name + '.json')
        save(path, dict(schema='fire-release-check/1', name=name, passed=True,
            candidateSha256=candidate_hash, sourceCommit=source, scriptExtenderSha256=se_hash,
            producer=[dict(path=str(producer), sha256=sha(producer))], command=['dotnet', str(producer)], exitCode=0,
            scenarios=[dict(name='fixture-' + name, passed=True)], raw=dict(path=str(raw), sha256=sha(raw))))
        gates.append(dict(name=name, path=str(path), sha256=sha(path)))
    review = candidate / 'review.json'
    save(review, dict(schema='fire-independent-review/1', independent=True, approved=True, reviewer='fixture independent reviewer',
        candidateSha256=candidate_hash, sourceCommit=source, scriptExtenderSha256=se_hash, unresolvedBlockingFindings=[]))
    plan = dict(promotable=True, workingCandidate=False, offlineDependencyDiagnostic=False,
        sourceCommit=source, version='0.1.59', baselineVersion='0.1.58', source=str(candidate),
        dll=str(candidate / 'ByzantineUnits.dll'), info=str(candidate / 'info.json'), dllSha256=candidate_hash,
        infoSha256=sha(candidate / 'info.json'), baselineSha256=baseline_hash, baselineInfoSha256=sha(target / 'info.json'),
        baselineRecordSha256=sha(units / 'installed.json'), scriptExtender=dict(passed=True, installedSha256=se_hash),
        compiledScope=str(scope), compiledScopeSha256=sha(scope), requiredChecks=gates,
        independentReview=dict(path=str(review), sha256=sha(review)), environmentReceipt=dict(path=str(environment), sha256=sha(environment)),
        releaseDescriptor=dict(path=str(exported_descriptor), sha256=sha(exported_descriptor)),
        abiCheckSha256=sha(repo / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'))
    if case == 'missing-gate':
        plan['requiredChecks'] = gates[:-1]
    elif case == 'failed-scenario':
        rec = json.loads(pathlib.Path(gates[0]['path']).read_text())
        rec['scenarios'][0]['passed'] = False
        save(pathlib.Path(gates[0]['path']), rec)
        gates[0]['sha256'] = sha(gates[0]['path'])
    elif case == 'raw-drift':
        write(candidate / 'startup.log', 'modified raw test evidence')
    elif case == 'producer-drift':
        write(candidate / 'startup-producer.dll', 'modified test producer')
    elif case in ('missing-producer', 'scalar-producer', 'producer-path-type', 'producer-hash-type', 'nonzero-exit', 'empty-command'):
        rec = json.loads(pathlib.Path(gates[0]['path']).read_text())
        if case == 'missing-producer':
            del rec['producer']
        elif case == 'scalar-producer':
            rec['producer'] = rec['producer'][0]
        elif case == 'producer-path-type':
            rec['producer'][0]['path'] = 123
        elif case == 'producer-hash-type':
            rec['producer'][0]['sha256'] = 123
        elif case == 'nonzero-exit':
            rec['exitCode'] = 1
        else:
            rec['command'] = []
        save(pathlib.Path(gates[0]['path']), rec)
        gates[0]['sha256'] = sha(gates[0]['path'])
    elif case == 'missing-required-scenario':
        rec = json.loads(pathlib.Path(gates[0]['path']).read_text())
        rec['scenarios'] = [dict(name='unrelated invented startup test', passed=True)]
        save(pathlib.Path(gates[0]['path']), rec)
        gates[0]['sha256'] = sha(gates[0]['path'])
    elif case == 'installer-drift':
        with (units / 'install_fire_stream_incident.ps1').open('a') as f:
            f.write('\n# changed after commit\n')
    elif case == 'helper-drift':
        with (units / 'common.ps1').open('a') as f:
            f.write('\n# helper changed after commit\n')
    elif case == 'renamed-installer-drift':
        alias = units / 'other_installer.ps1'
        shutil.copyfile(units / 'install_fire_stream_incident.ps1', alias)
        with alias.open('a') as f:
            f.write('\n# renamed uncommitted installer invocation\n')
    elif case == 'unreviewed':
        rec = json.loads(review.read_text()); rec['approved'] = False
        save(review, rec); plan['independentReview']['sha256'] = sha(review)
    elif case == 'stale-environment':
        write(game / 'BepInEx/core/BepInEx.dll', 'changed core since build')
    elif case == 'added-environment-file':
        write(game / 'BepInEx/patchers/Added.dll', 'added post-build dependency')
    elif case == 'nonpromotable':
        plan['promotable'] = False
    elif case == 'diagnostic':
        plan['offlineDependencyDiagnostic'] = True
    elif case == 'working-candidate':
        plan['workingCandidate'] = True
    elif case == 'held-lock':
        p = subprocess.run(['py', '-3', str(lock), 'acquire', '--game', str(game), '--session', 'fixture other holder', '--purpose', 'test lock refusal'], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
    plan_path = candidate / 'plan.json'
    save(plan_path, plan)
    return repo, units, game, target, plan_path, plan


def check(case):
    repo, units, game, target, plan_path, plan = fixture(case)
    invoked = units / ('other_installer.ps1' if case == 'renamed-installer-drift' else 'install_fire_stream_incident.ps1')
    p = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', str(invoked),
                        '-PlanPath', str(plan_path), '-GamePath', str(game)], capture_output=True, text=True, encoding='utf-8', errors='replace')
    write(ROOT / case / 'stdout.log', p.stdout + '\n' + p.stderr)
    calls = [json.loads(row) for row in (units / 'calls.jsonl').read_text().splitlines()] if (units / 'calls.jsonl').exists() else []
    abi = [row['arguments'] for row in calls if row['program'] == 'dotnet']
    lock_exists = (game / 'BepInEx/byzantine-install.lock').exists()
    assert lock_exists == (case == 'held-lock'), (case, 'lock release error', p.stdout, p.stderr)
    backups = list((units / 'backups').glob('*'))
    if case == 'success':
        assert p.returncode == 0 and sha(target / 'ByzantineUnits.dll') == plan['dllSha256'], (case, p.stdout, p.stderr)
        assert len(abi) == 5 and '--env' in abi[1] and '--plugin' not in abi[1] and '--plugin' in abi[2] and '--env' in abi[2], abi
        assert all('--native' in row for row in abi), abi
        journal = (game / 'BepInEx/byzantine-install-journal.jsonl').read_text()
        assert 'BEGIN Fire Siphoner' in journal and 'INSTALLED Fire Siphoner' in journal, journal
        assert json.loads((backups[0] / 'transaction.json').read_text())['state'] == 'INSTALLED / AUTHOR QA PENDING'
    else:
        assert p.returncode != 0, (case, 'must refuse', p.stdout, p.stderr)
        if case in ('producer-path-type', 'producer-hash-type'):
            assert 'producer entry must contain string path and sha256' in p.stdout + p.stderr
        if case in ('launch-race', 'backup-drift'):
            assert sha(target / 'ByzantineUnits.dll') == plan['dllSha256']
            assert json.loads((backups[0] / 'transaction.json').read_text())['state'] == 'ROLLBACK_REQUIRED'
        else:
            assert sha(target / 'ByzantineUnits.dll') == plan['baselineSha256'], (case, 'baseline not retained/restored', p.stdout, p.stderr)
            assert sha(target / 'info.json') == plan['baselineInfoSha256'], (case, 'metadata not retained/restored')
            assert sha(units / 'installed.json') == plan['baselineRecordSha256'], (case, 'receipt not retained/restored')
        if case in ('after-assembly-fail', 'after-metadata-fail'):
            assert json.loads((backups[0] / 'transaction.json').read_text())['state'] == 'FAILED / RESTORED'
            assert any('abi-rollback-' in ' '.join(row) for row in abi), abi
    assert (game / 'BepInEx/config/ByzantineUnits.cfg').read_text() == 'protected own config'
    assert (target / 'units/Hoplite/page0.png').read_text() == 'protected art'
    print('PASS fixture installer ' + case)
    return dict(case=case, passed=True, exitCode=p.returncode, abiCalls=len(abi))


if __name__ == '__main__':
    cases = ['success', 'running', 'held-lock', 'installer-drift', 'renamed-installer-drift', 'helper-drift', 'missing-gate', 'failed-scenario', 'raw-drift', 'missing-required-scenario', 'unreviewed',
             'producer-drift', 'missing-producer', 'scalar-producer', 'producer-path-type', 'producer-hash-type',
             'nonzero-exit', 'empty-command', 'producer-input-race', 'producer-postwrite-race',
             'stale-environment', 'added-environment-file', 'nonpromotable', 'diagnostic', 'working-candidate', 'outdated',
             'baseline-abi-fail', 'whole-candidate-fail', 'candidate-abi-fail', 'prewrite-environment-race', 'candidate-input-race',
             'after-assembly-fail', 'after-metadata-fail', 'postwrite-environment-race', 'launch-race', 'backup-drift',
             'native-skipped', 'zero-targets', 'missing-target']
    results = [check(case) for case in cases]
    save(ROOT / 'results.json', dict(schema='fire-installer-fixture/1', cases=len(results), results=results,
        limits='Process state, currency/network and ABI verdicts stubbed; real Git provenance, lock/journal and production transaction executed in fake game only.'))
    print(f'PASS {len(results)} installer transaction fixtures; evidence: {ROOT}')
