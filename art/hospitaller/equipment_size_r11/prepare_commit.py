"""Prepare only R11 files and owned board/design/work-log rows."""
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
    folder = args.repo/'art/hospitaller/equipment_size_r11'
    manifest = json.loads((folder/'manifest.json').read_text())
    assert manifest['issue']=='X-ORDERS-03'
    board = json.loads(subprocess.check_output(['git','-C',str(args.repo),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    parent = next(d for d in board['deliverables'] if d['id']=='X-ORDERS')
    old = next(d for d in parent['items'] if d['id']=='X-ORDERS-03')['evidence']
    extra = (' R11 PROPOSED2026-10-09: author requests larger Heater2/kite/triangle, blade10 percent '
        'shorter with transverse dimensions retained, and sword arm closer to side. Extra arm tuck '
        'UNFINISHED after rejected rigid/cloth auditions; clean partial candidate retains R10 pose/cloth. Exact R10 source; '
        'three boards1.15 around fixed upper edge, palm/forearm hardware fixed and12 support ends '
        'refitted; Heater1 unchanged. Blade local-X0.9 about root, Y/Z exact, other sword parts/fist '
        'mount retained. No promoted arm or garment adjustment; unchanged native guards. '
        '113 protected mesh identities unchanged,13 intended derived geometry edits classified; '
        '41 material/82 image/78 rest bone identities and106 original curve sets preserved. '
        'Five reopened fractional rest phases/four shields each, nonempty actual equipped contacts, '
        'two native rollback negatives and13 receipt regressions.40 native Cycles32 images and '
        'seven inspected/hash-verified Downloads PNGs including matched R10 before/after. '
        'Failed A-M auditions retained. Static author verdict/extra arm tuck/full garment motion/rights/game OPEN; '
        'no sprites/runtime/install/game/desktop. art/hospitaller/equipment_size_r11/manifest.json '
        'and FAILURE_REVIEW.md.')
    assert extra not in old
    new = old+extra
    log = ('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Equipment R11; extra arm tuck unfinished~~ | '
        'art/hospitaller/equipment_size_r11/, own X-ORDERS-03 evidence | PROPOSED: exact R10; '
        'three shields15 percent larger, Heater1 fixed; blade10 percent shorter along length, '
        'width/grip/pommel retained; exact R10 arm/cloth held after failed tuck/drape trials. Extra tuck UNFINISHED. Five reopened '
        'phases/four choices,113 mesh/41 material/82 image/78 bone/106 old curve sets protected, '
        '13 scoped blade/support geometry edits;40 native renders/seven verified Downloads PNGs. '
        'Two native rollback negatives/13 receipt tests. Static author/extra tuck/full motion/game OPEN. '
        'No sprites/runtime/install/game/desktop |')
    design = ('## Hospitaller Equipment And Closer Rest R11 (2026-10-09)\n'
        'Author requests larger Heater2 and both kite shapes,10 percent shorter sword length '
        'without reducing width/thickness, and sword arm closer to side. Preserve exact R10 '
        'rest as checkpoint, Heater1 size, native joints/fingers, physical hand-relative sword '
        'mount, left chain, original gear textures and cloth. Proposed R11 contracts the blade '
        'about its root and enlarges those three boards15 percent with fixed hardware. '
        'Further arm tuck remains UNFINISHED: rejected native/drape trials crossed the frozen cloak. '
        'Retain exact R10 pose and cloth for this partial gear preview. Static/native '
        'multi-angle evidence: art/hospitaller/equipment_size_r11/manifest.json. '
        'Full one-handed action/garment work and author/game acceptance remain open.')
    whole = sorted(p.relative_to(args.repo).as_posix() for p in folder.iterdir() if p.suffix in ('.py','.json','.md'))
    rows = [dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(new,ensure_ascii=False)[1:-1]]]),
            dict(path='ISSUES.md',text='',replace=[[old,new]]),dict(path='DESIGN.md',after=None,text=design),
            dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    (args.out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): resize shields and blade; extra arm tuck remains open\n\n'
        'R11 partial equipment review from R10 db0aebbd35. Three boards +15 percent; '
        'blade axial -10 percent with transverse dimensions/grip held. '
        'Rejected further arm and drape trials stay unpromoted. No installation.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')
    print('Prepared',len(whole),'owned paths and',len(rows),'owned ledger rows')


if __name__=='__main__':
    main()
