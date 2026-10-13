"""Preserve actual deployed troop inputs and full executable stack, read-only.

No game execution, desktop input, install lock mutation, or live file writes.
An incomplete/churning capture remains evidence and is never silently refreshed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import stat as stat_module
import struct
import subprocess
import sys

PROVIDERS = ('ByzantinePreview', 'ByzantineUnits', 'ByzantineIconBearerController',
             'ByzantineBorderRiderActions', 'ByzantineTeamHeraldry',
             'ByzantineMountedHybrid')
EXECUTABLE = ('.dll', '.exe', '.so', '.dylib')
RECEIPTS = ('runtime/startup-hash-20261012/INSTALL.json',
            'runtime/startup-art-20261012/INSTALL.json',
            'runtime/icon-bearer/installed.json',
            'runtime/border-rider-actions/evidence/installed-2026-10-09.json',
            'runtime/mounted-hybrid/evidence/installed-2026-10-09.json',
            'runtime/combat-audio/SOUND_QUARANTINE_CURRENT_2026-10-09.json',
            'runtime/combat-audio/bow-reactivation/INSTALL.json')


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def stat(path):
    s = path.stat()
    return {'bytes': s.st_size, 'mtimeNs': s.st_mtime_ns}


def regular(path):
    if not path.is_file() or path.is_symlink():
        raise RuntimeError('Non-regular source path: ' + str(path))


def reparse_free(root, path):
    if not path.is_relative_to(root):
        raise RuntimeError('Path escapes trusted root: ' + str(path))
    current = path
    while True:
        try:
            s = current.lstat()
        except FileNotFoundError:
            pass
        else:
            if (stat_module.S_ISLNK(s.st_mode)
                    or getattr(s, 'st_file_attributes', 0) & getattr(stat_module, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)):
                raise RuntimeError('Reparse/symlink ancestry refused: ' + str(current))
        if current == root:
            break
        current = current.parent


def within(root, relative):
    # The output tree is exclusively created by this collector. Windows realpath
    # on missing ancestry can race a different copy worker's directory creation.
    # Reject escaping relative syntax against the canonical root without asking
    # realpath to resolve an as-yet nonexistent output in parallel.
    rel = Path(relative)
    if rel.is_absolute() or rel.drive or '..' in rel.parts:
        raise RuntimeError('Path escapes root: ' + relative)
    p = root / rel
    if not p.is_relative_to(root):
        raise RuntimeError('Path escapes root: ' + relative)
    reparse_free(root, p)
    return p


def members(root):
    result = set()
    for p in root.rglob('*'):
        if p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()):
            raise RuntimeError('Symlink in inventoried root: ' + str(p))
        if p.is_file():
            result.add(p.relative_to(root).as_posix())
    return result


def inventory(game, workers):
    paths = sorted(rel + '/' + p for rel in ('BepInEx/plugins', 'BepInEx/config')
                   for p in members(game / rel))

    def entry(relative):
        p = within(game, relative)
        regular(p)
        before = stat(p)
        fingerprint = sha(p)
        if stat(p) != before:
            raise RuntimeError('Source changed during fingerprint: ' + relative)
        return relative, fingerprint

    with ThreadPoolExecutor(max_workers=workers) as pool:
        result = dict(pool.map(entry, paths))
    fresh = sorted(rel + '/' + p for rel in ('BepInEx/plugins', 'BepInEx/config')
                   for p in members(game / rel))
    if fresh != paths:
        raise RuntimeError('Plugin/config membership changed during inventory')
    return result


def executable_paths(game):
    return {p.relative_to(game).as_posix() for p in game.rglob('*')
            if p.is_file() and p.suffix.lower() in EXECUTABLE
            and not p.relative_to(game).as_posix().startswith('BepInEx/plugins_archive/')}


def stable_copy(source, target, relative):
    regular(source)
    if target.exists():
        raise RuntimeError('Capture destination already exists: ' + str(target))
    before_stat = stat(source)
    before_sha = sha(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as src, target.open('xb') as dst:
        shutil.copyfileobj(src, dst, length=1024 * 1024)
    copy_sha = sha(target)
    after_sha = sha(source)
    after_stat = stat(source)
    row = {'source': relative, 'copy': target.as_posix(), 'sha256': copy_sha,
           'sourceSha256Before': before_sha, 'sourceSha256After': after_sha,
           'sourceStatBefore': before_stat, 'sourceStatAfter': after_stat,
           'stableDuringCopy': before_stat == after_stat and before_sha == after_sha,
           'copyMatchesSource': copy_sha == before_sha == after_sha,
           'bytes': target.stat().st_size}
    if row['stableDuringCopy'] is not True or row['copyMatchesSource'] is not True:
        raise RuntimeError('Source changed during capture: ' + relative)
    return row


def png_header(path):
    with path.open('rb') as stream:
        header = stream.read(29)
    if len(header) != 29 or header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR':
        raise RuntimeError('Invalid captured PNG header: ' + str(path))
    return {'width': struct.unpack('>I', header[16:20])[0],
            'height': struct.unpack('>I', header[20:24])[0],
            'bitDepth': header[24], 'colorType': header[25]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--player-log')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    repo, game, out = (Path(p).resolve() for p in (a.repo, a.game, a.out))
    if a.workers < 1 or a.workers > 8:
        raise RuntimeError('Capture worker bound is 1..8')
    if out.is_relative_to(game) or out.exists():
        raise RuntimeError('Use a fresh output outside the live game')
    sys.path.insert(0, str(repo / 'tools/abi'))
    import install_abi_migration as guard
    guard.game_closed()
    guard.no_other_installer()
    lock_path = game / 'BepInEx/byzantine-install.lock'
    if lock_path.exists():
        raise RuntimeError('Shared install lock held; capture after the writer finishes')
    out.mkdir(parents=True, exist_ok=False)
    begin = now()
    records = []
    write(out / 'capture-state.json', {'schema': 'troop_dds_capture_state/1',
          'state': 'INCOMPLETE', 'beganAtUTC': begin, 'gameWrites': False})
    try:
        print('Fingerprinting complete plugin/config inventory', flush=True)
        protected = inventory(game, a.workers)
        write(out / 'protected-inventory.json', protected)
        art_paths = set()
        for provider in PROVIDERS:
            root = game / 'BepInEx/plugins' / provider
            if not root.is_dir():
                raise RuntimeError('Expected deployed troop provider missing: ' + provider)
            art_paths.update('BepInEx/plugins/' + provider + '/' + p for p in members(root)
                             if Path(p).suffix.lower() not in EXECUTABLE)
        stack_paths = executable_paths(game)
        print('Copying ' + str(len(art_paths)) + ' provider files and ' + str(len(stack_paths)) + ' executable dependencies', flush=True)
        tasks = [('art/' + r, within(game, r), r) for r in sorted(art_paths)]
        tasks += [('stack/' + r, within(game, r), r) for r in sorted(stack_paths)]
        required_bytes = sum(p.stat().st_size for _, p, _ in tasks)
        if shutil.disk_usage(out).free < required_bytes + 1024 * 1024 * 1024:
            raise RuntimeError('Insufficient disk space for preserved baseline')

        def copy(task):
            destination, source, relative = task
            row = stable_copy(source, within(out, destination), relative)
            row['copy'] = destination
            return row

        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            for count, row in enumerate(pool.map(copy, tasks), 1):
                records.append(row)
                if count % 250 == 0:
                    print('Captured ' + str(count) + '/' + str(len(tasks)) + ' files', flush=True)
        stack = {r['source']: r['sha256'] for r in records if r['copy'].startswith('stack/')}
        art = {r['source']: {'sha256': r['sha256'], 'bytes': r['bytes'],
               **(png_header(out / r['copy']) if r['copy'].lower().endswith('.png') else {})}
               for r in records if r['copy'].startswith('art/')}
        write(out / 'executable-stack.json', stack)
        write(out / 'art-inventory.json', art)
        log_sources = [(game / 'BepInEx/LogOutput.log', 'logs/BepInEx-LogOutput.log')]
        for p in (game / 'BepInEx').glob('*.log'):
            if p.name != 'LogOutput.log':
                log_sources.append((p, 'logs/' + p.name))
        journal = game / 'BepInEx/byzantine-install-journal.jsonl'
        if journal.exists():
            log_sources.append((journal, 'logs/byzantine-install-journal.jsonl'))
        if a.player_log:
            log_sources.append((Path(a.player_log).resolve(), 'logs/Unity-Player.log'))
        for source, destination in log_sources:
            if source.exists():
                row = stable_copy(source, out / destination, str(source))
                row['copy'] = destination
                records.append(row)
        provenance = {}
        for relative in RECEIPTS:
            source = within(repo, relative)
            if source.exists():
                row = stable_copy(source, out / 'provenance' / relative, relative)
                row['copy'] = 'provenance/' + relative
                records.append(row)
                provenance[relative] = row['sha256']
        print('Rechecking entire protected inventory and executable stack', flush=True)
        if inventory(game, a.workers) != protected:
            raise RuntimeError('Plugin/config baseline churned; do not reuse this capture')
        if executable_paths(game) != stack_paths:
            raise RuntimeError('Executable dependency inventory changed; do not reuse this capture')
        for relative, fingerprint in stack.items():
            if sha(within(game, relative)) != fingerprint:
                raise RuntimeError('Executable dependency changed: ' + relative)
        for row in records:
            if sha(out / row['copy']) != row['sha256']:
                raise RuntimeError('Preserved capture changed: ' + row['copy'])
        guard.game_closed()
        if lock_path.exists():
            raise RuntimeError('A writer started during capture; evidence incomplete')
        provider_summary = {}
        for provider in PROVIDERS:
            prefix = 'BepInEx/plugins/' + provider + '/'
            items = {p: r for p, r in art.items() if p.startswith(prefix)}
            provider_summary[provider] = {'files': len(items), 'bytes': sum(r['bytes'] for r in items.values()),
                  'pngFiles': sum(p.lower().endswith('.png') for p in items),
                  'manifests': [p for p in items if Path(p).name.lower() in ('manifest.json', 'atlas.json', 'asset_receipt.json', 'sha256.tsv', 'catalog.tsv')]}
        source_head = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
        index = {'schema': 'troop_dds_baseline/1', 'complete': True,
                 'beganAtUTC': begin, 'completedAtUTC': now(), 'sourceHeadAtCollection': source_head,
                 'game': str(game), 'records': sorted(records, key=lambda r: r['copy']),
                 'providers': provider_summary, 'protectedFiles': len(protected),
                 'executableFiles': len(stack), 'artFiles': len(art),
                 'copyBytes': sum(r['bytes'] for r in records), 'provenance': provenance,
                 'protectedInventorySHA256': sha(out / 'protected-inventory.json'),
                 'executableStackSHA256': sha(out / 'executable-stack.json'),
                 'artInventorySHA256': sha(out / 'art-inventory.json'),
                 'gameStartedOrControlled': False, 'gameWrites': False,
                 'stability': 'all copied source before/copy/after SHA256 and stat agree; entire plugin/config inventory and executable membership/hash rechecked at end',
                 'currency': 'capture records actual bytes; fresh official SE gate remains mandatory at build and promotion',
                 'liveAcceptance': 'unverified: immutable preserved baseline only'}
        write(out / 'index.json', index)
        index_hash = sha(out / 'index.json')
        (out / 'index.sha256').write_text(index_hash + '  index.json\n', encoding='ascii')
        write(out / 'capture-state.json', {'schema': 'troop_dds_capture_state/1',
              'state': 'COMPLETE', 'completedAtUTC': index['completedAtUTC'],
              'indexSHA256': index_hash, 'gameWrites': False})
        print(json.dumps({'state': 'COMPLETE', 'indexSHA256': index_hash, 'artFiles': len(art),
                          'executableFiles': len(stack), 'protectedFiles': len(protected),
                          'copyBytes': index['copyBytes']}), flush=True)
    except BaseException as error:
        write(out / 'capture-state.json', {'schema': 'troop_dds_capture_state/1',
              'state': 'FAILED; preserve evidence, create a fresh capture after resolving churn',
              'beganAtUTC': begin, 'failedAtUTC': now(), 'error': str(error), 'gameWrites': False})
        raise


if __name__ == '__main__':
    main()
