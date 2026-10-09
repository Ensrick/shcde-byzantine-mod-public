"""Prepare only this review's paths and owned work-item evidence append."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    for name in ('repo','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    folder = args.repo/'art/hospitaller/rest_arm_tuck_r10'
    manifest = json.loads((folder/'manifest.json').read_text())
    assert manifest['issue'] == 'X-ORDERS-03'
    board = json.loads(subprocess.check_output(['git','-C',str(args.repo),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    parent = next(d for d in board['deliverables'] if d['id'] == 'X-ORDERS')
    old = next(d for d in parent['items'] if d['id'] == 'X-ORDERS-03')['evidence']
    extra = (' R10 PROPOSED2026-10-09: author requests right arm slightly tucked. Exact R9 source; '
             +str(manifest['tuck_degrees'])+'deg connected native upper-arm tuck, existing right fist/sword mount '
             'and left chain preserved.126 meshes/41 materials/82 image identities/78 rest bones and105 '
             'old actions protected; native limits unchanged. Five reopened fractional rest phases, '
             'four shields each, nonempty mantle/forearm-torso/metal-body/gear-cloth contact checks and '
             'two guard rollback negatives pass. Sixteen native Cycles32 render/mask images, '
             'five clothed and three unobstructed arm angles plus matched R9 before/after inspected; '
             'four Downloads PNGs hash verified; ten receipt regressions. Author/new pose/full cloth '
             'motion/game remain OPEN. Tooling failures retained. No runtime/sprites/install/game/desktop. '
             'art/hospitaller/rest_arm_tuck_r10/manifest.json and FAILURE_REVIEW.md.')
    new = old+extra
    log = ('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Right arm rest tuck R10~~ | '
           'art/hospitaller/rest_arm_tuck_r10/, own X-ORDERS-03 evidence | PROPOSED: exact R9 source; '
           +str(manifest['tuck_degrees'])+'deg connected upper-arm tuck, hand-relative sword mount, fingers, '
           'left chain, cloth and native limits protected.126 mesh/41 material/82 image/78 bone/105 action '
           'preservation; five reopened phases/four shields each, two rollback negatives/ten gate tests. '
           'Sixteen native renders, four Downloads PNGs visually inspected/hash verified. Static only; '
           'author/full motion/game OPEN. No runtime/sprites/install/game/desktop |')
    design = ('## Hospitaller Right Arm Rest Tuck R10 (2026-10-09)\n'
              'Author asks for a slightly more tucked right arm. Preserve the exact R9 clothed four-shield '
              'rest; make a small connected upper-arm adjustment with the original fist and rigid sword '
              'mount, leaving the left side and garment assets unchanged. Static native-limit/contact '
              'and multi-angle proof is proposed in art/hospitaller/rest_arm_tuck_r10/manifest.json; '
              'author and full one-handed motion remain open.')
    whole = sorted(p.relative_to(args.repo).as_posix() for p in folder.iterdir() if p.suffix in ('.py','.json','.md'))
    rows = [dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
            dict(path='ISSUES.md',text='',replace=[[old,new]]),dict(path='DESIGN.md',after=None,text=design),
            dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    (args.out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): tuck right upper arm in clothed rest\n')
    print('Prepared',len(whole),'owned files and',len(rows),'owned ledger rows')


if __name__ == '__main__':
    main()
