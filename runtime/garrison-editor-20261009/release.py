"""One-file diagnostic release from committed source; never starts/controls the game."""
import argparse, io, json, shutil, subprocess, sys, tarfile
from pathlib import Path

REL = 'runtime/garrison-editor-20261009'
INPUTS = ('DiagnosticsTool.csproj', 'Program.cs', 'recipe.json', 'TraceProbe.csproj', 'TraceProbe.cs', 'release.py', 'collect.py', 'README.md', 'CHANGELOG.md', 'INCIDENT.md')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('build', 'install'))
    ap.add_argument('--game', required=True); ap.add_argument('--source-ref'); ap.add_argument('--baseline'); ap.add_argument('--out'); ap.add_argument('--plan'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(); repo = Path.cwd().resolve(); game = Path(a.game).resolve()
    sys.path.insert(0, str(repo / 'runtime/combat-audio/quarantine'))
    import transaction as q
    q.require_tools(repo)
    if q.run(['git', 'status', '--porcelain', '--', REL]).stdout.strip(): raise RuntimeError('Commit diagnostic source first')
    if a.mode == 'build':
        ref = q.run(['git', 'rev-parse', a.source_ref + '^{commit}']).stdout.strip()
        stage = Path(a.out).resolve(); stage.mkdir(parents=True, exist_ok=False)
        frozen = stage / 'src'; frozen.mkdir()
        archive = subprocess.check_output(['git', 'archive', ref, REL])
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar: tar.extractall(frozen, filter='data')
        source = frozen / REL
        bindings = {name: q.source_binding(repo, ref, REL + '/' + name, source / name) for name in INPUTS}
        recipe = json.loads((source / 'recipe.json').read_text())
        baseline = Path(a.baseline).resolve()
        if q.sha(baseline) != recipe['beforeSHA256'] or q.sha(game / recipe['target']) != recipe['beforeSHA256']: raise RuntimeError('Baseline changed')
        saved = stage / 'before.dll'; shutil.copy2(baseline, saved)
        bundle = stage / 'bundle'; bundle.mkdir(); candidate = bundle / 'StrongholdStaticPreview.dll'
        q.run(['dotnet', 'build', source / 'DiagnosticsTool.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'tool-build.log')
        tool = source / 'bin/Release/net9.0/DiagnosticsTool.dll'
        command = ['dotnet', tool, 'patch', game, saved, candidate, source / 'recipe.json', stage / 'scope.json']
        q.run(command, stage / 'patch.log'); command[2] = 'test'; command[-1] = stage / 'test-scope.json'; q.run(command, stage / 'tests.log')
        q.run(['dotnet', 'build', source / 'TraceProbe.csproj', '-c', 'Release', '-nologo', '-v', 'q', '-p:GameDir=' + str(game)], stage / 'probe-build.log')
        q.run([source / 'bin/Release/net481/TraceProbe.exe', game, candidate], stage / 'probe.log')
        sdk = repo / 'tools/abi/SdkSmoke/bin/Release/net481/SdkSmoke.exe'
        q.run([sdk, game, game / 'BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll'], stage / 'sdk-smoke.log')
        currency = q.currency(repo, game, stage / 'currency-build.json')
        before_abi = q.abi(repo, game, stage / 'abi-before.log')
        candidate_abi = q.abi(repo, game, stage / 'abi-candidate.log', bundle)
        row = {'source': candidate.name, 'target': recipe['target'], 'sha256': q.sha(candidate), 'replaces': recipe['beforeSHA256'], 'version': recipe['afterVersion'], 'sourceCommit': ref}
        q.write(bundle / 'new-files.json', [row])
        q.write(stage / 'plan.json', {'schema': 'garrison_click_plan/1', 'sourceCommit': ref, 'sourceBindings': bindings, 'recipe': recipe, 'file': row, 'scope': json.loads((stage / 'scope.json').read_text()), 'dependencyCurrency': currency, 'beforeABI': before_abi, 'candidateABI': candidate_abi, 'sdkSHA256': q.sha(game / 'BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll'), 'tests': (stage / 'tests.log').read_text().splitlines(), 'probe': (stage / 'probe.log').read_text().splitlines()})
        print('BUILD PASS: committed one-method diagnostic, actual helper/protected path checks, SDK events, current SE and whole candidate ABI.')
        return
    stage = Path(a.plan).resolve().parent; plan = json.loads(Path(a.plan).read_text()); source = stage / 'src' / REL
    for name in INPUTS:
        if q.source_binding(repo, plan['sourceCommit'], REL + '/' + name, source / name) != plan['sourceBindings'][name]: raise RuntimeError('Frozen source drift')
    recipe = json.loads((source / 'recipe.json').read_text())
    if recipe != plan['recipe']: raise RuntimeError('Recipe changed')
    candidate = stage / 'bundle/StrongholdStaticPreview.dll'
    if q.sha(candidate) != plan['file']['sha256'] or q.sha(game / recipe['target']) != recipe['beforeSHA256']: raise RuntimeError('Candidate/live baseline drift')
    if json.loads((stage / 'bundle/new-files.json').read_text()) != [plan['file']]: raise RuntimeError('Install manifest changed')
    if q.sha(game / 'BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll') != plan['sdkSHA256']: raise RuntimeError('SDK changed; rebuild')
    current = q.currency(repo, game, stage / 'currency-promote.json')
    if current['installedSha256'] != plan['dependencyCurrency']['installedSha256']: raise RuntimeError('SE changed; rebuild')
    tool = source / 'bin/Release/net9.0/DiagnosticsTool.dll'
    # Rebuild verifier from the checked committed export, not a replaceable staging executable.
    q.run(['dotnet', 'build', source / 'DiagnosticsTool.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'verify-build.log')
    q.run(['dotnet', tool, 'verify', game, stage / 'before.dll', candidate, source / 'recipe.json', stage / 'fresh-scope.json'], stage / 'verify.log')
    q.abi(repo, game, stage / 'abi-promote.log')
    command = [sys.executable, repo / 'tools/abi/install_abi_migration.py', '--game', game, '--bundle', stage / 'bundle', '--receipt-dir', stage / 'install-receipts']
    if a.dry_run: command.append('--dry-run')
    q.run(command, stage / ('install-dry.log' if a.dry_run else 'install.log'))
    print((stage / ('install-dry.log' if a.dry_run else 'install.log')).read_text().splitlines()[-3:])

if __name__ == '__main__': main()
