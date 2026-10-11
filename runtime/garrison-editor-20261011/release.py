"""One-file SDK boundary diagnostics from committed source. Never launches the game."""
import argparse, io, json, shutil, subprocess, sys, tarfile
from pathlib import Path

REL = 'runtime/garrison-editor-20261011'
INPUTS = ('MapperProbeTool.csproj', 'Program.cs', 'recipe.json', 'RuntimeProbe.csproj', 'RuntimeProbe.cs', 'ConsumerAudit.csproj', 'ConsumerAudit.cs', 'release.py', 'collect.py', 'README.md', 'CHANGELOG.md', 'INCIDENT.md')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('build', 'install'))
    ap.add_argument('--game', required=True); ap.add_argument('--source-ref'); ap.add_argument('--baseline'); ap.add_argument('--out'); ap.add_argument('--plan'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(); repo = Path.cwd().resolve(); game = Path(a.game).resolve()
    sys.path.insert(0, str(repo / 'runtime/combat-audio/quarantine'))
    import transaction as q
    q.require_tools(repo)
    if q.run(['git', 'status', '--porcelain', '--', REL]).stdout.strip(): raise RuntimeError('Commit scoped diagnostic source first')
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
        if q.sha(baseline) != recipe['beforeSHA256'] or q.sha(game / recipe['target']) != recipe['beforeSHA256']: raise RuntimeError('Actual SDK baseline changed')
        saved = stage / 'before.dll'; shutil.copy2(baseline, saved)
        bundle = stage / 'bundle'; bundle.mkdir(); candidate = bundle / 'ByzantineSdk.dll'
        currency = q.currency(repo, game, stage / 'currency-build.json')
        q.run(['dotnet', 'build', source / 'MapperProbeTool.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'tool-build.log')
        tool = source / 'bin/Release/net9.0/MapperProbeTool.dll'
        command = ['dotnet', tool, 'patch', game, saved, candidate, source / 'recipe.json', stage / 'scope.json']
        q.run(command, stage / 'patch.log'); command[2] = 'test'; command[-1] = stage / 'test-scope.json'; q.run(command, stage / 'tests.log')
        q.run(['dotnet', 'build', source / 'RuntimeProbe.csproj', '-c', 'Release', '-nologo', '-v', 'q', '-p:GameDir=' + str(game)], stage / 'probe-build.log')
        probe = source / 'bin/Release/net481/RuntimeProbe.exe'
        q.run([probe, game, saved, 'baseline'], stage / 'probe-baseline.log')
        q.run([probe, game, candidate, 'candidate'], stage / 'probe-candidate.log')
        q.run(['dotnet', 'build', source / 'ConsumerAudit.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'consumer-build.log')
        audit = source / 'bin/Release/net9.0/ConsumerAudit.dll'
        q.run(['dotnet', audit, game, recipe['beforeSHA256'], stage / 'consumer-audit.json'], stage / 'consumer-audit.log')
        q.run([repo / 'tools/abi/SdkSmoke/bin/Release/net481/SdkSmoke.exe', game, candidate], stage / 'sdk-smoke.log')
        before_abi = q.abi(repo, game, stage / 'abi-before.log')
        candidate_abi = q.abi(repo, game, stage / 'abi-candidate.log', bundle)
        row = {'source': candidate.name, 'target': recipe['target'], 'sha256': q.sha(candidate), 'replaces': recipe['beforeSHA256'], 'version': recipe['afterVersion'], 'sourceCommit': ref}
        q.write(bundle / 'new-files.json', [row])
        q.write(stage / 'plan.json', {'schema': 'garrison_mapper_plan/1', 'sourceCommit': ref, 'sourceBindings': bindings, 'recipe': recipe, 'file': row, 'scope': json.loads((stage / 'scope.json').read_text()), 'dependencyCurrency': currency, 'beforeABI': before_abi, 'candidateABI': candidate_abi, 'consumerAudit': json.loads((stage / 'consumer-audit.json').read_text()), 'tests': (stage / 'tests.log').read_text().splitlines(), 'runtimeBaseline': (stage / 'probe-baseline.log').read_text().splitlines(), 'runtimeCandidate': (stage / 'probe-candidate.log').read_text().splitlines(), 'coverage': 'Actual production SDK instruction streams and CLR event forwarding with native/UI boundaries simulated. No startup/coexistence/live placement acceptance.'})
        print('BUILD PASS: committed SDK boundary diagnostics; original forwarding/result/error behavior, consumer guards, SDK reflection/events, current SE and whole candidate ABI.')
        return
    stage = Path(a.plan).resolve().parent; plan = json.loads(Path(a.plan).read_text()); source = stage / 'src' / REL
    for name in INPUTS:
        if q.source_binding(repo, plan['sourceCommit'], REL + '/' + name, source / name) != plan['sourceBindings'][name]: raise RuntimeError('Frozen source drift')
    recipe = json.loads((source / 'recipe.json').read_text())
    if recipe != plan['recipe']: raise RuntimeError('Recipe changed')
    candidate = stage / 'bundle/ByzantineSdk.dll'
    if q.sha(candidate) != plan['file']['sha256'] or q.sha(game / recipe['target']) != recipe['beforeSHA256']: raise RuntimeError('Candidate/live SDK baseline drift')
    if json.loads((stage / 'bundle/new-files.json').read_text()) != [plan['file']]: raise RuntimeError('Install manifest changed')
    current = q.currency(repo, game, stage / 'currency-promote.json')
    if current['installedSha256'] != plan['dependencyCurrency']['installedSha256']: raise RuntimeError('SE changed; rebuild')
    q.run(['dotnet', 'build', source / 'MapperProbeTool.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'verify-build.log')
    q.run(['dotnet', source / 'bin/Release/net9.0/MapperProbeTool.dll', 'verify', game, stage / 'before.dll', candidate, source / 'recipe.json', stage / 'fresh-scope.json'], stage / 'verify.log')
    q.run(['dotnet', 'build', source / 'ConsumerAudit.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'consumer-promote-build.log')
    q.run(['dotnet', source / 'bin/Release/net9.0/ConsumerAudit.dll', game, recipe['beforeSHA256'], stage / 'consumer-promote.json'], stage / 'consumer-promote.log')
    # Consumers may update safely elsewhere; a different contract/hash invalidates this reviewed stage.
    if json.loads((stage / 'consumer-promote.json').read_text()) != plan['consumerAudit']: raise RuntimeError('Actual SDK consumer graph/bytes changed; rebuild and review')
    q.abi(repo, game, stage / 'abi-promote.log')
    command = [sys.executable, repo / 'tools/abi/install_abi_migration.py', '--game', game, '--bundle', stage / 'bundle', '--receipt-dir', stage / 'install-receipts']
    if a.dry_run: command.append('--dry-run')
    q.run(command, stage / ('install-dry.log' if a.dry_run else 'install.log'))
    print((stage / ('install-dry.log' if a.dry_run else 'install.log')).read_text().splitlines()[-3:])

if __name__ == '__main__': main()
