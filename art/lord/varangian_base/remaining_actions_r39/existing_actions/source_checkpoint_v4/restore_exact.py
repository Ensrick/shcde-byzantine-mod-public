"""Validate/reconstruct exact local frozen bytes; never edit their originals."""
from pathlib import Path
import argparse
import hashlib
import json

OWN = Path(__file__).resolve().parent
PREFIX = 'art/lord/varangian_base/remaining_actions_r39/existing_actions/'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def binding_values(repo_root, bundled_python):
    values = {}
    for name, supplied in [('REPO', repo_root), ('PYTHON', bundled_python)]:
        slash = str(supplied).replace('\\', '/').rstrip('/')
        backslash = slash.replace('/', '\\')
        for mode, value in [('SLASH', slash), ('WINDOWS', backslash),
                            ('JSON_WINDOWS', backslash.replace('\\', '\\\\'))]:
            values[('@@' + name + '_' + mode + '@@').encode()] = value.encode()
    return values


def reconstruct(row, values):
    copy_path = (OWN / row['copy']).resolve()
    assert copy_path.is_relative_to(OWN.resolve()), 'Checkpoint path escaped'
    sanitized = copy_path.read_bytes()
    assert digest(sanitized) == row['copy_sha256'], 'Changed sanitized copy'
    for marker, count in row['binding_marker_counts'].items():
        assert sanitized.count(marker.encode()) == count, 'Changed marker count'
    restored = sanitized
    for marker, value in values.items():
        restored = restored.replace(marker, value)
    assert digest(restored) == row['original_sha256'], 'Bindings do not reproduce frozen original'
    assert len(restored) == row['original_bytes'], 'Restored size mismatch'
    assert row['source'].startswith(PREFIX), 'Unowned restore source'
    return restored


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo-root', required=True)
    parser.add_argument('--bundled-python', required=True)
    parser.add_argument('--output-root', type=Path,
                        help='Optional NEW directory. Omit for inverse-hash proof only.')
    args = parser.parse_args()
    manifest = json.loads((OWN / 'MANIFEST.json').read_text())
    values = binding_values(args.repo_root, args.bundled_python)
    rows = manifest['sources']
    assert len({row['source'] for row in rows}) == len(rows)
    # Validate every inverse before performing any optional write.
    data = [(row, reconstruct(row, values)) for row in rows]
    if args.output_root is not None:
        output = args.output_root.resolve()
        assert not output.exists(), 'Only a new isolated directory may be written'
        assert not output.is_relative_to(Path(args.repo_root).resolve()), 'Do not overwrite checkout'
        output.mkdir(parents=True)
        for row, original in data:
            target = output / row['source']
            assert target.resolve().is_relative_to(output), 'Target path escaped'
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(original)
            assert digest(target.read_bytes()) == row['original_sha256']
    print(json.dumps(dict(status='PASS exact inverse hashes', files=len(data),
                          written=args.output_root is not None,
                          native_launched=False, actor_saved=False)))


if __name__ == '__main__':
    main()
