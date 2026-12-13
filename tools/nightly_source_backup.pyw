"""Nightly private source backup of this repository, windowless.

Started by the Scheduled Task "SHCDE Byzantine Source Backup" through pyw.exe
(never a console). It runs tools/gitlab_mirror.py --refresh once in a single
hidden console that every git, gh, glab and git-lfs child inherits: committed
history goes to GitLab and GitHub with identical converted IDs, and the
uncommitted working tree goes to the dated backup/worktree-YYYYMMDD branch
(the newest 7 are kept). See tools/GITLAB_MIRROR.md.

Pause: create _work/gitlab-mirror/NIGHTLY_PAUSE. Result of the last run:
_work/gitlab-mirror/nightly-status.json; full output in nightly-logs/.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '_work' / 'gitlab-mirror'
LOGS = BASE / 'nightly-logs'
STATUS = BASE / 'nightly-status.json'
LOCK = BASE / 'nightly.lock'
PAUSE = BASE / 'NIGHTLY_PAUSE'
LATEST = BASE / 'LATEST_PREPARED.json'
STORAGE = ROOT.parent / '.storage-maintenance' / 'Invoke-AIStorageMaintenance.ps1'
NO_WINDOW = 0x08000000
REQUIRED_GIB = 8          # conservative peak: worktree capture plus one prepared directory
KEEP_LOGS = 30
RUN_LIMIT_SECONDS = 7 * 3600


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def write_status(status):
    STATUS.write_text(json.dumps(status, indent=2) + '\n', encoding='utf-8')


def acquire():
    try:
        handle = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        if time.time() - LOCK.stat().st_mtime < 12 * 3600:
            return False
        LOCK.unlink()  # a run that died more than 12 hours ago
        handle = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(handle, str(os.getpid()).encode())
    os.close(handle)
    return True


def remove_tree(path):
    # Git writes its objects read-only, and Windows refuses to delete read-only files.
    def writable(function, item, _error):
        os.chmod(item, 0o700)
        function(item)
    shutil.rmtree(path, onexc=writable)


def console_python():
    # pyw.exe runs pythonw.exe; its sibling python.exe started with CREATE_NO_WINDOW
    # owns one hidden console, so no child process can open a window.
    executable = Path(sys.executable)
    candidate = executable.with_name('python.exe')
    return str(candidate if candidate.is_file() else executable)


def has_links(path):
    for current, folders, files in os.walk(path):
        for name in folders + files:
            item = Path(current) / name
            if item.is_symlink() or (hasattr(item, 'is_junction') and item.is_junction()):
                return True
    return False


def linked_targets():
    """Every object store some kept repository borrows from; never delete one of those."""
    targets = set()
    for alternates in list(BASE.glob('*/mirror.git/objects/info/alternates')) + \
            list(BASE.glob('*.git/objects/info/alternates')):
        for row in alternates.read_text(encoding='utf-8').splitlines():
            if row.strip():
                targets.add(Path(row.strip()).resolve())
    return targets


def remove_nightly(path, keep):
    """Delete a nightly-made directory only: never kept, never borrowed from, no links."""
    path = path.resolve()
    if path.parent != BASE.resolve() or '-nightly' not in path.name or path.name in keep or not path.is_dir():
        return False
    store = (path / 'mirror.git' / 'objects').resolve()
    if any(target == store or target.is_relative_to(path) for target in linked_targets()) or has_links(path):
        return False
    remove_tree(path)
    return True


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    status = {'started_utc': stamp(), 'result': None}
    if PAUSE.exists():
        status.update(result='paused', finished_utc=stamp())
        write_status(status)
        return 0
    if not acquire():
        status.update(result='skipped-another-run-active', finished_utc=stamp())
        write_status(status)
        return 0
    try:
        latest = json.loads(LATEST.read_text(encoding='utf-8'))
        baseline = BASE / latest['prepared']
        if not (baseline / 'plan.json').is_file():
            raise RuntimeError('LATEST_PREPARED.json names no prepared mirror.')
        check = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                                '-File', str(STORAGE), '-Mode', 'FreeSpace', '-ProtectPath', str(BASE),
                                '-RequiredGiB', str(REQUIRED_GIB)], capture_output=True, timeout=1800,
                               creationflags=NO_WINDOW)
        if check.returncode:
            status.update(result='skipped-free-space', detail=check.stdout.decode(errors='replace')[-1500:])
            return 1
        name = datetime.now().strftime('%Y-%m-%d') + '-nightly'
        work, counter = BASE / name, 2
        while work.exists() or work.with_name(work.name + '-source.git').exists():
            work, counter = BASE / f'{name}{counter}', counter + 1
        log = LOGS / (datetime.now().strftime('%Y%m%d-%H%M%S') + '.log')
        status.update(baseline=baseline.name, work=work.name, log=log.name)
        with log.open('wb') as output:
            run = subprocess.run([console_python(), '-B', str(ROOT / 'tools' / 'gitlab_mirror.py'), '--refresh',
                                  str(work), '--baseline', str(baseline), '--agent',
                                  'Nightly source backup (tools/nightly_source_backup.pyw)'],
                                 cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 creationflags=NO_WINDOW, timeout=RUN_LIMIT_SECONDS)
        finished = None
        for line in log.read_bytes().decode(errors='replace').splitlines():
            if line.startswith('{'):
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if entry.get('stage') == 'refresh finished':
                    finished = entry
        status.update(exit_code=run.returncode, summary=finished,
                      result='ok' if run.returncode == 0 else 'partial' if finished else 'failed')
        if run.returncode and not finished:
            status['tail'] = log.read_bytes().decode(errors='replace')[-3000:]
        # The frozen ref snapshot is disposable after the run. Keep the current and
        # previous nightly mirrors; older nightly ones go once nothing borrows from them.
        source = work.with_name(work.name + '-source.git')
        if source.is_dir() and not has_links(source):
            remove_tree(source)
        current = json.loads(LATEST.read_text(encoding='utf-8'))['prepared']
        keep = {current, baseline.name}
        status['removed'] = [path.name for path in sorted(BASE.glob('*-nightly*')) if remove_nightly(path, keep)]
        for old in sorted(LOGS.glob('*.log'))[:-KEEP_LOGS]:
            old.unlink()
        return 0 if run.returncode == 0 else 1
    except Exception as error:  # recorded for the author; the task itself never shows a window
        status.update(result='failed', error=repr(error))
        return 1
    finally:
        status['finished_utc'] = stamp()
        write_status(status)
        LOCK.unlink(missing_ok=True)


if __name__ == '__main__':
    sys.exit(main())
