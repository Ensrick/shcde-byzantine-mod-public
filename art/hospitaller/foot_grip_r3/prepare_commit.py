"""Isolate only this review's source files and owned shared-ledger rows."""
import argparse
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    args = p.parse_args()
    head = json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    pending = [head]
    old = None
    while pending:
        v = pending.pop()
        if isinstance(v,dict):
            if v.get('id') == 'X-ORDERS-03':
                old = v['evidence']
                break
            pending.extend(v.values())
        elif isinstance(v,list):
            pending.extend(v)
    assert old and 'R2 D PROPOSED' in old, 'Current owned row changed: reinspect before editing'
    evidence = ('Author REJECTED R2 hand/guard fit; original scene/media/receipt preserved. R3 B PROPOSED Type XIV fitting keeps brown material, original fist/body action, blade/guard/pommel shape; localized handle length change. Actual131-point/249-face hand regression RED763 guard/204 blade versus candidate0 metal/hand, positive gap over151 half-frames;16 actual contacts and unchanged rig basis checked. Semantic comparison:60 original meshes/78 bones/materials/images unchanged; ten intended copied-object/mesh additions classified. Four body/four grip and six matched diagnostic views plus Downloads pages inspected. Three downloaded shields reviewed; choice/fitting, skin/leather verdict, full action pixels/fresh cloth and future actions OPEN. No sprites/runtime/install. art/hospitaller/foot_grip_r3/manifest.json and INCIDENT_2026-10-08.md; art/hospitaller/shield_options_r1/manifest.json.')
    log = ('| 2026-10-08 | Sol (Codex, Hospitaller chat) | ~~R2 hand/guard rejection and downloaded shield review~~ | art/hospitaller/foot_grip_r3/, shield_options_r1/, own X-ORDERS-03/provenance and R2 rejection banner | PROPOSED R3 B: actual hand regression RED763 guard/204 blade to0 metal pairs;151 half-frame guard/pose and16 surface phases. Original60 mesh assets/78 bones/materials/images unchanged; five copied equipment objects, one localized grip-length edit. Four body/four grip and six matched diagnostics inspected; three original downloaded shield options in Downloads. Author shield choice/grasp verdict, full motion/fresh cloth OPEN. Failed R2/import/source-render trials retained; no export/game/dependencies/runtime/install/desktop changes |')
    credits = ('\n## Hospitaller grip correction and shield source review - 2026-10-08\n\n'
        'Our Type XIV R3 fitting retains leeeck\'s original blade/guard/pommel and\n'
        'brown grip shader; only the copied leather handle is lengthened axially,\n'
        'and guard/blade translate along the existing grasp. Original model retained.\n'
        'Equipment/animation author approval is separate from source license.\n\n'
        'Downloaded shield review reuses the credited mypPi Kite Shield and\n'
        'sheffrator Medieval mace, shield and helmet sources (CC BY4.0), original\n'
        'geometry normalized for display with supplied maps reconnected.\n'
        'The independent Medieval+shields heater source has no verified creator/page\n'
        'or license in inspected Downloads evidence; local evaluation only, not\n'
        'authorized for release. Source/texture hashes and disclosures:\n'
        'art/hospitaller/shield_options_r1/manifest.json. No shields fitted or shipped.\n')
    unknown = dict(title='Medieval shields heater, user-downloaded source',licence='not confirmed',status='unverified',
                   prepared=[],creditsRows=[],changes=None,
                   note='Original Heater shield in the user-downloaded Medieval+shields.blend; source page/creator/license unresolved. Local evaluation only; no public promotion, raw binaries, sprites or install. Hashes and materials in art/hospitaller/shield_options_r1/manifest.json.')
    new_model = '    "medieval_heater_review_only": '+json.dumps(unknown,indent=6)+',\n    "sword": {'
    whole = [str(f.relative_to(REPO)).replace('\\','/')
             for directory in (HERE,HERE.parent/'shield_options_r1') for f in sorted(directory.iterdir())
             if f.suffix in ('.py','.md','.json')]
    whole.append('art/hospitaller/foot_equipment_r2/README.md')
    spec = dict(whole=whole,rows=[
        dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[old,evidence]]),
        dict(path='ISSUES.md',text='',replace=[[old,evidence]]),
        dict(path='WORK_LOG.md',after=None,text=log),
        dict(path='CREDITS.md',after=None,text=credits),
        dict(path='tools/release/third_party_models.json',text='',replace=[
            ['    "sword": {',new_model],
            ['"equipmentFitEvidence": "art/hospitaller/foot_equipment_r2/manifest.json"',
             '"equipmentFitEvidence": "art/hospitaller/foot_grip_r3/manifest.json"']])])
    fragments = [Path(REPO/f).read_text() for f in whole]
    fragments += [r['text'] for r in spec['rows']]
    fragments += [n for r in spec['rows'] for _,n in r.get('replace',[])]
    gate = (REPO/'tools/check_personal_paths.ps1').read_text(encoding='utf-8-sig')
    pattern = re.search(r"\[string\]\$Pattern = '([^']+)'",gate).group(1)
    for fragment in fragments:
        assert not re.search(pattern,fragment), 'Personal literal in owned source/row'
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): correct Type XIV guard clearance and review downloaded shields\n')
    print('Owned privacy gate PASS; isolated source/row commit specification prepared.')


if __name__ == '__main__':
    main()
