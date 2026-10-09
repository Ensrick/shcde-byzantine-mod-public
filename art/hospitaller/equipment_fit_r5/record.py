"""Hash and sanitize bounded review evidence, with no private paths in Git."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--media', type=Path, required=True)
    parser.add_argument('--publish', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source_hash = sha(args.source)
    assert source_hash == '061be1cfa2faac87a6338d14b705905b0f462b402ed0e8625131ce8f39175ba5'
    fit = json.loads((args.root / 'candidate_b/fit.json').read_text())
    audit = json.loads((args.root / 'candidate_b/audit.json').read_text())
    assert audit['bounded_equipment_gate'] == 'PASS'
    assert sha(args.root / 'candidate_b/foot_equipment_r5.blend') == fit['candidate_sha256']
    media = json.loads((args.media / 'checks.json').read_text())
    for item in media['published']:
        assert sha(args.publish / item['name']) == item['sha256']
    records = {}
    for folder, name in [('baseline', 'orientation.json'), ('candidate_a', 'fit.json'),
                         ('candidate_a', 'audit.json'), ('diagnostic_baseline_evaluated', 'diagnostic.json'),
                         ('board_standoff_scan', 'scan.json'), ('views_baseline_b', 'render.json'),
                         ('views_b', 'render.json'), ('sword_pair_b', 'render.json'), ('grip_b', 'render.json')]:
        path = args.root / folder / name
        records[folder + '/' + name] = dict(sha256=sha(path), data=json.loads(path.read_text()))
    manifest = dict(date_utc=datetime.now(timezone.utc).isoformat(), issue='X-ORDERS-03',
        status='PROPOSED; user rendered verdict pending; no installation',
        author_reports=['Well, actually all of it, it looks very tiny',
                        'The heater shield from what I can see is practically backwards?'],
        superseded='Non-pommel-only enlargement proposal; no partial-only pass was saved.',
        source=dict(checkpoint='R4 fit B', sha256=source_hash), candidate=fit,
        audit=audit, evidence=records, media=media,
        source_rights='Same unresolved private Nordling/heater rights as R4; D remains credited CC BY4.0.',
        review=dict(method='Self-audit; final media visually opened before delivery',
                    limits=['Static ready idle only.', 'Other shield fits/actions/fresh cloth remain open.',
                            'No sprites, runtime, dependency or game changes.']))
    args.out.write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(source_sha256=source_hash, candidate_sha256=fit['candidate_sha256'],
                         verdict=audit['bounded_equipment_gate'], published=media['published'])), flush=True)


if __name__ == '__main__':
    main()
