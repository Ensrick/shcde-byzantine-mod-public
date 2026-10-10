"""Preserve committed quiet-UI/audio quarantine over the approved art candidate.

Offline only. Original candidate and build record remain immutable evidence.
Compare the result against the real quiet baseline before preparing installation.
"""
import argparse, hashlib, io, json, shutil, subprocess, tarfile
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))

def run(args, log):
    p = subprocess.run(list(map(str, args)), cwd=R, capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    log.write_text(p.stdout + p.stderr, encoding='utf-8')
    assert p.returncode == 0, (str(log), p.stdout[-1200:], p.stderr[-1200:])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', type=Path, required=True)
    ap.add_argument('--quarantine-commit', required=True)
    ap.add_argument('--installed-receipt', type=Path, required=True)
    a = ap.parse_args()
    tool_ref = subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', str(H.relative_to(R) / Path(__file__).name)], cwd=R, text=True).strip()
    committed = subprocess.check_output(['git', 'show', tool_ref + ':' + (H.relative_to(R) / Path(__file__).name).as_posix()], cwd=R)
    assert committed.replace(b'\r\n', b'\n') == Path(__file__).read_bytes().replace(b'\r\n', b'\n'), 'uncommitted rebase tool'
    plan = read(a.plan); O = Path(plan['output']); game = Path(plan['game'])
    build = read(O / 'build.json'); original = Path(build['dll'])
    assert sha(original) == build['dllSha256']
    receipt = read(a.installed_receipt)
    target = 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
    row = next(r for r in receipt['newFiles'] if r['target'] == target)
    live = game / target
    assert sha(live).upper() == row['sha256'].upper(), 'quiet installed baseline changed'
    ref = subprocess.check_output(['git', 'rev-parse', a.quarantine_commit], cwd=R, text=True).strip()
    Q = O / ('quarantine_rebase_' + ref[:10]); Q.mkdir(exist_ok=False)
    rel = 'runtime/combat-audio/quarantine'
    archive = subprocess.check_output(['git', 'archive', '--format=tar', ref, '--', rel], cwd=R)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            assert (Q / 'src' / member.name).resolve().is_relative_to((Q / 'src').resolve())
        tar.extractall(Q / 'src', filter='data')
    src = Q / 'src' / rel
    shutil.copy2(live, Q / 'installed_quiet_baseline.dll')
    (Q / 'original_build.json').write_text(json.dumps(build, indent=2) + '\n')
    shutil.copy2(a.plan, Q / 'original_plan.json')
    recipe = read(src / 'units-quiet-recipe.json')
    assert recipe['BeforeSHA256'] == plan['baseline_dll_sha256']
    assert recipe['AfterVersion'] == row['version'] == '0.1.60.2'
    recipe.update(BeforeSHA256=sha(original), BeforeVersion=build['version'], AfterVersion=build['version'])
    recipe_path = Q / 'candidate-recipe.json'
    recipe_path.write_text(json.dumps(recipe, indent=2) + '\n')
    for project, extra, log in [
        ('QuarantineTool.csproj', [], 'tool-build.log'),
        ('quiet-ui/QuietUI.csproj', ['-p:GameDir=' + str(game)], 'helper-build.log')]:
        run(['dotnet', 'build', src / project, '-c', 'Release', '-nologo', '-v', 'q'] + extra, Q / log)
    run(['dotnet', 'run', '--project', src / 'quiet-ui/QuietUIChecks.csproj', '-c', 'Release'], Q / 'helper-checks.log')
    tool = src / 'bin/Release/net9.0/QuarantineTool.dll'
    helper = src / 'quiet-ui/bin/Release/net481/QuietUI.dll'
    candidate = Q / 'ByzantineUnits.dll'
    for mode in ('patch', 'test'):
        run(['dotnet', tool, mode, game, original, candidate, recipe_path, Q / (mode + '-scope.json'), helper], Q / (mode + '.log'))
    # The existing compiled preservation checker now compares quiet to quiet.
    run(['dotnet', 'build', H / 'checks/CompiledScope.csproj', '-c', 'Release', '-nologo', '-v', 'q', '-p:GameDir=' + str(game)], Q / 'appearance-scope-build.log')
    run(['dotnet', H / 'checks/bin/Release/net9.0/CompiledScope.dll', Q / 'installed_quiet_baseline.dll', candidate, Q / 'appearance-scope.json'], Q / 'appearance-scope.log')
    assert not read(Q / 'appearance-scope.json')['unexpectedDifferences']
    assert sha(live) == sha(Q / 'installed_quiet_baseline.dll'), 'live changed during offline rebase'
    sys_paths = [game / p for p in (
        'BepInEx/plugins/ByzantineCombatAudio/BowShots.dat',
        'BepInEx/plugins/ByzantineCombatAudio/ShieldHits.dat',
        'BepInEx/plugins/ByzantineUnits/ArmorOrders.dat',
        'BepInEx/plugins/ByzantinePreview/SpearAudio/SpearImpacts.dat')]
    assert not any(p.exists() for p in sys_paths), 'withdrawn sound pack restored'
    config = game / 'BepInEx/config/ByzantineCombatAudio.cfg'
    assert all(v in config.read_bytes() for v in (b'BowCustomRotation = false', b'SwordImpactCustomPercent = 0', b'NonfatalMeleeHurtPercent = 10'))
    build.update(dll=str(candidate), dllSha256=sha(candidate), baselineDllSha256=sha(live),
                 appearanceSourceCommit=build['sourceCommit'], sourceCommit=tool_ref,
                 quarantineSourceCommit=ref, originalBuildRecord=str(Q / 'original_build.json'),
                 quarantineRecipe=str(recipe_path), quarantineHelperSha256=sha(helper),
                 actualBaselineReceipt=str(a.installed_receipt.resolve()))
    plan['baseline_dll_sha256'] = sha(live)
    shutil.copy2(Q / 'appearance-scope.json', O / 'compiled_scope_corrected.json')
    (O / 'build.json').write_text(json.dumps(build, indent=2) + '\n')
    a.plan.write_text(json.dumps(plan, indent=2) + '\n')
    print('PASS quarantine-preserving offline rebase; no game writes:', sha(candidate), flush=True)

if __name__ == '__main__':
    main()
