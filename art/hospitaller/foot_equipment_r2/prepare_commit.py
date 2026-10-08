"""Prepare only owned equipment source files and delivery-board rows for rowcommit."""
import argparse
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    head = json.loads(subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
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
    old = find(head)
    evidence = 'R1 shield/sword author rejection retained. Author selected Type XIV/dark brown grip; R2 D PROPOSED equipment fit uses original grasp and coupled45-degree forearm roll. Saved151 half-frame source/socket/grip checks pass,16 actual torso phases baseline RED10 vs candidate0; four body/grip angles and Downloads pages inspected. Gear/strap author verdict, full action pixel review and fresh cloth/loop remain OPEN; no attacks/export/runtime/install. art/hospitaller/foot_equipment_r2/README.md and manifest.json; prior failure art/hospitaller/sword_options_r1/SHIELD_REJECTION.md.'
    log = '2026-10-08 Sol (Hospitaller chat), Type XIV/foot shield R2 PROPOSED: selected original Type XIV with reversible dark brown grip fitted to original right-hand grasp; coupled45-degree forearm pronation makes heater upright. Saved151 half-frame preservation/socket/grip checks and16 actual surface phases pass, baseline shield/torso RED10 vs candidate0. All4 body and4 grip views plus final Downloads pages opened. Original R1/A-C failures retained. Gear/strap verdict, full action pixels and fresh cloth/loop review OPEN; inherited frozen garments disclosed. No sprites/game/dependencies/runtime/install changes. art/hospitaller/foot_equipment_r2/manifest.json.'
    credits = '\nHospitaller selected Type XIV follow-up R2: reversible dark brown leather base\n(sRGB #4a2816), original supplied leather normal/roughness and steel maps retained.\nUniform hand-frame fitting only; source geometry unchanged. Proposed source\nequipment review, not exported/installed. See art/hospitaller/foot_equipment_r2/manifest.json.'
    source = '        "source": "https://sketchfab.com/3d-models/medieval-sword-oakeshott-type-xiv-93250a47802d49b8893d3fca4e7edcb2",'
    spec = dict(whole=[str(f.relative_to(REPO)).replace('\\', '/') for f in sorted(HERE.iterdir())
                       if f.suffix in ('.py', '.json', '.md')] + ['art/hospitaller/sword_options_r1/render.py'],
                rows=[dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[old, evidence]]),
                      dict(path='ISSUES.md', text='', replace=[[old, evidence]]),
                      dict(path='WORK_LOG.md', after=None, text=log),
                      dict(path='CREDITS.md', after=None, text=credits),
                      dict(path='tools/release/third_party_models.json', text='', replace=[[source,
                           source + '\n        "equipmentFitEvidence": "art/hospitaller/foot_equipment_r2/manifest.json",']])])
    # Match the repository privacy gate on precisely owned added source/row text.
    fragments = [Path(REPO / f).read_text() for f in spec['whole']]
    fragments += [r['text'] for r in spec['rows']]
    fragments += [new for r in spec['rows'] for _, new in r.get('replace', [])]
    gate = (REPO / 'tools/check_personal_paths.ps1').read_text(encoding='utf-8-sig')
    pattern = re.search(r"\[string\]\$Pattern = '([^']+)'", gate).group(1)
    for fragment in fragments:
        assert not re.search(pattern, fragment), 'Personal literal in owned source/row'
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
    (args.out / 'message.txt').write_text('art(hospitaller): fit brown-grip Type XIV and upright shield for pose review\n')
    print('Owned source/row personal-literal gate PASS; isolated commit spec prepared.')


if __name__ == '__main__':
    main()
