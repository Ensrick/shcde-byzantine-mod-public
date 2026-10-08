"""Build an isolated owned-row commit specification from verified source receipts."""
import argparse
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    manifest = json.loads((HERE / 'manifest.json').read_text())
    ids = {'A': 'leeeck_oakeshott_xiv', 'B': 'vegu_soldiers_sword',
           'C': 'flukierjupiter_arming_sword', 'D': 'leeeck_arming_sword_241012'}
    credits = ['## Hospitaller downloaded sword evaluation - 2026-10-08', '',
               '| Source | Creator | Licence | Use |', '|---|---|---|---|']
    registry = {}
    change_notes = []
    for source in manifest['sources']:
        letter = source['id']
        license_name = 'CC BY-NC 4.0' if letter == 'B' else 'CC BY 4.0'
        title = source['title']
        use = 'Private evaluation only; not selected for distribution' if letter == 'B' else 'Local sword comparison; A selected for fitting'
        credits.append(f'| "{title}" | {source["creator"]} | {license_name} | {source["url"]}; {use} |')
        changes = f'Our changes to {source["creator"]}\'s {title}:'
        registry[ids[letter]] = dict(title=f'"{title}" by {source["creator"]} (Sketchfab)',
            licence=license_name, status='unapproved' if letter == 'B' else 'verified', prepared=[],
            creditsRows=[[f'"{title}"', source['creator'], license_name]], changes=changes,
            source=source['url'], note='Private isolated source evaluation only. Download archive UID matches official API. '
            'No unit sprites/install/distribution. Archive hashes, material reconstruction and rendered hashes '
            'recorded in art/hospitaller/sword_options_r1/manifest.json. ' +
            ('NonCommercial: excluded from public promotion without separate authorization.' if letter == 'B' else 'Source approval and unit-fit author review remain separate.'))
        change_notes += ['', changes, '- Original geometry preserved; uniform length normalization for comparison only.',
                    '- Supplied texture links restored where missing; shader reconstruction recorded in manifest.json.']
    credits += change_notes
    credits += ['', 'Primary Sketchfab API licences and matching download archive UIDs verified 2026-10-08.',
                'No source model/texture binaries are committed. Type XIV dark brown grip is the selected next fitting edit.']
    insertion = '\n'.join('    ' + line for line in json.dumps(registry, indent=2).splitlines()[1:-1]) + ',\n'
    old = json.loads(subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    def find(value):
        if isinstance(value, dict):
            if value.get('id') == 'X-ORDERS-03':
                return value['evidence']
            for child in value.values():
                if found := find(child):
                    return found
        if isinstance(value, list):
            for child in value:
                if found := find(child):
                    return found
    old_evidence = find(old)
    new_evidence = 'Foot sword/shield R1 ready-idle study retained, author-REJECTED2026-10-08 for downward shield tilt/body clipping and old sword. Missing shield/torso audit gate recorded in art/hospitaller/sword_options_r1/SHIELD_REJECTION.md. Four downloaded swords rendered/inspected with provenance; author selected Type XIV with dark brown grip. Equipment fitting, garment/loop contacts and author verdict remain OPEN. No attacks/export/runtime/install; art/hospitaller/sword_options_r1/README.md and manifest.json.'
    log = '2026-10-08 Sol (Hospitaller chat), sword options R1 DELIVERED: eight Cycles source previews and annotated comparison in Downloads; original topology retained. Official primary licenses/download UIDs and provenance registered. Author selected Type XIV/dark brown grip. R1 shield author-REJECTED and missing shield/torso gate recorded; fitting/animation verdict still OPEN. Original R1 preserved; no unit swap/export/game/runtime/install.'
    spec = dict(whole=[str(f.relative_to(REPO)).replace('\\', '/') for f in sorted(HERE.iterdir())
                       if f.suffix in ('.py', '.json', '.md')], rows=[
        dict(path='CREDITS.md', after=None, text='\n'.join(credits)),
        dict(path='tools/release/third_party_models.json', text='', replace=[['    "sword": {', insertion + '    "sword": {']]),
        dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[old_evidence, new_evidence]]),
        dict(path='ISSUES.md', text='', replace=[[old_evidence, new_evidence]]),
        dict(path='WORK_LOG.md', after=None, text=log)])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
    (args.out / 'message.txt').write_text('art(hospitaller): review downloaded one-handed swords and record shield rejection\n')
    print('Owned commit specification prepared; no shared file edit performed.')


if __name__ == '__main__':
    main()
