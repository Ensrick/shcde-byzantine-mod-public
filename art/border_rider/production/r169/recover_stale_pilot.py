"""Preserve one exact stale R164 pilot so R165 can finish its complete raw input.

Planning is read-only apart from a new plan file. Apply never renders, exports,
deletes, installs, starts a worker, or changes a recipe/receipt. It archives the
failed evidence before atomically renaming the exact known owned derivative.
"""
import argparse
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

SOURCE = 'art/border_rider/production/r164/_work/finished/standing_aim_3'
RAW = 'art/border_rider/production/r164/_work/raw/standing_aim_3'
ARCHIVE = 'art/border_rider/production/r169/_work/preserved/standing_aim_3-finishedpilot-ff46b08a'
LOCK = 'art/border_rider/production/r165/_work/worker.lock'
OWN = 'art/border_rider/production/r169'
GiB = 1024 ** 3


class RecoveryRefused(RuntimeError):
    pass


def require(condition, reason):
    if not condition:
        raise RecoveryRefused(reason)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def write_new(path, value):
    with path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')


def pid_live(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x00100000, False, pid)
    if not handle:
        require(ctypes.get_last_error() == 87, 'Cannot establish worker absence')
        return False
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    try:
        status = kernel.WaitForSingleObject(handle, 0)
        require(status in (0, 258), 'Cannot establish worker termination state')
        return status == 258
    finally:
        kernel.CloseHandle(handle)


class PilotRecovery:
    def __init__(self, repo, known, process_live=pid_live):
        self.repo = Path(repo).resolve()
        self.known = known
        self.process_live = process_live
        require(known['schema'] == 'border-rider-known-stale-pilot/1' and
                known['action'] == 'standing_aim_3' and known['source'] == SOURCE,
                'Unknown pilot identity; this is not a general stale-output cleaner')

    def path(self, relative):
        relative = Path(relative)
        require(not relative.is_absolute() and '..' not in relative.parts, 'Unsafe relative path')
        value = self.repo / relative
        require(value.resolve().is_relative_to(self.repo), 'Path escaped the repository')
        # A renamed junction/link could affect unrelated preserved sources.
        for part in [value, *list(value.parents)[:len(relative.parts) - 1]]:
            if part.exists():
                require(not (getattr(part.lstat(), 'st_file_attributes', 0) & 0x400),
                        'Reparse point refused: ' + str(relative))
        return value

    def inventory(self, folder):
        require(folder.is_dir(), 'Known pilot directory is absent')
        result = {}
        for path in sorted(folder.iterdir()):
            require(path.is_file() and not (getattr(path.lstat(), 'st_file_attributes', 0) & 0x400),
                    'Unknown directory/link in the exact pilot')
            result[path.name] = dict(bytes=path.stat().st_size, sha256=sha(path))
        return result

    def verify_stopped_evidence(self):
        for relative, expected in self.known['controls'].items():
            require(sha(self.path(relative)) == expected, 'Frozen control changed: ' + relative)
        for relative, expected in self.known['evidence'].items():
            path = self.path(relative)
            require(path.stat().st_size == expected['bytes'] and sha(path) == expected['sha256'],
                    'Failure evidence changed: ' + relative)
            if relative.endswith('progress.json') or relative.endswith('resume_status.json'):
                state = json.loads(path.read_bytes())
                for key in ('worker_pid', 'child_pid', 'export_worker_pid'):
                    pid = state.get(key)
                    if pid is not None:
                        require(type(pid) is int and pid > 0 and not self.process_live(pid),
                                'An owned worker is live or unknown: ' + key)
    def snapshot(self, lock_token=None):
        lock = self.path(LOCK)
        require(not lock.exists() if lock_token is None else lock.read_bytes() == lock_token,
                'Worker lock exists or changed; no recovery permitted')
        self.verify_stopped_evidence()
        source = self.path(SOURCE)
        require(self.inventory(source) == self.known['pilotFiles'], 'Exact pilot inventory changed')
        require(sha(source / 'frames.json') == self.known['pilotReceiptSha256'], 'Pilot receipt changed')
        pilot = json.loads((source / 'frames.json').read_bytes())
        require(pilot['action'] == 'standing_aim_3' and pilot['complete'] is False and
                {(f['phase_index'], f['horse_facing']) for f in pilot['frames']} == {(i, 3) for i in range(64)},
                'Not the known incomplete one-facing pilot')
        raw_path = self.path(RAW + '/frames.json')
        require(sha(raw_path) == self.known['rawReceiptSha256'], 'Complete raw receipt changed')
        raw = json.loads(raw_path.read_bytes())
        require(raw['action'] == 'standing_aim_3' and raw['complete'] is True and
                len(raw['frames']) == 512 and
                {(f['phase_index'], f['horse_facing']) for f in raw['frames']} == {(i, f) for i in range(64) for f in range(8)},
                'Raw input is not complete64 by8')
        require(raw['input_sha256'] == pilot['input_sha256'], 'Pilot and raw source scenes differ')
        for category in ('atlas', 'semantic'):
            require(not self.path('art/border_rider/production/r164/_work/' + category + '/standing_aim_3').exists(),
                    'Unexpected downstream output needs separate review: ' + category)
        require(not self.path(ARCHIVE).exists(), 'Preservation destination already exists; inspect prior attempt')
        return dict(schema='border-rider-stale-pilot-recovery-plan/1', source=SOURCE, destination=ARCHIVE + '/finished',
                    recoverySourceSha256=sha(Path(__file__)),
                    knownSha256=hashlib.sha256(canonical(self.known)).hexdigest(),
                    rawReceiptSha256=self.known['rawReceiptSha256'], pilotReceiptSha256=self.known['pilotReceiptSha256'],
                    pilotInventorySha256=hashlib.sha256(canonical(self.known['pilotFiles'])).hexdigest(),
                    pilotFiles=len(self.known['pilotFiles']),
                    preservedEvidenceBytes=sum(v['bytes'] for v in self.known['evidence'].values()),
                    forbiddenActions=['render', 'export', 'install', 'delete', 'recipe changes', 'receipt changes'],
                    nextStep='R165 normal strict resume may create a new full finish; no output is accepted here')

    def verify_raw_pixels(self):
        """Content checks only, without decoding/rasterizing any original image."""
        raw = json.loads(self.path(RAW + '/frames.json').read_bytes())
        for frame in raw['frames']:
            key = f"{frame['phase_index']:03d}_{frame['horse_facing']}"
            require(frame['key'] == key and set(frame['images']) == {'lower', 'upper', 'lower_id', 'upper_id'},
                    'Malformed complete raw frame')
            for layer, image in frame['images'].items():
                require(image['path'] == key + '_' + layer + '.png', 'Unexpected raw image path')
                require(sha(self.path(RAW + '/' + image['path'])) == image['sha256'], 'Raw image changed: ' + image['path'])
            geometry = self.path(RAW + '/' + key + '.shadow.npz')
            require(frame['shadow_geometry'] == geometry.name and geometry.is_file() and geometry.stat().st_size > 0,
                    'Missing shadow input; no raw reuse')

    def apply(self, plan, plan_sha256):
        require(hashlib.sha256(canonical(plan)).hexdigest() == plan_sha256, 'Reviewed plan hash differs')
        # The same O_EXCL lock used by the production queue serializes the move.
        lock = self.path(LOCK)
        token = canonical(dict(pid=os.getpid(), kind='r169-pilot-preservation', plan=plan_sha256))
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        try:
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(token)
            require(self.snapshot(token) == plan, 'Current preimages differ from reviewed plan')
            self.verify_raw_pixels()
            # The copied evidence is about40MiB for this exact incident. No image
            # tree or raw/scene backup is copied; the pilot is renamed in place.
            evidence_bytes = plan['preservedEvidenceBytes'] + 1024 * 1024
            require(shutil.disk_usage(self.repo).free >= 200 * GiB + evidence_bytes, 'C working reserve would be crossed')
            archive = self.path(ARCHIVE)
            archive.mkdir(parents=True, exist_ok=False)
            require(os.stat(archive).st_dev == os.stat(self.path(SOURCE)).st_dev, 'Preservation must be same-volume')
            write_new(archive / 'known-pilot.json', self.known)
            write_new(archive / 'reviewed-plan.json', plan)
            write_new(archive / 'restore-instructions.json', dict(
                source=SOURCE, preserved=ARCHIVE + '/finished', expectedInventory=self.known['pilotFiles'],
                instructions='Stop and inspect on any failure. Restore only while worker lock is held, all workers absent, original path absent, and every preserved hash matches; rename finished back to source. Never overwrite newly generated finish output.'))
            for relative, expected in self.known['evidence'].items():
                target = archive / 'evidence' / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.path(relative), target)
                require(sha(target) == expected['sha256'], 'Evidence preservation failed: ' + relative)
            shutil.copyfile(self.path(RAW + '/frames.json'), archive / 'full-raw-frames.json')
            require(sha(archive / 'full-raw-frames.json') == plan['rawReceiptSha256'], 'Raw receipt preservation failed')
            # Recheck the complete finite pilot inventory immediately before the
            # only original-asset mutation. No general force or stale-file scan.
            self.verify_stopped_evidence()
            require(lock.read_bytes() == token, 'Worker lock changed during preservation')
            require(sha(self.path(RAW + '/frames.json')) == plan['rawReceiptSha256'], 'Raw receipt changed during preservation')
            require(self.inventory(self.path(SOURCE)) == self.known['pilotFiles'], 'Pilot changed before preservation')
            self.path(SOURCE).rename(archive / 'finished')
            require(self.inventory(archive / 'finished') == self.known['pilotFiles'], 'Preserved pilot verification failed')
            require(not self.path(SOURCE).exists() and sha(self.path(RAW + '/frames.json')) == plan['rawReceiptSha256'],
                    'Recovery postcondition failed; inspect retained preservation')
            result = dict(schema='border-rider-stale-pilot-preservation/1', completedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          reviewedPlanSha256=plan_sha256, pilotPreserved=True, rawReceiptUnchanged=True,
                          sourceNowAbsent=True, originalReceiptChecksUnchanged=True,
                          rawContentChecks='Recorded image hashes; shadow files checked for presence only (original receipt has no shadow hashes)',
                          exportStarted=False, installed=False)
            write_new(archive / 'result.json', result)
            return result
        finally:
            if lock.exists() and lock.read_bytes() == token:
                lock.unlink()


def assert_committed(repo):
    for name in ('recover_stale_pilot.py', 'known-pilot.json'):
        relative = OWN + '/' + name
        actual = (repo / relative).read_bytes().replace(b'\r\n', b'\n')
        committed = subprocess.check_output(['git', '-C', str(repo), 'show', 'HEAD:' + relative])
        require(actual == committed, 'Recovery requires exact committed source: ' + relative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('plan', 'apply'))
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--plan-sha256', help='SHA256 of canonical JSON printed by plan; required for apply')
    args = parser.parse_args()
    own = Path(__file__).resolve().parent
    repo = own.parents[3]
    known = json.loads((own / 'known-pilot.json').read_bytes())
    recovery = PilotRecovery(repo, known)
    if args.mode == 'plan':
        plan = recovery.snapshot()
        write_new(args.plan, plan)
        print(json.dumps(dict(plan=str(args.plan.resolve()), planSha256=hashlib.sha256(canonical(plan)).hexdigest(),
                              applied=False, rawPixelsNotHashed=True)))
    else:
        require(args.plan_sha256 is not None, 'An exact reviewed plan hash is required')
        assert_committed(repo)
        plan = json.loads(args.plan.read_bytes())
        print(json.dumps(recovery.apply(plan, args.plan_sha256)))


if __name__ == '__main__':
    main()
