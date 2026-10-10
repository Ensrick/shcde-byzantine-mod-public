"""Frozen four-PNG build and guarded promotion through the shared installer."""
import argparse, hashlib, importlib.util, io, json, shutil, subprocess, sys, tarfile
from pathlib import Path

REL = 'runtime/editor-spear-20261010'
REPO = Path(__file__).resolve().parents[2]
STATES = ('normal', 'hover', 'active', 'disabled')
INPUTS = [REL + '/' + name for name in ('render_states.py', 'checks.py', 'build.py', 'recipe.json', 'README.md', 'baseline/evidence.json')]
INPUTS += [REL + '/baseline/tab_' + s + '.png' for s in STATES]
INPUTS += ['runtime/units/tools/' + name for name in ('build_editor_menu_art.py', 'polish_tab_shield.py')]
INPUTS += ['runtime/units/art_sources/user_byzantine_shield_cutout.png']
INPUTS += ['runtime/units/assets/tab_' + s + '.png' for s in STATES]

def helpers():
    path = REPO / 'runtime/combat-audio/quarantine/transaction.py'
    spec = importlib.util.spec_from_file_location('deployment_helpers', path)
    q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
    return q

def source_binding(q, commit, rel, export):
    if Path(rel).suffix == '.png':
        raw = subprocess.check_output(['git', '-C', str(REPO), 'show', commit + ':' + rel])
        value = hashlib.sha256(raw).hexdigest()
        if value != q.sha(export): raise RuntimeError('Binary export differs from commit: ' + rel)
        return {'blobSHA256': value, 'exportSHA256': value}
    return q.source_binding(REPO, commit, rel, export)

def guard(q, game, recipe):
    for rel, expected in {**recipe['before'], **recipe['protected']}.items():
        if q.sha(q.within(game, rel)) != expected: raise RuntimeError('Installed input changed: ' + rel)
    for rel in recipe['remainAbsent']:
        if q.within(game, rel).exists(): raise RuntimeError('Withdrawn sound pack restored: ' + rel)

def require_clean(q):
    q.require_tools(REPO)
    dirty = q.run(['git', '-C', REPO, 'status', '--porcelain', '--', REL,
                  'runtime/units/tools/build_editor_menu_art.py', 'runtime/units/tools/polish_tab_shield.py',
                  *['runtime/units/assets/tab_' + s + '.png' for s in STATES]]).stdout.strip()
    if dirty: raise RuntimeError('Commit owned deployment inputs first: ' + dirty)

def build(a, q, game):
    require_clean(q)
    commit = q.run(['git', '-C', REPO, 'rev-parse', a.source_ref + '^{commit}']).stdout.strip()
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=False)
    source = out / 'src'; source.mkdir()
    packed = subprocess.check_output(['git', '-C', str(REPO), 'archive', commit, *INPUTS])
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        for member in archive.getmembers(): q.within(source, member.name)
        archive.extractall(source, filter='data')
    recipe = json.loads((source / REL / 'recipe.json').read_text())
    guard(q, game, recipe)
    currency = q.currency(REPO, game, out / 'currency-build.json')
    before = q.abi(REPO, game, out / 'abi-before.log')
    bundle = out / 'bundle'; bundle.mkdir()
    q.run([sys.executable, source / REL / 'render_states.py', '--source', source / REL / 'baseline/tab_normal.png', '--out', bundle], out / 'render.log')
    q.run([sys.executable, source / REL / 'checks.py', '--repo', source, '--game', game,
           '--baseline', source / REL / 'baseline', '--candidate', bundle, '--out', out / 'checks.json'], out / 'checks.log')
    files = []
    for state in STATES:
        filename = 'tab_' + state + '.png'; rel = 'BepInEx/plugins/ByzantineUnits/assets/' + filename
        if q.sha(bundle / filename) != q.sha(source / 'runtime/units/assets' / filename):
            raise RuntimeError('Frozen canonical asset differs: ' + filename)
        files.append({'source': filename, 'target': rel, 'sha256': q.sha(bundle / filename),
                      'replaces': recipe['before'][rel], 'version': recipe['assetBundleVersion'], 'sourceCommit': commit})
    q.write(bundle / 'new-files.json', files)
    after = q.abi(REPO, game, out / 'abi-candidate.log')
    q.write(out / 'build.json', {'schema': 'byzantine_editor_spear_build/1', 'sourceCommit': commit,
        'assetBundleVersion': recipe['assetBundleVersion'], 'files': files, 'recipe': recipe,
        'sourceFiles': {rel: source_binding(q, commit, rel, source / rel) for rel in INPUTS},
        'dependencyCurrency': currency, 'beforeABI': before, 'candidateABI': after,
        'dllsChanged': False, 'liveAcceptance': 'pending author visual verdict'})
    print('BUILD PASS: committed four-PNG bundle; complete tip mask, native-style outline, source rebuild and whole-install ABI checks.')

def install(a, q, game):
    require_clean(q)
    stage = Path(a.stage).resolve(); plan = json.loads((stage / 'build.json').read_text())
    for rel, expected in plan['sourceFiles'].items():
        if source_binding(q, plan['sourceCommit'], rel, stage / 'src' / rel) != expected:
            raise RuntimeError('Frozen source changed: ' + rel)
    files = json.loads((stage / 'bundle/new-files.json').read_text())
    if files != plan['files'] or len(files) != 4: raise RuntimeError('Install manifest changed')
    for row in files:
        if q.sha(stage / 'bundle' / row['source']) != row['sha256']: raise RuntimeError('Candidate changed')
    guard(q, game, plan['recipe'])
    suffix = 'dry-run' if a.dry_run else 'install'
    currency = q.currency(REPO, game, stage / ('currency-' + suffix + '.json'))
    if currency['installedSha256'] != plan['dependencyCurrency']['installedSha256']:
        raise RuntimeError('Dependency changed after build')
    q.abi(REPO, game, stage / ('abi-' + suffix + '-before.log'))
    cmd = [sys.executable, REPO / 'tools/abi/install_abi_migration.py', '--game', game,
           '--bundle', stage / 'bundle', '--receipt-dir', stage / 'receipts']
    if a.dry_run: cmd.append('--dry-run')
    result = q.run(cmd, stage / (suffix + '.log'))
    print(result.stdout)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['build', 'install'])
    ap.add_argument('--game', required=True); ap.add_argument('--source-ref'); ap.add_argument('--out')
    ap.add_argument('--stage'); ap.add_argument('--dry-run', action='store_true'); a = ap.parse_args()
    if a.mode == 'build' and not (a.source_ref and a.out): ap.error('Build requires --source-ref and --out')
    if a.mode == 'install' and not a.stage: ap.error('Install requires --stage')
    q = helpers(); game = Path(a.game).resolve()
    (build if a.mode == 'build' else install)(a, q, game)

if __name__ == '__main__': main()
