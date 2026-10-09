"""Isolate this correction and its owned evidence rows from concurrent edits."""
import argparse
import json
import subprocess
from pathlib import Path


def find_item(value,item_id):
    if isinstance(value,dict):
        if value.get('id')==item_id:
            return value
        for child in value.values():
            found=find_item(child,item_id)
            if found:
                return found
    elif isinstance(value,list):
        for child in value:
            found=find_item(child,item_id)
            if found:
                return found
    return None


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    folder=args.repo/'art/hospitaller/rest_elbow_r7'
    manifest=json.loads((folder/'manifest.json').read_text())
    assert manifest['issue']=='X-ORDERS-03'
    head=subprocess.check_output(['git','-C',str(args.repo),'show','HEAD:PROJECT_WORK_ITEMS.json'])
    old=find_item(json.loads(head),'X-ORDERS-03')['evidence']
    extra=(' R7 PROPOSED2026-10-09: author REJECTS R6 inverted right elbow; first-glance comment is not full approval. '
        'Actual old arm IK muted/limits off, direct FK path bypassed anatomical guard; R6 source/receipts unchanged. '
        'Rest-skeleton hinge calibration and coupled original fist/sword fit; only right Arm/ForeArm/Hand pose changes, '
        'wrist0.10 outward, same sword size/left shield/body/fingers/materials/UV/rest. Active local forearm limits plus '
        'pre-key signed hinge/axial twist/raw FK/DOF rejection;16 exact native rollback negatives and widened-limit '
        'reinitialization refusal. Fresh-open102 mesh/weight sets,78 rest bones,103 original action curve sets protected; '
        'five static samples pass, actual sword-metal/body/glove,shield/body/helmet and selected forearm/torso pairs0; '
        'floor gap0.0732. Five equipped and three unobstructed Cycles32 angles; three readback-verified Downloads PNGs. '
        'Conservative rest-only profile, not clinical ROM or full-animation safety. Garment contacts, author verdict, '
        'complete one-handed bank/other shields/game remain OPEN; no sprites/runtime/install/game/desktop. '
        'art/hospitaller/rest_elbow_r7/manifest.json and FAILURE_REVIEW.md.')
    new=old+extra
    design=('## Hospitaller Right Elbow Rest Correction R7 (2026-10-09)\n'
        'The author rejects R6 right-elbow inversion despite the other appearance being reasonable at first glance. '
        'This does not approve the rest pose, cloth or action bank. Use the actual rest-calibrated FK guard and native '
        'hinge/pronation limits for the separate static R7 candidate; source R6 remains reproducible. Only the right '
        'chain and its rigidly held sword pose change, not equipment scale or the left shield. Full motion requires '
        'a separately reviewed coordinated-body/phase profile, contacts and native cloth, not this fixed-body gate.')
    log=('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Right elbow rest correction R7~~ | '
        'art/hospitaller/rest_elbow_r7/, own X-ORDERS-03/design/evidence rows | '
        'PROPOSED: R6 anatomical guard bypass reproduced; right chain corrected from native rest with active hinge '
        'limits and raw/evaluated pre-key gate.102 mesh/weight sets,78 rest bones,103 old curve sets protected; '
        'five saved static samples,16 exact native rejection/rollback tests and widened-limit refusal. '
        'Actual sword/board/selected forearm contacts pass; three verified Downloads PNGs,5 equipped/3 diagnostic '
        'angles. Author/garment/full actions/other shields OPEN; no sprites/runtime/install/game/desktop changes |')
    whole=[p.relative_to(args.repo).as_posix() for p in folder.iterdir() if p.suffix in ('.py','.json','.md')]
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
          dict(path='ISSUES.md',text='',replace=[[old,new]]),
          dict(path='DESIGN.md',after=None,text=design),
          dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    (args.out/'spec.json').write_text(json.dumps(dict(whole=sorted(whole),rows=rows),indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): correct right rest elbow and enforce native hinge guard\n')
    print(json.dumps(dict(whole_files=len(whole),rows=len(rows))))


if __name__=='__main__':
    main()
