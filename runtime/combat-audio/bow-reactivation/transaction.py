"""Restore only the explicitly reopened bow rotation; never launches the game."""
import argparse, datetime, hashlib, io, json, re, shutil, subprocess, sys, tarfile
from pathlib import Path

REL = 'runtime/combat-audio/bow-reactivation'
CONFIG = 'BepInEx/config/ByzantineCombatAudio.cfg'
BANK = 'BepInEx/plugins/ByzantineCombatAudio/BowShots.dat'
OWNED = {CONFIG, BANK}
INPUTS = ['recipe.json', 'BowProbe.csproj', 'BowProbe.cs', 'transaction.py', 'test_transaction.py', 'README.md', 'CHANGELOG.md']
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')
def within(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()): raise RuntimeError('Path escapes root')
    return path
def config_bytes(raw):
    if not re.search(rb'(?m)^SwordImpactCustomPercent\s*=\s*0\r?$', raw): raise RuntimeError('Sword effects are not quarantined')
    if not re.search(rb'(?m)^NonfatalMeleeHurtPercent\s*=\s*10\r?$', raw): raise RuntimeError('Hurt exception changed')
    result, count = re.subn(rb'(?m)^(BowCustomRotation\s*=\s*)false(?=\r?$)', lambda m: m.group(1) + b'true', raw)
    if count != 1: raise RuntimeError('Unexpected bow setting')
    return result
def helpers(repo):
    sys.path.insert(0, str(repo / 'runtime/combat-audio/quarantine'))
    import transaction as quarantine
    return quarantine
def require_tools(repo, q):
    q.require_tools(repo)
    dirty = q.run(['git', '-C', repo, 'status', '--porcelain', '--', REL]).stdout.strip()
    if dirty: raise RuntimeError('Commit bow deployment inputs first: ' + dirty)
def guard_recipe(game, recipe, before_config=True):
    if sha(within(game, recipe['plugin'])) != recipe['pluginSHA256']: raise RuntimeError('Installed bow plugin changed')
    for path in recipe['remainAbsent']:
        if within(game, path).exists(): raise RuntimeError('Other sound bank is active: ' + path)
    if before_config and sha(within(game, CONFIG)) != recipe['beforeConfigSHA256']: raise RuntimeError('Current config changed')
def apply_files(game, candidates, backup, before, validate, copy=shutil.copy2):
    """Attempted writes are included before copy: partial-write errors restore too."""
    attempted = []
    try:
        for relative, source in candidates.items():
            target = within(game, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            attempted.append(relative)
            copy(source, target)
        validate()
    except BaseException:
        for relative in reversed(attempted):
            target = within(game, relative)
            if before[relative] is None:
                if target.exists():
                    withdrawn = within(backup, 'failed/' + relative)
                    withdrawn.parent.mkdir(parents=True, exist_ok=True)
                    target.replace(withdrawn)
            else:
                shutil.copy2(within(backup, 'before/' + relative), target)
        raise
def build(a, repo, game, q):
    require_tools(repo, q)
    commit = q.run(['git', '-C', repo, 'rev-parse', a.source_ref + '^{commit}']).stdout.strip()
    stage = Path(a.out).resolve()
    if stage.exists(): raise RuntimeError('Use a fresh staging path')
    stage.mkdir(parents=True)
    frozen = stage / 'src'; frozen.mkdir()
    packed = subprocess.check_output(['git', '-C', str(repo), 'archive', commit, REL])
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive: archive.extractall(frozen, filter='data')
    source = frozen / REL
    bindings = {name: q.source_binding(repo, commit, REL + '/' + name, source / name) for name in INPUTS}
    recipe = json.loads((source / 'recipe.json').read_text())
    guard_recipe(game, recipe)
    if within(game, BANK).exists(): raise RuntimeError('Bow bank already present; inspect current state first')
    archived = within(game, recipe['bankArchive'])
    if sha(archived) != recipe['bankSHA256']: raise RuntimeError('Archived bow bank changed')
    shutil.copy2(archived, stage / 'BowShots.dat')
    (stage / 'ByzantineCombatAudio.cfg').write_bytes(config_bytes(within(game, CONFIG).read_bytes()))
    currency = q.currency(repo, game, stage / 'currency-build.json')
    abi = q.abi(repo, game, stage / 'abi-before.log')
    q.run([sys.executable, source / 'test_transaction.py'], stage / 'transaction-tests.log')
    q.run(['dotnet', 'build', source / 'BowProbe.csproj', '-c', 'Release', '-nologo', '-v', 'q'], stage / 'probe-build.log')
    probe = source / 'bin/Release/net481/BowProbe.exe'
    result = q.run([probe, game, stage / 'BowShots.dat'], stage / 'probe.log')
    plan = {'schema': 'byzantine_bow_reactivation_plan/1', 'sourceCommit': commit,
            'recipe': recipe, 'sourceBindings': bindings, 'dependencyCurrency': currency,
            'beforeABI': abi, 'probe': result.stdout.strip().splitlines(),
            'files': {CONFIG: {'before': sha(within(game, CONFIG)), 'after': sha(stage / 'ByzantineCombatAudio.cfg')},
                      BANK: {'before': None, 'after': recipe['bankSHA256']}}}
    write(stage / 'plan.json', plan)
    print('BUILD PASS: exact archived bow bank, byte-scoped config, installed production probe, current SE and whole ABI.')
def validate_stage(a, repo, game, q):
    require_tools(repo, q)
    plan_path = Path(a.plan).resolve(); stage = plan_path.parent
    plan = json.loads(plan_path.read_text())
    if set(plan['files']) != OWNED: raise RuntimeError('Unexpected write scope')
    source = stage / 'src' / REL
    for name in INPUTS:
        if q.source_binding(repo, plan['sourceCommit'], REL + '/' + name, source / name) != plan['sourceBindings'][name]: raise RuntimeError('Source binding changed')
    recipe = json.loads((source / 'recipe.json').read_text())
    if recipe != plan['recipe']: raise RuntimeError('Recipe drift')
    guard_recipe(game, recipe)
    candidates = {CONFIG: stage / 'ByzantineCombatAudio.cfg', BANK: stage / 'BowShots.dat'}
    for relative, row in plan['files'].items():
        target = within(game, relative)
        if (sha(target) if target.exists() else None) != row['before']: raise RuntimeError('Target drift: ' + relative)
        if sha(candidates[relative]) != row['after']: raise RuntimeError('Candidate drift: ' + relative)
    if candidates[CONFIG].read_bytes() != config_bytes(within(game, CONFIG).read_bytes()): raise RuntimeError('Config contains unrelated changes')
    if plan['files'][BANK]['after'] != recipe['bankSHA256']: raise RuntimeError('Wrong bank')
    return stage, plan, candidates
def install(a, repo, game, q):
    stage, plan, candidates = validate_stage(a, repo, game, q)
    guard, lock = q.modules(repo); guard.game_closed(); guard.no_other_installer()
    currency = q.currency(repo, game, stage / 'currency-promote.json')
    if currency['installedSha256'] != plan['dependencyCurrency']['installedSha256']: raise RuntimeError('Dependency changed; rebuild stage')
    before_abi = q.abi(repo, game, stage / 'abi-promote-before.log')
    if a.dry_run: print('INSTALL DRY RUN PASS: only bow bank/config; game closed, dependency/current hashes/ABI pass.'); return
    token = lock.acquire(game, 'Sol bow-only sound reactivation', 'Restore author-reopened bow rotation; other sound effects remain off')
    if not token: raise RuntimeError('Shared install lock held')
    stamp = datetime.datetime.now().astimezone().strftime('%Y%m%d-%H%M%S')
    backup = within(game, 'BepInEx/plugins_archive/bow-reactivation-' + stamp)
    try:
        guard.game_closed(); guard.no_other_installer()
        validate_stage(a, repo, game, q)
        protected = {k: v for k, v in q.inventory(game).items() if k not in OWNED}
        for relative, row in plan['files'].items():
            if row['before'] is not None:
                saved = within(backup, 'before/' + relative); saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(within(game, relative), saved)
                if sha(saved) != row['before']: raise RuntimeError('Backup mismatch')
        result = {}
        def validate():
            guard.game_closed()
            for relative, row in plan['files'].items():
                if sha(within(game, relative)) != row['after']: raise RuntimeError('Installed hash mismatch')
            guard_recipe(game, plan['recipe'], before_config=False)
            if {k: v for k, v in q.inventory(game).items() if k not in OWNED} != protected: raise RuntimeError('Protected files changed')
            result['abi'] = q.abi(repo, game, stage / 'abi-after.log')
            receipt = {'schema': 'byzantine_bow_reactivation_install/1', 'state': 'INSTALLED; author startup/listening pending',
                   'installedAt': datetime.datetime.now().astimezone().isoformat(), 'sourceCommit': plan['sourceCommit'],
                   'bundleVersion': plan['recipe']['bundleVersion'], 'pluginVersionUnchanged': '0.2.0',
                   'pluginSHA256Unchanged': plan['recipe']['pluginSHA256'], 'files': plan['files'],
                   'backup': backup.relative_to(game).as_posix(), 'protectedFiles': len(protected),
                   'dependencyCurrency': currency, 'beforeABI': before_abi, 'afterABI': result['abi'],
                   'probe': plan['probe'], 'hurtPercent': 10, 'swordImpactCustomPercent': 0,
                   'otherEffectsQuarantined': True, 'allDialoguePreserved': True, 'gameStartedOrControlled': False,
                   'rollback': 'transaction.py rollback --game <game> --receipt <receipt> --dry-run first; archives restored bow bank and returns only config to previous bytes'}
            write(Path(a.receipt).resolve(), receipt); write(backup / 'receipt.json', receipt)
        def safe_copy(source, target):
            guard.game_closed()
            return shutil.copy2(source, target)
        apply_files(game, candidates, backup, {k: v['before'] for k, v in plan['files'].items()}, validate, safe_copy)
        lock.journal(game, {'session': 'Sol bow-only sound reactivation', 'action': 'change',
                           'summary': 'Bow mixed rotation enabled; exact BowShots.dat restored. Hurt10%, all dialogue and other sound quarantine preserved.',
                           'receipt': Path(a.receipt).name, 'abicheck': result['abi']})
        print('INSTALLED: bow-only rotation; ' + result['abi'])
    finally: lock.release(game, token)
def rollback(a, repo, game, q):
    require_tools(repo, q)
    guard, lock = q.modules(repo); guard.game_closed(); guard.no_other_installer()
    receipt = json.loads(Path(a.receipt).read_text())
    if set(receipt['files']) != OWNED: raise RuntimeError('Unexpected rollback scope')
    backup = within(game, receipt['backup'])
    for relative, row in receipt['files'].items():
        if sha(within(game, relative)) != row['after']: raise RuntimeError('Rollback current hash mismatch')
        if row['before'] is not None and sha(within(backup, 'before/' + relative)) != row['before']: raise RuntimeError('Rollback backup mismatch')
    if a.dry_run: print('ROLLBACK DRY RUN PASS: exact bow-only two-file outputs and previous config verified.'); return
    token = lock.acquire(game, 'Sol bow-only rollback', 'Return bow rotation to quarantined state')
    if not token: raise RuntimeError('Shared lock held')
    try:
        protected = {k: v for k, v in q.inventory(game).items() if k not in OWNED}
        guard.game_closed()
        withdrawn = within(backup, 'withdrawn/' + BANK); withdrawn.parent.mkdir(parents=True, exist_ok=True)
        if withdrawn.exists(): raise RuntimeError('Rollback destination exists')
        within(game, BANK).replace(withdrawn)
        shutil.copy2(within(backup, 'before/' + CONFIG), within(game, CONFIG))
        if within(game, BANK).exists() or sha(within(game, CONFIG)) != receipt['files'][CONFIG]['before']: raise RuntimeError('Rollback output mismatch')
        if {k: v for k, v in q.inventory(game).items() if k not in OWNED} != protected: raise RuntimeError('Rollback protected files changed')
        abi = q.abi(repo, game, backup / 'rollback-abi.log')
        lock.journal(game, {'session': 'Sol bow-only rollback', 'action': 'change', 'summary': 'Bow bank archived and previous config restored; other files unchanged', 'abicheck': abi})
    finally: lock.release(game, token)
def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=['build', 'install', 'rollback'])
    parser.add_argument('--game', required=True); parser.add_argument('--source-ref'); parser.add_argument('--out')
    parser.add_argument('--plan'); parser.add_argument('--receipt'); parser.add_argument('--dry-run', action='store_true')
    a = parser.parse_args(); repo = Path.cwd().resolve(); game = Path(a.game).resolve(); q = helpers(repo)
    if a.mode == 'build' and not (a.source_ref and a.out): parser.error('build needs --source-ref and --out')
    if a.mode == 'install' and not (a.plan and a.receipt): parser.error('install needs --plan and --receipt')
    if a.mode == 'rollback' and not a.receipt: parser.error('rollback needs --receipt')
    {'build': build, 'install': install, 'rollback': rollback}[a.mode](a, repo, game, q)
if __name__ == '__main__': main()
