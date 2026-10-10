"""Owned art files and rows only; preserve other chats' dirty/staged changes."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    folder = a.repo/'art/hospitaller/quiet_idle_cloth_r14'
    m = json.loads((folder/'manifest.json').read_text())
    assert m['status'].startswith('PROPOSED') and m['issue'] == 'X-ORDERS-03'
    board = json.loads(subprocess.check_output(['git','-C',str(a.repo),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    parent = next(x for x in board['deliverables'] if x['id'] == 'X-ORDERS')
    item = next(x for x in parent['items'] if x['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    old = item['evidence']
    extra = (' R14 PROPOSED2026-10-10: author Great credits R13 shown inspection motion but explicitly rejects cloak catch. '
        'Separate eight-second quiet11deg look-around with modest source-backed torso breath; exact approved limb/finger rest. '
        'R13 catch reproduced RED; same exact inspection action curves preserved. '
        'Fresh native pre-bake right-panel drape/two-sided contact setup; quiet A first-frame glove contact rejected, '
        'B extra native pre-roll preserves all241 visible poses exactly. Both final actions clear cloak/sword/glove/sheath '
        'through121 published phases, each481 native joint/mount and25 surface phases; unchanged native limits and original assets/actions. '
        'All raw native samples frozen with actual driver-clock check/no enabled physics, '
        'paired complete six-view15fps native RGB GIFs/compact copies in Downloads, decoded chronology and media readback reviewed. '
        'Author/current cloth appearance, body/layer contacts/cloth-loop drift/full bank/rights/game OPEN. '
        'No sprites/runtime/config/install/game/desktop. art/hospitaller/quiet_idle_cloth_r14/manifest.json.')
    new = old+extra
    log = ('| 2026-10-10 | Sol (Codex, Hospitaller chat) | ~~Quiet idle / cloak snag R14~~ | '
        'art/hospitaller/quiet_idle_cloth_r14/, own X-ORDERS-03 and approval rows | '
        'PROPOSED separate quiet look-around, little torso movement; same R13 inspection curves with fresh cloth correction. '
        'Old catch RED, both final121-phase catch gates GREEN;481 joint/mount and25 surface phases each, '
        'raw samples frozen/no live physics. Paired six-angle15fps GIFs in Downloads; decoded chronology/readback checked. '
        'Quiet A starting contact/import failure preserved; B extra pre-roll, same241 body poses. '
        'Author/body-cloth/loop/full bank/game OPEN; no export/install/desktop. |')
    approval = ('## Inspection Motion Feedback And Quiet Idle R14, 2026-10-10\n\n'
        'Author: "Great, next let\'s see a standard idle animation, very slow head turn, little body movement. '
        'Oh, one issue, with cloak, his cloak somehow snags and gets caught on his hand or the sword or something".\n\n'
        'Great credits the shown R13 inspection motion at commit71e91cded5, frozen scene '
        'aa073fa92acb13486d0117bbb9c0235937bca545d3d2d032e6a553ed7841e99f, '
        'except the explicitly rejected cloth catch. R11 appearance/rest approval remains unchanged. '
        'No full cloth/action-bank or game approval is inferred. R14 preserves those exact inspection '
        'curves while correcting cloth and adds a separate quiet idle. New paired complete ON/OFF previews '
        'and native evidence: quiet_idle_cloth_r14/manifest.json. New quiet motion/cloth and correction '
        'appearance remain PROPOSED for author review; body/cloth/loop/other-shield/full-bank/game work OPEN. No installation.')
    design = ('## Hospitaller Quiet Idle And Cloth Catch (2026-10-10)\n'
        'Provide a separate standard sword-and-shield idle: very slow head turns with little body movement, '
        'keeping the approved sword-down stance. Continue cloak/mantle ON and OFF previews. '
        'Correct cloth catching on the returning hand/weapon without changing the approved sword-inspection motion. '
        'R14 proposal/evidence: art/hospitaller/quiet_idle_cloth_r14/manifest.json. No export or game acceptance yet.')
    rows = [dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old,new]]),
        dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log),
        dict(path='DESIGN.md',after=None,text=design),
        dict(path='art/hospitaller/APPROVALS.md',after=None,text=approval)]
    whole = sorted(path.relative_to(a.repo).as_posix() for path in folder.iterdir() if path.suffix in ('.py','.json','.md'))
    (a.out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2)+'\n')
    (a.out/'message.txt').write_text('art(hospitaller): add quiet idle and repair cloak weapon catch\n\n'
        'Separate complete quiet look-around; preserve approved rest and exact R13 inspection curves. '
        'Fresh guided native cloth, actual RED/GREEN catch regression and frozen playback. '
        'Paired native six-view/compact previews; author and remaining cloth/full bank/game open. '
        'No export/runtime/install/game/desktop.\n\nAgent: Sol (ChatGPT Codex)\n')
    print('OWNED ROW COMMIT PREPARED',len(whole))


if __name__ == '__main__':
    main()
