"""Remove only the author's audited generated Icon Bearer intermediates.

prepare freezes individual files and protected hashes. apply uses that committed
plan, refreshed Git/process exclusions and the same per-file guard. No recursive
deletion, shell-built file operations, source/cache pruning or game writes.
"""
import argparse
import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
AUDIT = HERE.parent / 'AUDIT.json'
ART = Path('D:/CodexArtReviews')
EXPORT = ART / 'icon_bearer_spathion_sprites_r1'
GEAR = REPO / 'art/icon_bearer/review/spathion_install_r1'
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
REPARSE = stat.FILE_ATTRIBUTE_REPARSE_POINT


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest().upper()


def label(path):
    path = Path(path).absolute()
    return path.relative_to(REPO).as_posix() if path.is_relative_to(REPO) else path.as_posix()


def locate(value):
    path = Path(value)
    return path if path.is_absolute() else REPO / path


def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args], stderr=subprocess.PIPE)


def blocked_paths():
    result = set()
    for args in [('ls-files', '-z'), ('diff', '--name-only', '-z'), ('diff', '--cached', '--name-only', '-z')]:
        for value in git(*args).decode('utf-8').split('\0'):
            if value:
                result.add(str((REPO / value).resolve()).casefold())
    return result


def roots_from_audit():
    audit = json.loads(AUDIT.read_text())
    roots = []
    for entry in audit['roots']:
        root = locate(entry['root']).absolute()
        allowed_c = REPO / 'runtime/preview/out'
        if root.is_relative_to(allowed_c):
            relative = root.relative_to(allowed_c)
            assert len(relative.parts) == 2 and relative.parts[0].startswith('icon_bearer')
            assert relative.parts[1] in ('raw', 'frames') or relative.parts[1].startswith(('raw.bak.', 'frames.bak.'))
        else:
            relative = root.relative_to(EXPORT)
            assert len(relative.parts) == 2 and relative.parts[0] in ('base', 'attacks', 'victory')
            assert relative.parts[1] in ('raw', 'frames')
        assert root.is_dir() and root.resolve() == root, root
        # All ancestors, including the explicitly authorized root, must be ordinary directories.
        for parent in [root, *root.parents]:
            assert not (parent.lstat().st_file_attributes & REPARSE), parent
        roots.append(root)
    assert len(set(roots)) == len(roots)
    return audit, roots


def active_process_gate(roots):
    command = "Get-CimInstance Win32_Process -Filter \"Name = 'blender.exe' OR Name = 'python.exe'\" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"
    raw = subprocess.check_output(['pwsh', '-NoProfile', '-Command', command], text=True, encoding='utf-8')
    processes = json.loads(raw) if raw.strip() else []
    if isinstance(processes, dict):
        processes = [processes]
    tokens = [str(root).replace('\\', '/').casefold() for root in roots]
    tokens += [root.relative_to(REPO).as_posix().casefold() for root in roots if root.is_relative_to(REPO)]
    seen = []
    for process in processes:
        if process['ProcessId'] == os.getpid():
            continue
        text = (process.get('CommandLine') or '').replace('\\', '/').casefold()
        assert not any(token in text for token in tokens), 'Active process uses an authorized cleanup root'
        assert not re.search(r'--unit\s+["\']?icon_bearer', text), 'Active Icon Bearer export'
        seen.append(process['ProcessId'])
    return seen


def eligible(path):
    name = path.name
    return name.endswith('.png') or name.endswith('.shadow.npz') or name.endswith('.topology.npy')


def ordinary_files(root):
    stack = [root]
    while stack:
        directory = stack.pop()
        for entry in os.scandir(directory):
            path = Path(entry.path)
            info = path.lstat()
            assert not (info.st_file_attributes & REPARSE), path
            if stat.S_ISDIR(info.st_mode):
                stack.append(path)
            elif stat.S_ISREG(info.st_mode):
                yield path, info


def record(path, info=None):
    info = info or path.stat()
    return dict(path=label(path), bytes=info.st_size, mtime_ns=info.st_mtime_ns,
                inode=info.st_ino, device=info.st_dev, sha256=sha(path))


def guard(path, row, roots, blocked):
    absolute = path.absolute()
    resolved = absolute.resolve()
    if resolved != absolute or not any(absolute.is_relative_to(root) for root in roots):
        raise ValueError('Outside exact authorized root or reparse path')
    if not eligible(absolute) or str(resolved).casefold() in blocked:
        raise ValueError('Not a generated intermediate or Git protected')
    info = absolute.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_file_attributes & REPARSE or info.st_nlink != 1:
        raise ValueError('Not an ordinary single-link file')
    if (info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev) != (row['bytes'], row['mtime_ns'], row['inode'], row['device']):
        raise ValueError('File identity/size/mtime changed')
    if sha(absolute) != row['sha256']:
        raise ValueError('Content hash changed')
    # Repeat identity and resolution immediately after the content read.
    check = absolute.lstat()
    if absolute.resolve() != resolved or (check.st_ino, check.st_mtime_ns, check.st_size, check.st_nlink) != (info.st_ino, info.st_mtime_ns, info.st_size, 1):
        raise ValueError('File changed during guard')
    return absolute


def protected_inputs(roots):
    final = json.loads((GEAR / 'FINAL.json').read_text())
    paths = set()
    for rel, expected in final['renderInputs'].items():
        path = REPO / rel
        assert sha(path) == expected.upper(), rel
        paths.add(path)
    paths.update(REPO / rel for rel in final['committedInputs'])
    equipped = ART / 'icon_bearer_spathion_fit_r3/icon_bearer_spathion_fit_r3_LOCAL.blend'
    assert sha(equipped) == final['approvedGeometrySha256'].upper()
    paths.add(equipped)
    for unit, bank in final['banks'].items():
        folder = EXPORT / 'bundle' / unit / 'body_bedouin_healer'
        for name, expected in bank['files'].items():
            assert sha(folder / name) == expected.upper(), (unit, name)
            paths.add(folder / name)
        source = folder.parent / 'sources.json'
        assert sha(source) == bank['sourcesSha256'].upper()
        paths.add(source)
    receipt_path = REPO / 'runtime/icon-bearer/installed.json'
    receipt = json.loads(receipt_path.read_text())
    assert receipt['version'] == '0.1.7'
    paths.add(receipt_path)
    backup = REPO / receipt['backup']
    assert backup.is_dir() and backup.resolve().is_relative_to(REPO / 'runtime/icon-bearer/backups')
    before = json.loads((backup / 'before.json').read_text())
    controller = 'BepInEx/plugins/ByzantineIconBearerController'
    owner = 'BepInEx/plugins/ByzantineUnits/units/IconBearer/body_bedouin_healer'
    for unit, rel in [('IconBearer', owner), ('IconBearerAttacks', controller + '/attacks'), ('IconBearerVictory', controller + '/victory')]:
        for file, _ in ordinary_files(backup / ('previous_' + unit)):
            assert sha(file) == before[rel + '/' + file.name], file
    for name in ('ByzantineIconBearerController.dll', 'info.json'):
        assert sha(backup / name) == before[controller + '/' + name]
    paths.update(p for p, _ in ordinary_files(backup))
    for entry in receipt['files']:
        path = GAME / controller / entry['name']
        assert sha(path) == entry['sha256'].upper(), entry['name']
        paths.add(path)
    for name, expected in final['banks']['IconBearer']['files'].items():
        path = GAME / owner / name
        assert sha(path) == expected.upper(), name
        paths.add(path)
    # Preserve the raw/finished metadata and logs as historical evidence.
    for root in roots:
        paths.update(path for path, _ in ordinary_files(root) if not eligible(path))
    for folder in [GEAR, REPO / 'art/icon_bearer/review/spathion_fit_r1']:
        paths.update(path for path, _ in ordinary_files(folder))
    return [record(path) for path in sorted(paths)]


def check_protected(rows):
    for row in rows:
        path = locate(row['path'])
        assert path.is_file() and path.stat().st_size == row['bytes'] and sha(path) == row['sha256'], row['path']


def selftest():
    base = Path(tempfile.mkdtemp(prefix='icon-bearer-cleanup-guard-'))
    root = base / 'inside'; root.mkdir()
    sample = root / 'sample.png'; sample.write_bytes(b'ordinary generated fixture')
    outside = base / 'outside.png'; outside.write_bytes(b'outside')
    row = record(sample); assert guard(sample, row, [root], set()) == sample
    cases = []
    def red(name, path, value, blocked=set()):
        try:
            guard(path, value, [root], blocked)
        except ValueError:
            cases.append(name); return
        raise AssertionError('Unsafe case accepted: ' + name)
    red('outside authorized root', outside, record(outside))
    red('Git protected file', sample, row, {str(sample).casefold()})
    red('hash mismatch', sample, dict(row, sha256='0' * 64))
    red('changed identity/mtime', sample, dict(row, mtime_ns=row['mtime_ns'] - 1))
    source = root / 'source.blend'; source.write_bytes(b'native source')
    red('native source extension', source, record(source))
    link = root / 'hardlink.png'; os.link(sample, link)
    red('actual NTFS hard link', sample, row)
    result = dict(state='PASS', negativeCases=cases, positiveCase='Ordinary single-link file accepted before hard-link probe', fixtureFilesDeleted=False)
    (HERE / 'GATE_CHECKS.json').write_text(json.dumps(result, indent=2) + '\n')
    print('GUARD CHECKS PASS:', len(cases), 'real-file negative cases', flush=True)


def prepare():
    audit, roots = roots_from_audit(); blocked = blocked_paths()
    active_process_gate(roots); selftest()
    protected = protected_inputs(roots)
    plan = []; cutoff = AUDIT.stat().st_mtime_ns
    for expected, root in zip(audit['roots'], roots):
        selected = []
        for path, info in ordinary_files(root):
            if eligible(path):
                assert info.st_mtime_ns <= cutoff and info.st_nlink == 1, path
                assert str(path.resolve()).casefold() not in blocked, path
                row = record(path, info)
                assert path.stat().st_mtime_ns == info.st_mtime_ns, path
                selected.append(row)
        assert len(selected) == expected['candidateFiles'] and sum(r['bytes'] for r in selected) == expected['candidateBytes'], root
        plan += selected
        print('FROZEN:', label(root), len(selected), flush=True)
    assert len(plan) == audit['candidateFiles'] and sum(r['bytes'] for r in plan) == audit['candidateBytes']
    assert not {r['path'] for r in plan} & {r['path'] for r in protected}
    check_protected(protected)
    with gzip.open(HERE / 'PLAN.json.gz', 'wt', encoding='utf-8') as stream:
        json.dump(plan, stream, separators=(',', ':'))
    (HERE / 'PROTECTED.json').write_text(json.dumps(protected, indent=2) + '\n')
    summary = dict(state='FROZEN_AUTHORIZED_PLAN', files=len(plan), bytes=sum(r['bytes'] for r in plan),
                   planSha256=sha(HERE / 'PLAN.json.gz'), protectedSha256=sha(HERE / 'PROTECTED.json'),
                   auditSha256=sha(AUDIT), protectedFiles=len(protected), directoriesToDelete=0)
    (HERE / 'PLAN_SUMMARY.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('PLAN READY:', len(plan), 'files;', round(summary['bytes'] / 2**30, 3), 'GiB;', len(protected), 'protected files', flush=True)


def apply():
    audit, roots = roots_from_audit(); summary = json.loads((HERE / 'PLAN_SUMMARY.json').read_text())
    assert sha(AUDIT) == summary['auditSha256']
    for name, key in [('PLAN.json.gz', 'planSha256'), ('PROTECTED.json', 'protectedSha256')]:
        assert sha(HERE / name) == summary[key]
    # The executable removal recipe and frozen manifest must already be committed.
    for name in ('cleanup.py', 'PLAN.json.gz', 'PLAN_SUMMARY.json', 'PROTECTED.json', 'GATE_CHECKS.json'):
        path = HERE / name; raw = path.read_bytes(); committed = git('show', 'HEAD:' + path.relative_to(REPO).as_posix())
        assert raw == committed if name.endswith('.gz') else raw.replace(b'\r\n', b'\n') == committed.replace(b'\r\n', b'\n'), name
    with gzip.open(HERE / 'PLAN.json.gz', 'rt', encoding='utf-8') as stream:
        plan = json.load(stream)
    protected = json.loads((HERE / 'PROTECTED.json').read_text())
    assert len(plan) == summary['files'] and sum(row['bytes'] for row in plan) == summary['bytes']
    assert not {r['path'] for r in plan} & {r['path'] for r in protected}
    blocked = blocked_paths(); active_process_gate(roots); check_protected(protected)
    work = HERE / '_work'; work.mkdir(exist_ok=True); journal = work / 'removed.jsonl'
    assert not journal.exists(), 'Do not repeat an already started deletion; preserve its journal'
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    free_before = {drive: shutil.disk_usage(drive + ':/').free for drive in ('C', 'D')}
    removed = total = 0; skipped = []; stop_error = None; protected_error = None
    try:
        with journal.open('w', encoding='utf-8') as stream:
            for index, row in enumerate(plan):
                if index % 5000 == 0:
                    active_process_gate(roots)
                path = locate(row['path'])
                try:
                    guard(path, row, roots, blocked)
                    path.unlink()  # one exact ordinary file, never a directory or recursive operation
                    assert not path.exists()
                except (ValueError, OSError) as error:
                    skipped.append(dict(path=row['path'], reason=str(error))); continue
                stream.write(json.dumps(row, separators=(',', ':')) + '\n'); stream.flush()
                removed += 1; total += row['bytes']
                if removed % 3000 == 0:
                    print('REMOVED:', removed, '/', len(plan), 'GiB', round(total / 2**30, 3), flush=True)
    except Exception as error:
        # Preserve an explicit partial result if another job activates or a later gate fails.
        stop_error = repr(error)
    try:
        check_protected(protected)
    except Exception as error:
        protected_error = repr(error)
    remaining = [row['path'] for row in plan if locate(row['path']).exists()]
    with journal.open('rb') as source, gzip.open(HERE / 'REMOVED.jsonl.gz', 'wb') as target:
        shutil.copyfileobj(source, target)
    free_after = {drive: shutil.disk_usage(drive + ':/').free for drive in ('C', 'D')}
    result = dict(state='REMOVED_AND_VERIFIED' if not remaining and not stop_error and not protected_error else 'PARTIAL_OR_FAILED_VERIFICATION',
                  startedUtc=started, completedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  filesRemoved=removed, bytesRemoved=total, GiBRemoved=round(total / 2**30, 3),
                  skipped=skipped, remaining=remaining, protectedFilesVerified=len(protected) if not protected_error else 0,
                  stopError=stop_error, protectedVerificationError=protected_error,
                  sourceCommit=git('rev-parse', 'HEAD').decode().strip(), manifestSha256=sha(HERE / 'REMOVED.jsonl.gz'),
                  freeBefore=free_before, freeAfter=free_after, freeDeltaLimit='Other art chats can change drive space concurrently.',
                  nativeSourcesCachesTexturesRemoved=False, packedBanksRollbackChanged=False,
                  gameWrites=False, directoriesRemoved=0,
                  regeneration='Use original protected model scenes and committed export_all.py with a new output folder. Packed banks stay available for exact reinstall. Intermediate hashes remain historical; new Cycles pixels are not promised bit-identical.')
    (HERE / 'RECEIPT.json').write_text(json.dumps(result, indent=2) + '\n')
    print('CLEANUP COMPLETE:', removed, 'files;', result['GiBRemoved'], 'GiB;', len(protected), 'protected files unchanged;', len(remaining), 'remaining', flush=True)
    if stop_error or protected_error:
        raise RuntimeError('Cleanup stopped; actual removals/remaining paths and failed gate preserved in RECEIPT.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=['prepare', 'apply']); args = parser.parse_args()
    prepare() if args.mode == 'prepare' else apply()
