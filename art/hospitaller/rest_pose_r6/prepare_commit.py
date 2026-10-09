"""Only this correction's files and exact owned evidence/ledger rows."""
import argparse
import json
import subprocess
from pathlib import Path


def find_item(data,item_id):
    if isinstance(data,dict):
        if data.get('id')==item_id:
            return data
        for value in data.values():
            found=find_item(value,item_id)
            if found:
                return found
    elif isinstance(data,list):
        for value in data:
            found=find_item(value,item_id)
            if found:
                return found
    return None


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    folder=args.repo/'art/hospitaller/rest_pose_r6'
    manifest=json.loads((folder/'manifest.json').read_text())
    audit=manifest['audit']
    head=subprocess.check_output(['git','-C',str(args.repo),'show','HEAD:PROJECT_WORK_ITEMS.json'])
    old=find_item(json.loads(head),'X-ORDERS-03')['evidence']
    extra=(' R6 PROPOSED2026-10-09: author requests whole sword another10 percent and normal sword-down rest '
        'with hand beside hip and shield at chest clear of helmet. New separate static pose, all four sword parts1.10 '
        'above R5/1.375 above R4, original fingers/meshes/UV/materials/rest rig/actions protected. '
        'Native coupled arm/board fitting, minimal board stand-off with extended hardware, ground clearance by '
        'reducing wrist bend; original combat/transfers unaffected. Fresh-open actual surface tests and five Cycles '
        'equipped plus three unobstructed views; standing-derived mantle/cape shapes frozen in new Spine2 frame, '
        'failed native static settle preserved, not a full idle/action bake. '
        'Three inspected/readback-verified Downloads PNGs. Author verdict, full motions/other shields/garment contacts '
        'remain OPEN; no sprites/runtime/install/game/desktop. art/hospitaller/rest_pose_r6/manifest.json and FAILURE_REVIEW.md.')
    new=old+extra
    design=('## Hospitaller Relaxed Sword-Shield Rest R6 (2026-10-09)\n'
        'The author requests another 10 percent enlargement of the whole R5 sword, a normal rest pose with '
        'sword tip down and hand at his side, and shield slightly raised at chest without touching or covering '
        'the helmet. This is a separate rest-pose review, preserving the combat stance and approved transfers. '
        'All-part size is relative to R5, not the R4 original. New cloth must match the rest pose; frozen combat '
        'cloth is not suitable evidence. No animation, alternate-shield or installation approval is inferred.')
    log=('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Relaxed sword-shield rest R6~~ | '
        'art/hospitaller/rest_pose_r6/, own X-ORDERS-03/design/evidence rows | '
        f'PROPOSED: complete sword1.10 above R5; separate upright sword-down/chest-shield static rest. '
        f'{audit["protected_meshes"]} source meshes, {audit["protected_rest_bones"]} rest bones, '
        f'{audit["preserved_finger_bones"]} finger poses and {audit["preserved_source_actions"]} source actions protected. '
        'Actual glove-metal/board-body/helmet/forearm-torso and ground checks; hanging source cloth frozen in new pose. '
        'Five equipped and three diagnostic Cycles angles, three Downloads PNGs, exact readback hashes. '
        'Rejected trials/logs retained; author/full action/all shields/garment contacts pending. '
        'No sprites/runtime/install/game/desktop changes |')
    whole=[p.relative_to(args.repo).as_posix() for p in folder.iterdir() if p.suffix in ('.py','.md','.json')]
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
          dict(path='ISSUES.md',text='',replace=[[old,new]]),
          dict(path='DESIGN.md',after=None,text=design),
          dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    (args.out/'spec.json').write_text(json.dumps(dict(whole=sorted(whole),rows=rows),indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): enlarge sword and add relaxed shield-clear rest pose\n')
    print(json.dumps(dict(whole_files=len(whole),rows=len(rows))),flush=True)


if __name__=='__main__':
    main()
