"""Prepare only owned R12 files and row-level shared ledger amendments."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    p=argparse.ArgumentParser()
    for name in ('repo','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    folder=a.repo/'art/hospitaller/sword_inspection_idle_r12'
    m=json.loads((folder/'manifest.json').read_text())
    assert m['issue']=='X-ORDERS-03' and m['status'].startswith('PROPOSED')
    board=json.loads(subprocess.check_output(['git','-C',str(a.repo),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    parent=next(d for d in board['deliverables'] if d['id']=='X-ORDERS')
    item=next(d for d in parent['items'] if d['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old=item['evidence']
    extra=(' R12 PROPOSED2026-10-09: author approves shown R11 static equipment/rest '
        '(020016f1432bf2c4164deab5cd89d8cac42bccb4; no completed extra tuck claimed), '
        'requests all future previews cloak/mantle ON/OFF and a slow sword-inspection idle. '
        'Exact approved scene; complete eight-second raise/up-out/look/lower/recovery, '
        'original wrist/fingers/native joint ranges and exact fractional hand-relative kit retained. '
        'Inspected human UAL2 Idle_Shield_Loop used only for small spine breath; new lift/gaze authored. '
        'Fresh native garments with actual source upper-seam support, raw301-frame caches frozen '
        'without output filtering/projection or live physics. Reopened126 mesh/41 material/82 image/78 rest-bone '
        'identities and107 old action sets preserved;481 fractional joint/grasp phases,25 actual '
        'equipped surface phases, two native wrist rejection/rollback checks and14 receipt tests. '
        'Six fixed-camera ON/OFF complete15fps native RGB previews,2904 Cycles32 neutral/mask images, '
        'decoded pixel/timing/helmet checks and inspected chronology. Cloth contact/loop drift '
        'reported separately in manifest; motion author verdict/other shield motion/full bank/game OPEN. '
        'No runtime/config/sprites/install/game/desktop changes. '
        'art/hospitaller/sword_inspection_idle_r12/manifest.json and FAILURE_REVIEW.md.')
    assert extra not in old
    new=old+extra
    log=('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Sword-inspection idle R12~~ | '
        'art/hospitaller/sword_inspection_idle_r12/, own X-ORDERS-03/approval/design rows | '
        'PROPOSED: approved R11 appearance preserved; eight-second complete raise/look/lower, '
        'native grasp/fingers/joints; new raw native cloth frozen, no output fitting. '
        '481 joint/grasp and25 surface phases,126/41/82/78 identities and107 old action sets; '
        'two real native rollback checks/14 receipt tests. Six angles/ON-OFF15fps,2904 native passes, '
        'decoded pixels/timing/helmet and visual chronology checked. Cloth debt separately recorded; '
        'author/full bank/other shields/game OPEN. No sprites/runtime/config/install/game/desktop |')
    design=('## Hospitaller Inspection Idle And Paired Reviews R12 (2026-10-09)\n'
        'Author approves the shown R11 equipment/rest appearance and requires all future '
        'previews both with and without cloak/mantle. New slow idle lifts the sword point '
        'up/out, looks at it, then lowers the hand beside his hip. Keep exact approved '
        'equipment/fingers/wrist, native joint ranges and physical grip. Full raise/look/lower '
        'candidate with matching baked-garment ON/OFF review is recorded at '
        'art/hospitaller/sword_inspection_idle_r12/manifest.json. This direction and source '
        'appearance approval do not approve R12 motion or complete the one-handed bank/game.')
    approval=('## On-Foot Equipment And Rest R11, 2026-10-09\n\n'
        'State: 3D-APPROVED, shown R11 static equipment/rest appearance only.\n'
        'Author: "Very good, I like it. Looks good from all angles".\n'
        'Source commit: `020016f1432bf2c4164deab5cd89d8cac42bccb4`.\n'
        'Exact scene SHA256: `6ae120ab3c9a7a17e839768c29eb8d4a62fa1b99e1c2c8c0cf9d4860882a86d1`.\n'
        'Exact shown-file hashes and words: sword_inspection_idle_r12/author_verdict_r11.json.\n'
        'No completed extra R11 arm tuck is claimed; this actual source retains R10 pose/cloth.\n'
        'The new paired ON/OFF inspection idle is a separate PROPOSED R12 action; its motion,\n'
        'fresh garment contacts, full action bank, rights and game are not approved here.')
    whole=sorted(path.relative_to(a.repo).as_posix() for path in folder.iterdir()
                 if path.suffix in ('.py','.json','.md'))
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
          dict(path='ISSUES.md',text='',replace=[[old,new]]),
          dict(path='DESIGN.md',after=None,text=design),
          dict(path='art/hospitaller/APPROVALS.md',after=None,text=approval),
          dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    (a.out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2)+'\n')
    (a.out/'message.txt').write_text('art(hospitaller): add paired slow sword inspection idle review\n\n'
        'Preserve approved R11 kit and native grasp; eight-second lift/look/return. '
        'Fresh native frozen cloth and matching ON/OFF six-angle preview. '
        'Document failed trials, sampled checks and remaining cloth/author/game debt. '
        'No installation.\n\nAgent: Sol (ChatGPT Codex)\n')
    print('Prepared',len(whole),'owned files and',len(rows),'owned rows')


if __name__=='__main__':
    main()
