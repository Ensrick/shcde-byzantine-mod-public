"""Prepare only owned files and exact X-ORDERS-03/shared-ledger row changes."""
import argparse
import json
import subprocess
from pathlib import Path


def find_item(data, item_id):
    if isinstance(data, dict):
        if data.get('id') == item_id:
            return data
        for value in data.values():
            result = find_item(value, item_id)
            if result:
                return result
    elif isinstance(data, list):
        for value in data:
            result = find_item(value, item_id)
            if result:
                return result
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    head = subprocess.check_output(['git', '-C', str(args.repo), 'show', 'HEAD:PROJECT_WORK_ITEMS.json'])
    old = find_item(json.loads(head), 'X-ORDERS-03')['evidence']
    extra = (' R5 PROPOSED2026-10-08: latest author requests entire weapon larger and reports backward heater; '
             'non-pommel-only proposal superseded. Whole sword uniformly1.25 around unchanged physical fist; '
             'heater front corrected around actual846-vertex grip, board stand-off0.085 and remapped rivet mirror. '
             'R4 orientation RED forward-dot-0.997/board-body280 pairs atframe270; failed A preserved with peak143 pairs. '
             'B fresh-open GREEN0 glove-metal/board-body pairs in16 actual phases;151 unchanged rig/mount samples, '
             '74 original mesh signatures/all source actions and nine copied geometry/UV signatures unchanged. '
             'Evaluated copied surfaces match rigid transforms within0.0000011; exact25 percent all-part scale. '
             'Four inspected/readback-verified Downloads sheets include matched fixed-scale before/after, five body angles '
             'and three unobstructed fist details. Author verdict, strap compression/full actions/fresh cloth/other fits '
             'remain OPEN. No sprites/runtime/dependencies/install/game changes. '
             'art/hospitaller/equipment_fit_r5/manifest.json and FAILURE_REVIEW.md.')
    new = old + extra
    log = ('| 2026-10-08 | Sol (Codex, Hospitaller chat) | ~~Equipment fit R5~~ | '
           'art/hospitaller/equipment_fit_r5/, own X-ORDERS-03/design/evidence rows | '
           'PROPOSED: whole sword+25 percent, actual wood-grip heater turn and board clearance; copied Mirror remapped. '
           'Failed R4/A retained; B0 actual glove-metal/board-body pairs in16 phases,151 preserved body/mount samples, '
           '74 source meshes/actions and nine copies preserved. Four inspected Downloads PNGs with exact readback hashes. '
           'Author/full motion/fresh cloth/other shield fits pending; no sprite/runtime/dependency/install/game/desktop changes |')
    design = ('## Hospitaller Equipment Correction R5 (2026-10-08)\n'
              'The author supersedes the non-pommel-only enlargement request: "Well, actually all of it, '
              'it looks very tiny". Enlarge the whole one-handed sword, retaining D Arming Sword241012 octagonal '
              'pommel, dark-brown grip and original physical hand pose. The author also reports the heater '
              '"practically backwards"; its painted face must point outward with a real palm attachment. '
              'The 25-percent candidate is an agent-chosen review amount, not an approved final scale. '
              'Keep R4 and approved transfers unchanged; no complete action or installation approval is inferred.')
    folder = args.repo / 'art/hospitaller/equipment_fit_r5'
    whole = [p.relative_to(args.repo).as_posix() for p in folder.iterdir()
             if p.suffix in ['.py', '.md', '.json']]
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='',
                 replace=[[json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1]]]),
            dict(path='ISSUES.md', text='', replace=[[old, new]]),
            dict(path='DESIGN.md', after=None, text=design),
            dict(path='WORK_LOG.md', after='# Work log: who is editing what right now', text=log)]
    spec = dict(whole=sorted(whole), rows=rows)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
    (args.out / 'message.txt').write_text('art(hospitaller): enlarge complete sword and correct heater face and grip\n')
    print(json.dumps(dict(whole_files=len(whole), owned_rows=len(rows))), flush=True)


if __name__ == '__main__':
    main()
