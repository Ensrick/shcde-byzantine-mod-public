"""Recover original source commit IDs from the private mirror's provenance branch.

Writes Git objects and refs/recovered-source/* in an explicitly chosen clone.
It never checks out files or changes its main branch, index or working files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def run(repository, *args, **kwargs):
    return subprocess.check_output(['git', '-C', str(repository), *args], **kwargs)


def recover(repository, metadata, fetch_lfs=False):
    document = json.loads((metadata / 'manifest.json').read_text(encoding='utf-8'))
    pack = metadata / 'original-objects.pack'
    actual = hashlib.file_digest(pack.open('rb'), 'sha256').hexdigest()
    if actual != document['original_objects_pack_sha256']:
        raise RuntimeError('Original-object pack hash mismatch.')
    if fetch_lfs:
        subprocess.run(['git', '-C', str(repository), 'lfs', 'fetch', '--all', 'origin'], check=True)
    env = run(repository, 'lfs', 'env').decode()
    storage = Path(next(line.split('=', 1)[1] for line in env.splitlines()
                        if line.startswith('LocalMediaDir=')))
    for blob in document['restored_lfs_blobs']:
        oid = blob['lfs_oid']
        file = storage / oid[:2] / oid[2:4] / oid
        if not file.exists() or file.stat().st_size != blob['size']:
            raise RuntimeError(f'Missing LFS object {oid}; fetch LFS before recovery.')
        with file.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != oid:
                raise RuntimeError(f'LFS hash mismatch: {oid}')
        restored = run(repository, 'hash-object', '-w', '--no-filters', str(file)).decode().strip()
        if restored != blob['original_git_oid']:
            raise RuntimeError('Recovered Git blob differs from the original.')
    with pack.open('rb') as stream:
        subprocess.run(['git', '-C', str(repository), 'index-pack', '--stdin'], stdin=stream,
                       stdout=subprocess.DEVNULL, check=True)
    expected = (metadata / 'original-object-ids.txt').read_bytes()
    checked = run(repository, 'cat-file', '--batch-check=%(objectname) %(objecttype)', input=expected)
    if b' missing' in checked or len(checked.splitlines()) != document['original_object_count']:
        raise RuntimeError('Original history has missing objects after recovery.')
    for ref, oid in document['source_refs'].items():
        recovered = 'refs/recovered-source/' + ref.removeprefix('refs/')
        prior = subprocess.run(['git', '-C', str(repository), 'rev-parse', '--verify', recovered],
                               capture_output=True, text=True)
        if prior.returncode == 0 and prior.stdout.strip() != oid:
            raise RuntimeError(f'Recovered ref already points elsewhere: {recovered}')
        if prior.returncode:
            run(repository, 'update-ref', recovered, oid, '')
    subprocess.run(['git', '-C', str(repository), 'fsck', '--full', '--no-dangling'],
                   stdout=subprocess.DEVNULL, check=True)
    print(json.dumps({'recovered_original_objects': document['original_object_count'],
                      'source_head': document['source_refs']['refs/heads/main'],
                      'source_refs': len(document['source_refs'])}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--fetch-lfs', action='store_true')
    args = parser.parse_args()
    recover(args.repository.resolve(), args.metadata.resolve(), args.fetch_lfs)
