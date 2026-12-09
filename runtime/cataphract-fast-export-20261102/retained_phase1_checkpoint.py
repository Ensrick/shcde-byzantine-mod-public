"""Read-only replay of one saved resident2 checkpoint, never launch authority.

Normal ClosedFastCheckpoint.load remains unchanged and requires the live source
cohort. This separate reader authenticates saved helper bytes against immutable
Git blobs, then reuses the complete maintained metadata/stream/retirement checks.
It never executes historical Python, writes receipts or supplies a bank_proof.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import subprocess
import time

import action_export as driver
from action_pilot import ClosedFastCheckpoint, ResidentWindow

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SOURCE = '0aaa3c79809691620e66051222485209a7d8d5d6'
RELATIVE = '_work/cataphract-fast-export-20261102/ordinary_resident2_20261201_admission_retry_1/PARENT_CLOSED_WINDOW.json'
PROOF_SHA = 'e796658fee2b86c052b9bee1602ec1362ddab9ef766059e4f76b2660077591a3'
WORKER_SHA = 'b05df2579f52262ca5b395c86136c3b27f53dead24a7f017729d5277aa99972b'
VERIFIER_PINS = {
    'action_pilot.py': 'f87befa55221c57009546aa9ba8496d803816aecedfd20efeda483d358c025c5',
    'action_export.py': '27b9ff698b0f87a71ec365c8293478b0856feacd2c27d19b03781b0b41cd9c16',
}


def need(value, message):
    if not value:
        raise ValueError(message)


class _CapturedSources:
    """Saved-byte witnesses checked against Git, without historical execution."""
    def __init__(self, policy, report):
        self.expected, self.verified = {}, {}
        self.started = time.monotonic()
        rows = [(ROOT / key, value) for key, value in policy['source_files'].items()]
        rows += [(Path(value['path']), value) for value in report['sources']]
        need(0 < len(rows) <= 160, 'Bounded captured source census required')
        for path, value in rows:
            relative = path.relative_to(ROOT).as_posix()
            need(not path.is_symlink() and path.resolve() == path
                 and re.fullmatch(r'[A-Za-z0-9_./-]{1,256}', relative)
                 and '..' not in Path(relative).parts, 'Canonical project source path required')
            pin = {key: value[key] for key in ('bytes', 'sha256')}
            need(type(pin['bytes']) is int and 0 < pin['bytes'] <= 256 * 1024
                 and type(pin['sha256']) is str and re.fullmatch('[0-9a-f]{64}', pin['sha256']),
                 'Bounded exact captured helper pin required')
            need(relative not in self.expected or self.expected[relative] == pin,
                 'Conflicting captured source witnesses')
            self.expected[relative] = pin
        need(sum(row['bytes'] for row in self.expected.values()) <= 32 * 1024**2,
             'Captured helper byte budget exceeded')

    def __call__(self, path, source):
        need(source == SOURCE, 'Retained source reference differs')
        relative = Path(path).relative_to(ROOT).as_posix()
        need(relative in self.expected, 'Helper absent from the saved source census')
        if relative not in self.verified:
            remaining = 40 - (time.monotonic() - self.started)
            need(remaining > 0, 'Captured source verification deadline exceeded')
            result = subprocess.run(['git', '-C', str(ROOT), 'show', SOURCE + ':' + relative],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                timeout=min(5, remaining), check=True,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            need(0 < len(result.stdout) <= 256 * 1024 and not result.stderr,
                 'Bounded committed source blob required')
            canonical = result.stdout
            need(b'\r\n' not in canonical, 'Expected committed LF helper bytes')
            forms = {canonical, canonical.replace(b'\n', b'\r\n')}
            wanted = self.expected[relative]
            matches = [raw for raw in forms if len(raw) == wanted['bytes']
                       and hashlib.sha256(raw).hexdigest() == wanted['sha256']]
            need(len(matches) == 1, 'Saved helper bytes differ from captured Git source: ' + relative)
            self.verified[relative] = dict(wanted)
        return dict(path=str(path), source_ref=source, **self.verified[relative])


@dataclass
class RetainedPhaseOneCheckpoint:
    """QA data only. Deliberately has no mint, bank_proof or START capability."""
    progress: dict
    prefixes: dict
    done: int
    terminal: bool
    files: list
    source_audit: dict

    @classmethod
    def load(cls, proof, *, bank, action, source_ref, resident_window,
             original_facing_groups):
        need(type(proof) is dict and set(proof) == {'path', 'bytes', 'sha256'}
             and proof['path'] == str(ROOT / RELATIVE) and proof['bytes'] == 15984
             and proof['sha256'] == PROOF_SHA, 'Only the exact retained resident2 proof is supported')
        need(action == 'lance_walk' and source_ref == SOURCE
             and type(resident_window) is ResidentWindow
             and resident_window.record == dict(action=action, maxPhases=2)
             and original_facing_groups is True, 'Exact retained phase1 scope required')
        for name, expected in VERIFIER_PINS.items():
            need(driver.sha(HERE / name) == expected, 'Maintained verifier changed: ' + name)
        body = driver.pinned(proof)
        bank = Path(bank).resolve()
        need(body['schema'] == ClosedFastCheckpoint.SCHEMA
             and body['mode'] == 'resident-closed-window' and body['bank'] == str(bank)
             and body['action'] == action and body['source_ref'] == source_ref
             and body['worker_sha256'] == WORKER_SHA
             and body['resident_window'] == resident_window.record, 'Captured checkpoint scope differs')
        snapshot = Path(body['progress_snapshot']['path'])
        need(snapshot == ROOT / (RELATIVE + '.progress.json')
             and snapshot.resolve() == snapshot and snapshot.stat().st_nlink == 1,
             'Exact private retained progress snapshot required')
        progress = driver.pinned(body['progress_snapshot'])
        need(snapshot.read_bytes() == (bank / action / 'progress.json').read_bytes(),
             'Retained bank no longer matches its saved progress')
        policy = driver.pinned(body['policy'])
        report = driver.pinned(body['supervision'])
        sources = _CapturedSources(policy, report)
        need(sources(HERE / 'action_export.py', SOURCE)['sha256'] == WORKER_SHA,
             'Captured worker source differs')
        inspected = ClosedFastCheckpoint._inspect(bank, action, source_ref, body['supervision'], sources,
            resident_window=resident_window, original_facing_groups=True)
        need(progress == inspected['progress'] and body['prefixes'] == progress['prefixes']
             and body['policy'] == progress['fast_policy'] and body['completion'] == progress['fast_completion']
             and body['recipe'] == inspected['recipe'] and inspected['done'] == 2
             and inspected['terminal'] is False, 'Retained checkpoint bindings differ')
        need(set(sources.expected) == set(sources.verified), 'Some captured helpers were not authenticated')
        files = [Path(proof['path']), snapshot, bank / action / 'progress.json', *inspected['files']]
        return cls(progress, progress['prefixes'], 2, False, files,
            dict(schema='cat-read-only-captured-source-audit/1', sourceRef=SOURCE,
                 helpers=len(sources.verified), historicalPythonExecuted=False,
                 sourceWitnesses=dict(sources.verified), runtimeAuthority=False,
                 qualityVerified=False, sourceReplayQualified=False))
