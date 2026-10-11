"""Committed one-file durable SDK owner. Never launches the game."""
import argparse, io, json, shutil, subprocess, sys, tarfile
from pathlib import Path

REL = 'runtime/garrison-lifetime-fix-20261011'
OWN = ('ProbeTool.csproj', 'Program.cs', 'recipe.json', 'PersistentOwner.csproj', 'PersistentOwner.cs', 'LifecycleReplay.csproj', 'LifecycleReplay.cs', 'release.py', 'README.md', 'INCIDENT.md', 'CHANGELOG.md')
EXTRA = tuple('runtime/garrison-editor-20261011/' + name for name in ('ConsumerAudit.csproj', 'ConsumerAudit.cs', 'RuntimeProbe.csproj', 'RuntimeProbe.cs'))
INPUTS = tuple(REL + '/' + name for name in OWN) + EXTRA

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('build', 'install')); ap.add_argument('--game', required=True); ap.add_argument('--source-ref'); ap.add_argument('--baseline'); ap.add_argument('--out'); ap.add_argument('--plan'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(); repo = Path.cwd().resolve(); game = Path(a.game).resolve()
    sys.path.insert(0, str(repo / 'runtime/combat-audio/quarantine'))
    import transaction as q
    q.require_tools(repo)
    if q.run(['git', 'status', '--porcelain', '--', *INPUTS]).stdout.strip(): raise RuntimeError('Commit scoped source first; reused test inputs must remain clean')
    if a.mode == 'build':
        ref = q.run(['git', 'rev-parse', a.source_ref + '^{commit}']).stdout.strip()
        stage = Path(a.out).resolve(); stage.mkdir(parents=True, exist_ok=False)
        frozen = stage / 'src'; frozen.mkdir()
        archive = subprocess.check_output(['git', 'archive', ref, *INPUTS])
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar: tar.extractall(frozen, filter='data')
        source = frozen / REL; old = frozen / 'runtime/garrison-editor-20261011'
        bindings = {path: q.source_binding(repo, ref, path, frozen / path) for path in INPUTS}
        recipe = json.loads((source / 'recipe.json').read_text(encoding='utf-8-sig'))
        baseline = Path(a.baseline).resolve()
        if q.sha(baseline) != recipe['beforeSHA256'] or q.sha(game / recipe['target']) != recipe['beforeSHA256']: raise RuntimeError('Actual SDK baseline changed')
        saved = stage / 'before.dll'; shutil.copy2(baseline, saved)
        bundle = stage / 'bundle'; bundle.mkdir(); candidate = bundle / 'ByzantineSdk.dll'
        currency = q.currency(repo, game, stage / 'currency-build.json')
        for project in ('PersistentOwner', 'ProbeTool', 'LifecycleReplay'):
            q.run(['dotnet', 'build', source / (project + '.csproj'), '-c', 'Release', '-nologo', '-v', 'q', '-p:GameDir=' + str(game), '-p:SdkPath=' + str(saved)], stage / (project + '-build.log'))
        tool = source / 'bin/Release/net9.0/ProbeTool.dll'; helper = source / 'bin/Release/net481/PersistentOwner.dll'
        command = ['dotnet', tool, 'patch', game, saved, candidate, helper, source / 'recipe.json', stage / 'scope.json']
        q.run(command, stage / 'patch.log'); command[2] = 'test'; command[-1] = stage / 'test-scope.json'; q.run(command, stage / 'scope-tests.log')
        for mode, dll in (('baseline', saved), ('candidate', candidate)):
            # Controlled boundaries are replaced only in NON-DEPLOYABLE fixtures.
            fixture = stage / (mode + '-fixture.dll')
            fixture_input = stage / (mode + '-fixture-input.dll'); shutil.copy2(dll, fixture_input)
            q.run(['dotnet', tool, 'fixture', game, saved, fixture_input, helper, source / 'recipe.json', fixture], stage / ('fixture-' + mode + '.log'))
            result = subprocess.run([str(source / 'bin/Release/net481/LifecycleReplay.exe'), str(game), str(fixture)], capture_output=True, text=True)
            (stage / ('lifecycle-' + mode + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
            if mode == 'baseline':
                if result.returncode != 1 or 'BASELINE_RED TRANSIENT_SHELL_DESTROYED_SDK_HOOKS' not in result.stdout: raise RuntimeError('Captured SDK did not reproduce the exact lifecycle failure')
            elif result.returncode != 0 or 'CANDIDATE_GREEN' not in result.stdout: raise RuntimeError('Candidate production lifecycle regression failed')
        for project in ('ConsumerAudit', 'RuntimeProbe'):
            q.run(['dotnet', 'build', old / (project + '.csproj'), '-c', 'Release', '-nologo', '-v', 'q', '-p:GameDir=' + str(game)], stage / (project + '-build.log'))
        q.run(['dotnet', old / 'bin/Release/net9.0/ConsumerAudit.dll', game, recipe['beforeSHA256'], stage / 'consumer-audit.json'], stage / 'consumer-audit.log')
        for mode, dll in (('before', saved), ('candidate', candidate)):
            q.run([old / 'bin/Release/net481/RuntimeProbe.exe', game, dll, 'candidate'], stage / ('mapper-' + mode + '.log'))
        q.run([repo / 'tools/abi/SdkSmoke/bin/Release/net481/SdkSmoke.exe', game, candidate], stage / 'sdk-smoke.log')
        before_abi = q.abi(repo, game, stage / 'abi-before.log'); candidate_abi = q.abi(repo, game, stage / 'abi-candidate.log', bundle)
        row = {'source': candidate.name, 'target': recipe['target'], 'sha256': q.sha(candidate), 'replaces': recipe['beforeSHA256'], 'version': recipe['afterVersion'], 'sourceCommit': ref}
        q.write(bundle / 'new-files.json', [row])
        logs = ('scope-tests', 'lifecycle-baseline', 'lifecycle-candidate', 'mapper-before', 'mapper-candidate', 'sdk-smoke')
        q.write(stage / 'plan.json', {'schema': 'garrison_durable_owner_plan/1', 'sourceCommit': ref, 'sourceBindings': bindings, 'recipe': recipe, 'file': row, 'scope': json.loads((stage / 'scope.json').read_text()), 'dependencyCurrency': currency, 'beforeABI': before_abi, 'candidateABI': candidate_abi, 'consumerAudit': json.loads((stage / 'consumer-audit.json').read_text()), 'tests': {name: (stage / (name + '.log')).read_text().splitlines() for name in logs}, 'coverage': 'Actual SDK CLR lifecycle/owner and SE library event bodies with controlled detour construction, native initializer/transaction disposal and Unity host allocation. Real Unity dispatch/native detachment/save/load/gameplay and author acceptance unproven. Prior static API hook/subscription cleanup gaps preserved; no hot reload/external unload support.'})
        print('BUILD PASS: committed durable SDK owner, captured baseline RED/candidate GREEN, exact original API/initializer/cleanup operations, current consumers/SE and whole candidate ABI.')
        return
    stage = Path(a.plan).resolve().parent; plan = json.loads(Path(a.plan).read_text()); frozen = stage / 'src'; source = frozen / REL; old = frozen / 'runtime/garrison-editor-20261011'
    for path in INPUTS:
        if q.source_binding(repo, plan['sourceCommit'], path, frozen / path) != plan['sourceBindings'][path]: raise RuntimeError('Frozen source drift')
    recipe = json.loads((source / 'recipe.json').read_text(encoding='utf-8-sig'))
    if recipe != plan['recipe']: raise RuntimeError('Recipe drift')
    candidate = stage / 'bundle/ByzantineSdk.dll'; helper = source / 'bin/Release/net481/PersistentOwner.dll'
    if q.sha(candidate) != plan['file']['sha256'] or q.sha(helper) != plan['scope']['helperSHA256'] or q.sha(game / recipe['target']) != recipe['beforeSHA256']: raise RuntimeError('Candidate/helper/live SDK drift')
    if json.loads((stage / 'bundle/new-files.json').read_text()) != [plan['file']]: raise RuntimeError('Install manifest drift')
    current = q.currency(repo, game, stage / 'currency-promote.json')
    if current['installedSha256'] != plan['dependencyCurrency']['installedSha256']: raise RuntimeError('SE changed; rebuild')
    q.run(['dotnet', 'build', source / 'ProbeTool.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'verify-build.log')
    q.run(['dotnet', source / 'bin/Release/net9.0/ProbeTool.dll', 'verify', game, stage / 'before.dll', candidate, helper, source / 'recipe.json', stage / 'fresh-scope.json'], stage / 'verify.log')
    q.run(['dotnet', 'build', old / 'ConsumerAudit.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'consumer-promote-build.log')
    q.run(['dotnet', old / 'bin/Release/net9.0/ConsumerAudit.dll', game, recipe['beforeSHA256'], stage / 'consumer-promote.json'], stage / 'consumer-promote.log')
    if json.loads((stage / 'consumer-promote.json').read_text()) != plan['consumerAudit']: raise RuntimeError('SDK consumer graph/bytes changed; rebuild/review')
    q.abi(repo, game, stage / 'abi-promote.log')
    command = [sys.executable, repo / 'tools/abi/install_abi_migration.py', '--game', game, '--bundle', stage / 'bundle', '--receipt-dir', stage / 'install-receipts']
    if a.dry_run: command.append('--dry-run')
    q.run(command, stage / ('install-dry.log' if a.dry_run else 'install.log'))
    print((stage / ('install-dry.log' if a.dry_run else 'install.log')).read_text().splitlines()[-3:])

if __name__ == '__main__': main()
