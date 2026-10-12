"""Install exactly two independently reviewed hash providers; never starts the game."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

REL = 'runtime/startup-hash-20261012'
SESSION = 'Sol residual startup hashing 20261012'
EXTRA = ('tools/abi/AbiCheck/AbiCheck.csproj', 'tools/abi/AbiCheck/Program.cs',
         'tools/abi/install_abi_migration.py', 'tools/game_install/install_lock.py',
         'tools/abi/AbiMigrateVerify/AbiMigrateVerify.csproj', 'tools/abi/AbiMigrateVerify/Program.cs',
         'tools/abi/rollback_abi_migration.py', 'tools/dependencies/check_script_extender.ps1')
MANDATORY = ('FastHash.cs', 'HeaderOnly.cs', 'Program.cs', 'Tool.csproj', 'Helpers.csproj',
             'FixtureHost.cs', 'release.py', 'preview-recipe.json', 'units-recipe.json', 'promote.py',
             'tests/promotion_checks.py', 'tests/crypto_checks.py', 'tests/crypto_fixture.cs',
             'README.md', 'INCIDENT.md', 'CHANGELOG.md')
TEXT_SUFFIXES = ('.cs', '.csproj', '.py', '.md', '.json', '.ps1', '.props', '.targets')
BASELINES = {
    'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll':
        ('48115a0cdb00157956f0491e84eeaa86b441f3c45c184a0afa51ac49a1d012e0', '0.1.12'),
    'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll':
        ('ce2c5759ca85335539785cf9a4177daa69c410572b8ad913c5b32f72f1b49eb1', '0.1.71'),
}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def source_binding(repo, ref, relative, frozen):
    # The plan also binds committed PowerShell dependency gates. Compare textual
    # Git/archive bytes with the repository's allowed checkout EOL conversion.
    source = (repo / relative).resolve()
    export = (frozen / relative).resolve()
    if not source.is_relative_to(repo) or not export.is_relative_to(frozen):
        raise RuntimeError('Source binding escapes its root')
    blob = subprocess.check_output(['git', '-C', str(repo), 'show', ref + ':' + relative])
    archived = export.read_bytes()
    if (b'\0' in blob or b'\0' in archived
            or blob.replace(b'\r\n', b'\n') != archived.replace(b'\r\n', b'\n')):
        raise RuntimeError('Committed source differs from export')
    return {'blobSHA256': hashlib.sha256(blob).hexdigest(), 'exportSHA256': sha(export)}


def outside_game(game, path):
    if Path(path).resolve().is_relative_to(Path(game).resolve()):
        raise RuntimeError('Output/staging must be outside the live game')


def required_source_paths(repo, ref):
    files = subprocess.check_output(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only',
                                     ref, '--', REL], text=True, encoding='utf-8').splitlines()
    paths = {p for p in files if p.endswith(TEXT_SUFFIXES) and
             not any(part in ('bin', 'obj', '__pycache__') for part in Path(p).parts)}
    missing = {REL + '/' + p for p in MANDATORY} - paths
    if missing:
        raise RuntimeError('Incomplete committed source inventory: ' + ', '.join(sorted(missing)))
    return paths | set(EXTRA)


def check_source_bindings(repo, plan, frozen):
    expected = required_source_paths(repo, plan['sourceCommit'])
    if set(plan['sourceBindings']) != expected:
        raise RuntimeError('Frozen source input inventory differs from required committed inputs')
    for path in sorted(expected):
        if source_binding(repo, plan['sourceCommit'], path, frozen) != plan['sourceBindings'][path]:
            raise RuntimeError('Frozen committed source differs: ' + path)
    # These tools execute from the repository because the shared installer infers
    # its repository from its own location. Bind them before importing any tool.
    for path in EXTRA:
        if (repo / path).read_bytes().replace(b'\r\n', b'\n') != (frozen / path).read_bytes().replace(b'\r\n', b'\n'):
            raise RuntimeError('Current shared tool differs from reviewed export: ' + path)


def check_review(text, commit, plan_sha, rows):
    markers = {'Result': '**PASS**', 'Source commit': '`' + commit + '`',
               'Plan SHA-256': '`' + plan_sha + '`'}
    for name in ('Preview', 'Units'):
        target = 'BepInEx/plugins/Byzantine' + name + '/Byzantine' + name + '.dll'
        row = next(r for r in rows if r['target'] == target)
        markers[name + ' SHA-256'] = '`' + row['sha256'] + '`'
    for label, value in markers.items():
        matches = re.findall(r'^\s*' + re.escape(label) + r':\s*(.*?)\s*$', text, re.M | re.I)
        if len(matches) != 1 or matches[0].lower() != value.lower():
            raise RuntimeError('Independent review must bind exact ' + label)


def check_stack(game, stage, expected, target_hashes):
    if not expected or not set(BASELINES).issubset(expected) or set(target_hashes) != set(BASELINES):
        raise RuntimeError('Incomplete reviewed executable stack')
    for relative, fingerprint in expected.items():
        captured = (stage / 'stack' / relative).resolve()
        live = (game / relative).resolve()
        if not captured.is_relative_to((stage / 'stack').resolve()) or not live.is_relative_to(game):
            raise RuntimeError('Executable stack path escapes its root')
        if sha(captured) != fingerprint or sha(live) != target_hashes.get(relative, fingerprint):
            raise RuntimeError('Reviewed executable stack changed: ' + relative)
    current = {p.relative_to(game).as_posix() for p in (game / 'BepInEx/plugins').rglob('*')
               if p.is_file() and p.suffix.lower() in ('.dll', '.exe')}
    if current != {p for p in expected if p.startswith('BepInEx/plugins/')}:
        raise RuntimeError('Reviewed plugin executable inventory changed')


def check_bundle(stage, rows):
    if len(rows) != 2 or {r['target'] for r in rows} != set(BASELINES):
        raise RuntimeError('Expected only the two hash provider targets')
    bundle = stage / 'bundle'
    names = {Path(target).name for target in BASELINES}
    if {p.name for p in bundle.iterdir()} != names | {'new-files.json'}:
        raise RuntimeError('Unexpected bundle entry')
    if not all(p.is_file() and not p.is_symlink() for p in bundle.iterdir()):
        raise RuntimeError('Non-regular bundle entry')
    if json.loads((bundle / 'new-files.json').read_text(encoding='utf-8')) != rows:
        raise RuntimeError('Install manifest differs from the reviewed plan')
    for row in rows:
        baseline, version = BASELINES[row['target']]
        if (row['source'] != Path(row['target']).name or row['replaces'].lower() != baseline
                or row['version'] != version or sha(bundle / row['source']) != row['sha256'].lower()):
            raise RuntimeError('Provider source, version or hash differs')


def check_receipt(rec, game, rows, protected_count):
    if (rec['schema'] != 'byzantine_abi_migration_install/1'
            or Path(rec['game']).resolve() != game or rec['items'] != []
            or len(rec['newFiles']) != 2):
        raise RuntimeError('Unexpected install receipt')
    actual = {r['target']: r for r in rec['newFiles']}
    if set(actual) != set(BASELINES):
        raise RuntimeError('Receipt target set differs')
    backup = (game / rec['backup']).resolve()
    if not backup.is_relative_to((game / 'BepInEx/plugins_archive').resolve()):
        raise RuntimeError('Receipt backup escapes plugin archive')
    for row in rows:
        r = actual[row['target']]
        for key in ('sourceCommit', 'version'):
            if r[key] != row[key]:
                raise RuntimeError('Receipt ' + key + ' differs')
        baseline = BASELINES[row['target']][0]
        if (r['sha256'].lower() != row['sha256'].lower()
                or r['inputSha256'].lower() != baseline or sha(backup / row['target']) != baseline):
            raise RuntimeError('Receipt provider or backup hash differs')
    if rec['otherFilesPreserved'] != protected_count or rec['abicheckAfterExit'] != 0:
        raise RuntimeError('Receipt protected inventory or final ABI failed')


def restore_providers(game, rows, backups, protected, guard, abi, verify_restored_stack):
    """Recover only known candidates, even if the generic installer wrote no receipt.

    Check the complete target set before any restoration. A foreign DLL is never
    overwritten. The shared lock spans restoration and the final read-only ABI.
    """
    guard.game_closed()
    guard.no_other_installer()
    hazards = {}
    for row in rows:
        target = row['target']
        baseline = BASELINES[target][0]
        if backups[target].is_symlink() or not backups[target].is_file() or sha(backups[target]) != baseline:
            raise RuntimeError('Independent rollback backup differs')
        if (game / target).is_symlink() or not (game / target).is_file() or sha(game / target) not in (baseline, row['sha256'].lower()):
            raise RuntimeError('Unexpected current provider; no recovery overwrite')
        temp = (game / target).with_name(row['source'] + '.owner-rollback')
        retained = backups[target].with_name('failed-' + row['source'])
        if os.path.lexists(temp):
            raise RuntimeError('Unexpected rollback temporary file')
        if os.path.lexists(retained) and (retained.is_symlink() or not retained.is_file()
                                         or sha(retained) != row['sha256'].lower()):
            raise RuntimeError('Unexpected retained-candidate output')
        hazards[target] = (temp, retained)
    restored = []
    for row in rows:
        target = row['target']
        baseline = BASELINES[target][0]
        candidate = row['sha256'].lower()
        current = sha(game / target)
        if current == baseline:
            continue
        if current != candidate:
            raise RuntimeError('Provider changed during restoration; no overwrite')
        temp, retained = hazards[target]
        if os.path.lexists(temp):
            raise RuntimeError('Unexpected rollback temporary file')
        if os.path.lexists(retained):
            if retained.is_symlink() or not retained.is_file() or sha(retained) != candidate:
                raise RuntimeError('Retained candidate changed during restoration')
        else:
            with (game / target).open('rb') as source, retained.open('xb') as output:
                shutil.copyfileobj(source, output)
        if sha(retained) != candidate:
            raise RuntimeError('Could not retain failed candidate')
        if sha(backups[target]) != baseline:
            raise RuntimeError('Independent rollback backup changed during restoration')
        if os.path.lexists(temp):
            raise RuntimeError('Unexpected rollback temporary file')
        with backups[target].open('rb') as source, temp.open('xb') as output:
            shutil.copyfileobj(source, output)
        if sha(temp) != baseline:
            raise RuntimeError('Rollback temporary hash differs')
        guard.game_closed()
        guard.no_other_installer()
        if sha(game / target) != candidate:
            raise RuntimeError('Provider changed before atomic restoration')
        os.replace(temp, game / target)
        if sha(game / target) != baseline:
            raise RuntimeError('Restored provider hash differs')
        restored.append(target)
    result = abi('root-abi-restored')
    verify_restored_stack()
    if guard.inventory(game, set(BASELINES)) != protected:
        raise RuntimeError('Protected files differ; no broad recovery attempted')
    return {'restored': restored, 'abi': result}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--review', required=True)
    a = ap.parse_args()
    repo = Path.cwd().resolve()
    planfile = Path(a.plan).resolve()
    stage = planfile.parent
    game = Path(a.game).resolve()
    outside_game(game, stage)
    plan = json.loads(planfile.read_text(encoding='utf-8'))
    if (plan.get('schema') != 'byzantine_startup_hash_plan/1'
            or plan.get('promotable') is not True
            or not re.fullmatch(r'[0-9a-fA-F]{40}', plan.get('sourceCommit', ''))):
        raise RuntimeError('A committed residual startup build-export plan is required')
    rows = plan['files']
    dirty = subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--',
                                     'tools/abi', 'tools/game_install', 'tools/dependencies'],
                                    text=True, encoding='utf-8').strip()
    if dirty:
        raise RuntimeError('Uncommitted shared deployment tools; preserve other work\n' + dirty)
    check_bundle(stage, rows)
    if any(row['sourceCommit'] != plan['sourceCommit'] for row in rows):
        raise RuntimeError('Provider source commit differs')
    review = Path(a.review).resolve()
    review_sha, plan_sha = sha(review), sha(planfile)
    check_review(review.read_text(encoding='utf-8'), plan['sourceCommit'], plan_sha, rows)
    frozen = stage / 'src'
    check_source_bindings(repo, plan, frozen)
    promote_path = REL + '/promote.py'
    if promote_path not in plan['sourceBindings'] or sha(__file__) != sha(frozen / promote_path):
        raise RuntimeError('Execute the committed exported promotion guard')
    sys.path.insert(0, str(repo / 'tools/game_install'))
    sys.path.insert(0, str(repo / 'tools/abi'))
    import install_lock as lock
    import install_abi_migration as guard
    guard.game_closed()
    guard.no_other_installer()
    token = lock.acquire(str(game), SESSION,
                         'Reviewed demand hash provider pair; preserve all other files and background tasks')
    if not token:
        raise RuntimeError('Shared install lock is held; no writes')
    env = dict(os.environ, BYZANTINE_INSTALL_LOCK_TOKEN=token, PYTHONUTF8='1')
    started = False
    backups, protected = {}, None
    try:
        guard.game_closed()
        guard.no_other_installer()
        for target, (baseline, _) in BASELINES.items():
            if sha(game / target) != baseline:
                raise RuntimeError('Live hash provider changed; rebuild and review')
        protected = guard.inventory(game, set(BASELINES))
        baseline_hashes = {target: value[0] for target, value in BASELINES.items()}
        candidate_hashes = {row['target']: row['sha256'].lower() for row in rows}
        check_stack(game, stage, plan['buildStack'], baseline_hashes)
        rollback_dir = stage / 'root-rollback'
        rollback_dir.mkdir(exist_ok=False)
        for row in rows:
            target = row['target']
            backup = rollback_dir / ('before-' + row['source'])
            shutil.copy2(game / target, backup)
            if sha(backup) != BASELINES[target][0]:
                raise RuntimeError('Independent rollback backup differs')
            backups[target] = backup

        def run(command, name):
            p = subprocess.run([str(x) for x in command], capture_output=True, text=True,
                               encoding='utf-8', env=env)
            (stage / (name + '.log')).write_text(p.stdout + p.stderr, encoding='utf-8')
            if p.returncode:
                raise RuntimeError(name + ' failed; see stage log\n' + p.stdout[-1800:] + p.stderr[-1800:])
            return p

        def abi(name):
            p = run(['dotnet', repo / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll',
                     '--game', game, '--native', '--quiet', '--json', stage / (name + '.json')], name)
            result = next((line for line in p.stdout.splitlines() if line.startswith('PASS:')), None)
            if result is None:
                raise RuntimeError('Missing whole-install ABI PASS')
            return result

        command = [sys.executable, frozen / REL / 'release.py', 'install', '--repo', repo,
                   '--game', game, '--plan', planfile]
        for dry, label in ((True, 'dry-run'), (False, 'promotion')):
            guard.game_closed()
            guard.no_other_installer()
            if sha(review) != review_sha or sha(planfile) != plan_sha:
                raise RuntimeError('Review or plan changed during transaction')
            check_bundle(stage, rows)
            if guard.inventory(game, set(BASELINES)) != protected:
                raise RuntimeError('Protected install changed during transaction')
            check_source_bindings(repo, plan, frozen)
            check_stack(game, stage, plan['buildStack'], baseline_hashes)
            if not dry:
                if list((stage / 'install-receipts').glob('*.json')):
                    raise RuntimeError('Old receipt in fresh stage')
                started = True
            run(command + (['--dry-run'] if dry else []), 'root-' + label)
            check_stack(game, stage, plan['buildStack'], baseline_hashes if dry else candidate_hashes)
            print(label + ': PASS', flush=True)
        receipts = list((stage / 'install-receipts').glob('*.json'))
        if len(receipts) != 1:
            raise RuntimeError('Ambiguous install receipt')
        receipt = json.loads(receipts[0].read_text(encoding='utf-8'))
        check_receipt(receipt, game, rows, len(protected))
        for row in rows:
            if sha(game / row['target']) != row['sha256'].lower():
                raise RuntimeError('Installed provider hash differs')
        run([sys.executable, repo / 'tools/abi/rollback_abi_migration.py',
             '--receipt', receipts[0], '--dry-run'], 'rollback-dry-run')
        result = abi('root-abi-after')
        check_source_bindings(repo, plan, frozen)
        check_stack(game, stage, plan['buildStack'], candidate_hashes)
        if guard.inventory(game, set(BASELINES)) != protected:
            raise RuntimeError('Protected files differ after verification')
        lock.journal(str(game), {'session': SESSION, 'action': 'verified',
            'summary': 'Reviewed startup hashing pair installed; rollback dry run and whole native ABI PASS. Author live timing and artwork verdict pending.',
            'receipt': str(receipts[0]), 'abicheck': result})
        print(json.dumps({'receipt': str(receipts[0]), 'files': rows,
            'otherFilesPreserved': len(protected), 'abi': result, 'rollbackDryRun': 'PASS',
            'reviewSHA256': review_sha}), flush=True)
    except BaseException as error:
        if started:
            note = {'schema': 'startup_hash_outer_failure/1', 'error': str(error),
                    'files': rows, 'sourceCommit': plan['sourceCommit'], 'reviewSHA256': review_sha}
            try:
                note.update(state='FAILED; prior providers verified',
                            **restore_providers(game, rows, backups, protected, guard, abi,
                                lambda: check_stack(game, stage, plan['buildStack'], baseline_hashes)))
            except BaseException as recovery_error:
                note.update(state='FAILED; recovery incomplete', recoveryError=str(recovery_error))
            path = stage / 'root-promotion-failure.json'
            path.write_text(json.dumps(note, indent=2) + '\n', encoding='utf-8')
            lock.journal(str(game), {'session': SESSION, 'action': 'failure',
                'summary': note['state'], 'receipt': str(path), 'abicheck': note.get('abi')})
            if 'recoveryError' in note:
                raise RuntimeError(str(error) + '\nProvider recovery: ' + note['recoveryError']) from error
        raise
    finally:
        if not lock.release(str(game), token):
            raise RuntimeError('Could not release owned install lock')


if __name__ == '__main__':
    main()
