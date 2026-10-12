"""Install exactly two independently reviewed artwork providers; never starts the game."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

REL = 'runtime/startup-art-20261012'
SESSION = 'Sol startup artwork demand loading 20261012'
BASELINES = {
    'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll':
        ('df67047614f6431fef92b5764ec5fcd2ad1f5578dee970dead7d15efa7067754', '0.1.11'),
    'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll':
        ('d94b66b9a114a60b6acaba030aad1514bc77b8407fffe28c15dd748185b49734', '0.1.70'),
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


def check_bundle(stage, rows):
    if len(rows) != 2 or {r['target'] for r in rows} != set(BASELINES):
        raise RuntimeError('Expected only the two artwork provider targets')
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


def restore_providers(game, rows, backups, protected, guard, abi):
    """Recover only known candidates, even if the generic installer wrote no receipt.

    Check the complete target set before any restoration. A foreign DLL is never
    overwritten. The shared lock spans restoration and the final read-only ABI.
    """
    guard.game_closed()
    guard.no_other_installer()
    for row in rows:
        target = row['target']
        baseline = BASELINES[target][0]
        if sha(backups[target]) != baseline:
            raise RuntimeError('Independent rollback backup differs')
        if sha(game / target) not in (baseline, row['sha256'].lower()):
            raise RuntimeError('Unexpected current provider; no recovery overwrite')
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
        retained = backups[target].with_name('failed-' + row['source'])
        shutil.copy2(game / target, retained)
        if sha(retained) != candidate:
            raise RuntimeError('Could not retain failed candidate')
        temp = (game / target).with_name(row['source'] + '.owner-rollback')
        if temp.exists():
            raise RuntimeError('Unexpected rollback temporary file')
        shutil.copy2(backups[target], temp)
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
    plan = json.loads(planfile.read_text(encoding='utf-8'))
    rows = plan['files']
    game = Path(a.game).resolve()
    sys.path.insert(0, str(repo / 'tools/game_install'))
    sys.path.insert(0, str(repo / 'tools/abi'))
    dirty = subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--',
                                     'tools/abi', 'tools/game_install', 'tools/dependencies'],
                                    text=True, encoding='utf-8').strip()
    if dirty:
        raise RuntimeError('Uncommitted shared deployment tools; preserve other work\n' + dirty)
    import install_lock as lock
    import install_abi_migration as guard
    check_bundle(stage, rows)
    if any(row['sourceCommit'] != plan['sourceCommit'] for row in rows):
        raise RuntimeError('Provider source commit differs')
    review = Path(a.review).resolve()
    reviewed = review.read_text(encoding='utf-8').lower()
    if 'result: **pass' not in reviewed or any(row['sha256'].lower() not in reviewed for row in rows):
        raise RuntimeError('Independent exact-candidate PASS review required')
    review_sha, plan_sha = sha(review), sha(planfile)
    frozen = stage / 'src'
    for path, binding in plan['sourceBindings'].items():
        if source_binding(repo, plan['sourceCommit'], path, frozen) != binding:
            raise RuntimeError('Frozen committed source differs')
    promote_path = REL + '/promote.py'
    if promote_path not in plan['sourceBindings'] or sha(__file__) != sha(frozen / promote_path):
        raise RuntimeError('Execute the committed exported promotion guard')
    guard.game_closed()
    guard.no_other_installer()
    token = lock.acquire(str(game), SESSION,
                         'Reviewed demand artwork provider pair; preserve all other files and background tasks')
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
                raise RuntimeError('Live artwork provider changed; rebuild and review')
        protected = guard.inventory(game, set(BASELINES))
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
            if not dry:
                if list((stage / 'install-receipts').glob('*.json')):
                    raise RuntimeError('Old receipt in fresh stage')
                started = True
            run(command + (['--dry-run'] if dry else []), 'root-' + label)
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
        if guard.inventory(game, set(BASELINES)) != protected:
            raise RuntimeError('Protected files differ after verification')
        lock.journal(str(game), {'session': SESSION, 'action': 'verified',
            'summary': 'Reviewed demand artwork pair installed; rollback dry run and whole native ABI PASS. Author live timing and artwork verdict pending.',
            'receipt': str(receipts[0]), 'abicheck': result})
        print(json.dumps({'receipt': str(receipts[0]), 'files': rows,
            'otherFilesPreserved': len(protected), 'abi': result, 'rollbackDryRun': 'PASS',
            'reviewSHA256': review_sha}), flush=True)
    except BaseException as error:
        if started:
            note = {'schema': 'startup_art_outer_failure/1', 'error': str(error),
                    'files': rows, 'sourceCommit': plan['sourceCommit'], 'reviewSHA256': review_sha}
            try:
                note.update(state='FAILED; prior providers verified',
                            **restore_providers(game, rows, backups, protected, guard, abi))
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
