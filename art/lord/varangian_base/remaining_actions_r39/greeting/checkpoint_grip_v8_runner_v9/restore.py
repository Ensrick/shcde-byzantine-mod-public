"""Restore sanitized source templates exactly without changing existing files.

Pass the original repository binding to reproduce the reviewed byte hashes.
A different binding is not the reviewed freeze and is refused before writes.
This restores source/evidence only; it never launches a native process.
"""
from pathlib import Path
import argparse
import hashlib
import json


def sha(data):
    return hashlib.sha256(data).hexdigest()


def restore_bytes(package, repo):
    manifest = json.loads((package/'MANIFEST.json').read_text(encoding='utf-8'))
    bindings = {}
    for row in manifest['bindings']:
        value = str(repo.resolve())
        if row['separator'] == 'forward':
            value = value.replace('\\', '/')
        else:
            value = value.replace('/', '\\').replace('\\', '\\'*(2**row['escape_level']))
        bindings[row['marker'].encode('ascii')] = value.encode('utf-8')
    restored = {}
    for row in manifest['files']:
        payload = (package/row['payload']).resolve()
        assert payload.is_relative_to(package.resolve()), 'Payload escapes package'
        data = payload.read_bytes()
        assert sha(data) == row['sanitized_sha256'], ('Sanitized bytes changed', row['payload'])
        for marker, value in bindings.items():
            data = data.replace(marker, value)
        assert sha(data) == row['original_sha256'], ('Binding does not reproduce reviewed original', row['source_relative_path'])
        restored[row['source_relative_path']] = data
    return manifest, restored


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    assert not args.output.exists(), 'Output must be new; no existing file may be changed'
    manifest, restored = restore_bytes(package, args.repo)
    targets = {}
    for name, data in restored.items():
        target = (args.output/name).resolve()
        assert target.is_relative_to(args.output.resolve()), 'Target escapes owned output'
        targets[target] = data
    # Every payload and original byte hash is checked before any directory write.
    args.output.mkdir(parents=True, exist_ok=False)
    for target, data in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(data)
    receipt = dict(status='PASS exact source restoration only; no native launch',
                   files=len(targets), manifest_sha256=sha((package/'MANIFEST.json').read_bytes()),
                   original_sha256={name: sha(data) for name, data in restored.items()},
                   restored_file_sha256={name: sha((args.output/name).read_bytes()) for name in restored},
                   source_files_changed=False, native_launched=False)
    (args.output/'RESTORE_PROOF.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(json.dumps(dict(status=receipt['status'], files=len(targets))))


if __name__ == '__main__':
    main()
