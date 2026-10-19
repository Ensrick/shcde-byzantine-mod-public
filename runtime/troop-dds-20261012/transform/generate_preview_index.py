"""Generate the owning Preview's compile input from an explicitly pinned contract.

This command writes one C# source file. It never reads atlas payloads, builds an
assembly, installs files, or emits the nondeployable prepare/check stub.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from release import generate_preview_trusted_index

CONTRACT_CAP = 8 * 1024 * 1024
SOURCE_CAP = 128 * 1024


def fingerprint(value):
    if not re.fullmatch('[0-9a-f]{64}', value):
        raise argparse.ArgumentTypeError('An exact lowercase SHA-256 is required.')
    return value


def read_contract(path, expected):
    with path.open('rb') as stream:
        raw = stream.read(CONTRACT_CAP + 1)
    if len(raw) > CONTRACT_CAP or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('The bounded accepted-contract bytes differ from their explicit SHA-256.')
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract', type=Path, required=True)
    parser.add_argument('--contract-sha256', type=fingerprint, required=True)
    parser.add_argument('--data-sha256', type=fingerprint, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    contract, output = args.contract.resolve(), args.out.resolve()
    if output.exists() or not output.parent.is_dir():
        raise ValueError('A fresh output file in an existing owned directory is required.')
    raw = read_contract(contract, args.contract_sha256)
    mapping = json.loads(raw)
    descriptor, temporary = tempfile.mkstemp(prefix='.preview-index-', suffix='.cs', dir=str(output.parent))
    os.close(descriptor)
    temporary = Path(temporary)
    assert temporary.resolve().parent == output.parent
    try:
        rows = generate_preview_trusted_index(mapping, temporary, code_only=False)
        with temporary.open('rb') as stream:
            source = stream.read(SOURCE_CAP + 1)
        if len(source) > SOURCE_CAP or hashlib.sha256(source).hexdigest() != args.data_sha256:
            raise ValueError('The generated C# bytes differ from the explicit recipe-bound data SHA-256.')
        if read_contract(contract, args.contract_sha256) != raw:
            raise ValueError('The accepted contract changed during generation.')
        with output.open('xb') as stream:
            stream.write(source)
    finally:
        temporary.unlink()
    print(json.dumps({'generatedSource': str(output), 'bytes': len(source),
        'sha256': args.data_sha256, 'contract': str(contract),
        'contractSHA256': args.contract_sha256, 'registrations': len(rows),
        'projectProperty': 'DdsPreviewPageIndexDataSource', 'buildOrInstallPerformed': False}))


if __name__ == '__main__':
    main()
