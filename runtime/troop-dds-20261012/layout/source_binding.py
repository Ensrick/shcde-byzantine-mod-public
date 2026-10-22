"""Bound one-bank committed-export provenance; no build/install or asset discovery."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import subprocess

AREA = 'runtime/troop-dds-20261012/layout/'
SOURCES = ('.gitattributes', 'block_repacker.py', 'transport_checks.py', 'produce_bank.py',
           'source_binding.py', 'layout_overlay.py', 'generate_layout_index.py', 'checks.py',
           'contracts/br-body-top-2048.overlay-template.json', 'contracts/source-manifest.json',
           'contracts/source-frames.tsv', 'evidence/TRIAL_RESULT.json', 'evidence/SOURCE_FREEZE.json',
           'evidence/CLOSED_QUALIFICATION.json', 'evidence/FINAL_READBACK.json',
           'provenance/qualified_single_bank_trial.py.txt', 'provenance/qualified_synthetic_fixture.py.txt',
           'provenance/qualified_block_repacker.py.txt', 'provenance/qualified_transport_checks.py.txt')
ORIGINALS = dict(block_repacker='block_repacker.py', transport_checks='transport_checks.py',
                 single_bank_trial='real_trial.py', synthetic_fixture='synthetic_fixture.py')
EXTRA_SOURCES = ('runtime/troop-dds-20261012/transform/release.py',
                 'runtime/troop-dds-20261012/transform/asset_gate.py',
                 'runtime/troop-dds-20261012/release/capture_stack.py',
                 'runtime/troop-dds-20261012/release/transaction.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


@dataclass(frozen=True)
class SourceCommitBinding:
    commit: str
    source_root: Path
    files: tuple
    historical_source_correspondence: tuple

    @classmethod
    def verify(cls, repo, source_root, commit):
        require(re.fullmatch('[0-9a-f]{40}', commit) is not None, 'Exact source commit required')
        kind = subprocess.run(['git', '-C', str(repo), 'cat-file', '-t', commit],
                              capture_output=True, timeout=10, check=False)
        require(kind.returncode == 0 and kind.stdout == b'commit\n', 'Exact commit object required')
        result = []
        for relative in [*(AREA + name for name in SOURCES), *EXTRA_SOURCES]:
            name = relative.removeprefix(AREA)
            path = source_root / relative
            require(path.is_file() and path.stat().st_size <= 512 * 1024, 'Bounded committed source missing: ' + relative)
            exported = path.read_bytes()
            size = subprocess.run(['git', '-C', str(repo), 'cat-file', '-s', commit + ':' + relative],
                                  capture_output=True, timeout=10, check=False)
            require(size.returncode == 0 and len(size.stdout) <= 32 and size.stdout.strip().isdigit() and
                    int(size.stdout) <= 512 * 1024, 'Committed source unreadable: ' + relative)
            process = subprocess.run(['git', '-C', str(repo), 'cat-file', 'blob', commit + ':' + relative],
                                     capture_output=True, timeout=10, check=False)
            require(process.returncode == 0 and len(process.stdout) == int(size.stdout), 'Committed source unreadable: ' + relative)
            blob = process.stdout
            binary = name.startswith(('contracts/', 'evidence/', 'provenance/'))
            require(blob == exported if binary else blob.replace(b'\r\n', b'\n') == exported.replace(b'\r\n', b'\n'),
                    'Source export differs from commit: ' + relative)
            result.append(dict(path=relative, bytes=len(exported), exportSHA256=sha(exported),
                               gitBlobBytes=len(blob), gitBlobSHA256=sha(blob),
                               byteRelation='RAW_EXACT' if blob == exported else 'LINE_ENDINGS_ONLY'))
        frozen_raw = (source_root / AREA / 'evidence/SOURCE_FREEZE.json').read_bytes()
        require(sha(frozen_raw) == 'fb0cfd80c6adf82ffd6e808dbb3d9341ac3b5e7837a23872330069e40fff7d7f',
                'Historical private source freeze differs')
        frozen = json.loads(frozen_raw)
        history = []
        for label, original in ORIGINALS.items():
            pins = [p for p in frozen['files'] if PureWindowsPath(p['path']).name == original]
            require(len(pins) == 1, 'Historical producer source pin missing')
            archive = (source_root / AREA / ('provenance/qualified_' + label + '.py.txt')).read_bytes()
            require(len(archive) == pins[0]['bytes'] and sha(archive) == pins[0]['sha256'],
                    'Historical source archive differs')
            active = label in ('block_repacker', 'transport_checks')
            if active:
                current = (source_root / AREA / original).read_bytes()
                require(current.replace(b'\r\n', b'\n') == archive.replace(b'\r\n', b'\n'),
                        'Qualified pure block algorithm changed')
            history.append(dict(originalSource=pins[0], archive=AREA + 'provenance/qualified_' + label + '.py.txt',
                                relation='PURE_ALGORITHM_UNCHANGED_EXCEPT_LINE_ENDINGS' if active else
                                'HISTORICAL_ARCHIVE_ONLY_NEW_IO_AND_FIXTURE_REVIEWED_SEPARATELY'))
        return cls(commit, source_root.resolve(), tuple(result), tuple(history))

    def report(self):
        return dict(sourceCommit=self.commit, sourceRoot=str(self.source_root), files=self.files,
                    historicalSourceCorrespondence=self.historical_source_correspondence,
                    originalTrialExecutedFromCommit=False,
                    historicalTrialAuthority='Exact frozen private evidence, preserved separately; not relabeled as committed execution')

    def bookend(self, repo):
        require(self == self.verify(repo, self.source_root, self.commit), 'Committed source export changed during action')
