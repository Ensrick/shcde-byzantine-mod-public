"""Append only the owned approval/evidence rows in the shared checkout."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    folder=args.repo/'art/hospitaller/rest_cloth_shields_r9'
    manifest=json.loads((folder/'manifest.json').read_text())
    assert manifest['issue']=='X-ORDERS-03'
    board=json.loads(subprocess.check_output(['git','-C',str(args.repo),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    parent=next(d for d in board['deliverables'] if d['id']=='X-ORDERS')
    old=next(d for d in parent['items'] if d['id']=='X-ORDERS-03')['evidence']
    extra=(' R9 PROPOSED2026-10-09: author Good accepts shown R8B wrist/sword/body rest, not clipping cloth. '
           'Same78-bone pose/constraints/IK ranges,102 original mesh-weight-UV sets,30 materials,59 image identities '
           'and105 original action sets preserved. Original mantle failure Right267/Left254, body812/helmet36; '
           'separate UV/material-retaining surface fit clears both nonempty arm regions, body and helmet. '
           'Four source-backed shield boards clear body/helmet/mantle/cape with palm/forearm mounts unchanged '
           'and real board-back support endpoints. Twenty reopened fractional static selections and five native '
           'rest guard phases pass;11 receipt regressions. Forty Cycles32 native images, four five-angle sheets '
           'and matched right/rear garment proof inspected; six Downloads PNG hashes verified. Failed A/B cloth '
           'and tooling trials retained; source cloth and approved body untouched. New garment appearance, '
           'inherited cape/body/layer contacts, alternate strap comfort, full one-handed actions, rights/export/game '
           'remain OPEN. No sprites/runtime/install/game/desktop. art/hospitaller/rest_cloth_shields_r9/manifest.json '
           'and FAILURE_REVIEW.md.')
    new=old+extra
    design=('## Hospitaller Clothed Rest And Four Shields R9 (2026-10-09)\n'
            'Preserve the author-approved R8B sword-down body/wrist/grip. Repair the mantle itself around both '
            'upper arms and show the two downloaded heaters, Crusader kite and clean triangle. The separate '
            'R9 static garment/board candidate is proposed; full motion, inherited cape contacts, author review '
            'and integration remain open. Original two-handed/mounted approvals retain their scope.')
    approval=('## R8B Wrist And Sword-Down Rest (2026-10-09)\n'
              'Author: "Good, let\'s see the clothed variant, with the other shields, and try to fix clipping '
              'with the mantle. The arms in the clothed variants are going through mantle."\n'
              'Credit is limited to the shown R8B body/wrist/sword rest in commit5af721e97f, scene '
              '2abc5d3d38818ac426a5468c1a38800726245a2eb4f4829230f9b0f5be32c950. '
              'The same message rejects inherited mantle clipping and requests the four shield review. '
              'R9 garment/alternate shields and full one-handed motion are proposed, not approved. '
              'Evidence: rest_wrist_r8/manifest.json and rest_cloth_shields_r9/manifest.json.')
    log=('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Clothed rest and four shields R9~~ | '
         'art/hospitaller/rest_cloth_shields_r9/, own X-ORDERS-03 evidence/approval | PROPOSED: R8B approved '
         'body/wrist/sword retained; derived mantle arm267/254 to0, body/helmet0; four shield boards and '
         'supports fitted.102 meshes/30 materials/59 images/78 bones/105 actions protected;20 static '
         'selections/five native guard phases/11 regressions.40 native renders, six Downloads PNGs '
         'visually inspected/hash verified. Static only; garment/cape/full actions/author/game OPEN; '
         'no sprites/runtime/install/game/desktop changes |')
    whole=[p.relative_to(args.repo).as_posix() for p in folder.iterdir() if p.suffix in ('.py','.json','.md')]
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
          dict(path='ISSUES.md',text='',replace=[[old,new]]),
          dict(path='DESIGN.md',after=None,text=design),
          dict(path='art/hospitaller/APPROVALS.md',after=None,text=approval),
          dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    (args.out/'spec.json').write_text(json.dumps(dict(whole=sorted(whole),rows=rows),indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): fit clothed rest mantle and four shield shapes\n')
    print('Prepared',len(whole),'owned files and',len(rows),'ledger rows.')


if __name__=='__main__':
    main()
