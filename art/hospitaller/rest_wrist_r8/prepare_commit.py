"""Prepare a row-scoped commit without including other chats' edits."""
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
    folder=args.repo/'art/hospitaller/rest_wrist_r8'
    manifest=json.loads((folder/'manifest.json').read_text())
    assert manifest['issue']=='X-ORDERS-03'
    board=json.loads(subprocess.check_output(['git','-C',str(args.repo),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    parent=next(d for d in board['deliverables'] if d['id']=='X-ORDERS')
    old=next(d for d in parent['items'] if d['id']=='X-ORDERS-03')['evidence']
    extra=(' R8 PROPOSED2026-10-09: author REJECTS R7 rolled fist/backward blade; its old numerical pass is not '
           'visual approval. Actual R7 wrist twist-74.2003 and backward blade forward-dot-0.6885 retained as RED. '
           'Only right Arm/ForeArm/Hand rest pose changes, all four sword parts rigidly follow original fist mounts, '
           'same sword size and left shield. Orientation-first native-rest fit gives nearly0 wrist axial roll and '
           'down-forward blade; native elbow profile unchanged, no joint-limit widening or new native wrist constraint. '
           'Fresh-open102 mesh/weight/UV sets,30 materials,59 packed-image identities,78 rest bones and104 original '
           'action curve sets preserved; five saved static samples and real+/-30 wrist-roll rejection/exact rollback '
           'tests pass. Actual sword metal/glove/body, shield/body/helmet and selected forearm/torso pairs0; '
           'four-part sword/mantle/cape screening and positive floor gap. Five equipped/three unobstructed Cycles32 '
           'views and matched true-side R7/R8 comparison inspected; four readback-verified Downloads R8B PNGs. '
           'A-D failed endpoint auditions and E cloth occlusion retained; F selected. '
           'Inherited frozen garment contacts, author verdict, full one-handed motions/all shields/game OPEN; '
           'no sprites/runtime/install/game/desktop. art/hospitaller/rest_wrist_r8/manifest.json and FAILURE_REVIEW.md.')
    new=old+extra
    design=('## Hospitaller Rest Wrist Direction R8 (2026-10-09)\n'
            'The author rejects R7 rolled-over right wrist and the sword pointing behind him. '
            'Keep the original grip/fingers and sword size while correcting the arm/wrist so the blade points '
            'toward the ground in front. R7 source/checks remain failure evidence, not rest-pose approval. '
            'The separate R8 static candidate is proposed for multi-angle review; full motions/garments and '
            'other shield fits remain open, and original two-handed/mounted approvals stay scoped.')
    log=('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Right wrist rest correction R8~~ | '
         'art/hospitaller/rest_wrist_r8/, own X-ORDERS-03/design/evidence rows | PROPOSED: rejected R7 roll/backward '
         'blade retained; orientation-first native arm fit with original fist and down-forward sword, unchanged '
         'elbow limits/gear scale/left shield.102 meshes,30 materials,59 images,78 rest bones,104 curves protected; '
         'five static samples and actual wrist-roll rollback negatives pass. Four Downloads PNGs/5 clothed and '
         '3 diagnostic angles plus matched before-after inspected. Author/garments/full actions OPEN; '
         'no sprites/runtime/install/game/desktop changes |')
    whole=[p.relative_to(args.repo).as_posix() for p in folder.iterdir() if p.suffix in ('.py','.json','.md')]
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
          dict(path='ISSUES.md',text='',replace=[[old,new]]),
          dict(path='DESIGN.md',after=None,text=design),
          dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    (args.out/'spec.json').write_text(json.dumps(dict(whole=sorted(whole),rows=rows),indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): correct rest wrist roll and forward blade direction\n')
    print(json.dumps(dict(whole_files=len(whole),rows=len(rows))))


if __name__=='__main__':
    main()
