"""Prepare reversible text-only snapshots without changing frozen local sources."""
import argparse
import hashlib
import json
import re
from pathlib import Path

OWN = Path(__file__).resolve().parent
SHA = lambda value: hashlib.sha256(value).hexdigest()


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--roots', type=Path, required=True, help='Trusted untracked JSON root configuration')
    args = parser.parse_args()
    repo = args.repo.resolve()
    work = args.work.resolve()
    assert not work.exists() and not (OWN / 'MANIFEST.json').exists(), 'Fresh owned archive/work required'
    work.mkdir(parents=True)
    unit = repo / 'art/lord/varangian_base/remaining_actions_r39'
    original_source = unit / 'media/review_reel_v1'
    roots = json.loads(args.roots.read_text(encoding='utf-8-sig'))
    assert set(roots) == {'WORK', 'BACKUP', 'LEGACY_BACKUP', 'BLENDER', 'WINDOWS', 'USER'}, 'Complete external roots required'
    assert all(isinstance(value, str) and '\n' not in value and '\r' not in value for value in roots.values())
    roots['REPO'] = str(repo)
    outputs = Path(roots['WORK']) / 'Lord_Remaining_Actions_R39/media/review_reel_v1'
    transport = Path(roots['WORK']) / 'Lord_Remaining_Actions_R39/reviews/reel_transport_audit_v1'
    # These are explicit reversible root markers, not defaults for launching.
    bindings = {}
    for label, root in roots.items():
        forward = root.replace('\\', '/')
        backward = forward.replace('/', '\\')
        for suffix, value in [('FWD', forward), ('BSL', backward), ('ESC', backward.replace('\\', '\\\\'))]:
            bindings[f'__R39_BIND_{label}_{suffix}__'] = value
    sorted_bindings = sorted(bindings.items(), key=lambda pair: len(pair[1]), reverse=True)

    def sanitize(text):
        for marker, value in sorted_bindings:
            text = text.replace(value, marker)
        assert re.search(r'Users[\\/]+[A-Za-z]+[\\/]', text) is None, 'Unbound personal user path'
        return text

    frozen = json.loads((original_source / 'DELIVERY_FREEZE.json').read_text())
    for row in frozen['source_and_review_files']:
        assert SHA(Path(row['path']).read_bytes()) == row['sha256'], 'Original delivery source changed'
    for row in frozen['external_deliverables'] + frozen['sheets']:
        assert SHA(Path(row['path']).read_bytes()) == row['sha256'], 'Original frozen delivery changed'

    originals = [(path, Path('files/source') / path.relative_to(original_source))
                 for path in sorted(original_source.rglob('*')) if path.is_file() and '__pycache__' not in path.parts]
    for name, path in {
        'common.py': unit / 'media/common.py',
        'common_eevee.py': unit / 'signature_memory/rest_eevee_motion_v1/common_eevee.py',
        'pixel_guard.py': unit / 'media/pixel_guard.py',
    }.items():
        originals.append((path, Path('files/helpers') / name))
    for prefix in ['', 'timing_fix_v2', 'timing_fix_v3']:
        directory = outputs / prefix
        for path in sorted(directory.iterdir()):
            if path.is_file() and path.suffix in {'.json', '.log'}:
                originals.append((path, Path('files/evidence') / prefix / path.name))
    assert (transport / 'TRANSPORT_AUDIT.json').exists(), 'Completed independent transport evidence required'
    for path in sorted(transport.iterdir()):
        if path.is_file() and path.suffix in {'.json', '.py'}:
            originals.append((path, Path('files/transport') / path.name))
    files = []
    original_hashes = {}
    for source, target in originals:
        raw = source.read_bytes()
        original_hashes[str(source)] = SHA(raw)
        text = raw.decode('utf-8')
        assert '__R39_BIND_' not in text, 'Original contains reserved marker'
        lines = text.split('\n')
        crlf = [index for index, line in enumerate(lines) if line.endswith('\r')]
        normalized = '\n'.join(line[:-1] if line.endswith('\r') else line for line in lines)
        assert '\r' not in normalized, 'Bare carriage return requires explicit treatment'
        sanitized = sanitize(normalized)
        data = sanitized.encode('utf-8')
        target = target.with_name(target.name + '.snap')
        write_new(OWN / target, data)
        files.append({
            'path': target.as_posix(), 'source_locator': sanitize(str(source)), 'original_filename': source.name,
            'original_sha256': SHA(raw), 'original_bytes': len(raw), 'sanitized_sha256': SHA(data),
            'sanitized_bytes': len(data), 'bindings': sorted(marker for marker in bindings if marker in sanitized),
            'original_crlf_line_indices': crlf, 'role': 'Reversible text archive; not a launchable or acceptance'
        })
    manifest = {
        'schema': 'lord_r39_reversible_review_reel_checkpoint/1',
        'files': files, 'binding_markers': sorted(bindings),
        'scope': 'Exact source/clock refusal/final recipe and delivery/pixel/independent transport provenance only. Body-only, cape absent, contacts and artist approval pending.',
        'media_and_native_assets_excluded': True, 'local_bindings_external': True,
        'original_delivery_freeze_sha256': SHA((original_source / 'DELIVERY_FREEZE.json').read_bytes()),
        'generator_sha256': SHA(Path(__file__).read_bytes()),
    }
    write_new(OWN / 'MANIFEST.json', (json.dumps(manifest, indent=2) + '\n').encode())
    write_new(work / 'LOCAL_BINDINGS.json', (json.dumps(bindings, indent=2) + '\n').encode())
    for source, expected in original_hashes.items():
        assert SHA(Path(source).read_bytes()) == expected, 'Original changed during archive copy'
    print(json.dumps({'status': 'PASS PREPARED REVERSIBLE ARCHIVE', 'files': len(files),
                      'originals_unchanged': True, 'payload_bytes': sum(row['sanitized_bytes'] for row in files),
                      'bindings_local': str(work / 'LOCAL_BINDINGS.json'),
                      'manifest_sha256': SHA((OWN / 'MANIFEST.json').read_bytes()), 'native_launches': 0}, indent=2))


if __name__ == '__main__':
    main()
