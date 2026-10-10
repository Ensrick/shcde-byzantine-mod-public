"""Own colour round and additive board rows only; preserve shared staged work."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    folder = a.repo/'art/hospitaller/cloth_colour_r16'
    manifest = json.loads((folder/'manifest.json').read_text())
    assert manifest['issue'] == 'X-ORDERS-03' and manifest['status'].startswith('PROPOSED')
    board = json.loads(subprocess.check_output(['git', '-C', str(a.repo), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    item = next(x for p in board['deliverables'] if p['id'] == 'X-ORDERS'
        for x in p['items'] if x['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    old = item['evidence']
    extra = (' R16 colour PROPOSED2026-10-10: author requests darker background and slightly brighter colour. '
        'Exact R15 quiet source, private shaders red gain1.25 to1.40 absolute, outer balance1.12/native RGB/'
        'black dye unchanged. R15 scene/media retained; fresh saved geometry/key/UV/weight/action/object/'
        'driver/image/original-shader protection and four gain-only graph/rollback checks pass. '
        '40 fresh matched native Cycles views/ONOFF, actual RGB profile checks and exact masks/roles/alpha; '
        'unchanged non-red native cache hashes verified. Four actual opened charcoal-background sheets in '
        'Downloads, including comparison/eight teams/reduced96px proof. Background is compositing only, '
        'no lighting/texture/motion/physics/export/runtime/install/game/desktop changes. Colour/full-bank/'
        'cloth/game author verdict OPEN. art/hospitaller/cloth_colour_r16/manifest.json.')
    new = old+extra
    log = ('| 2026-10-10 | Sol (Codex, Hospitaller chat) | ~~Cloth colour R16~~ | '
        'art/hospitaller/cloth_colour_r16/, own X-ORDERS-03/colour rows | PROPOSED charcoal-background '
        'review with slight native-red gain1.25 to1.40; outer balance/native RGB/deep-black policy retained. '
        'Actual R15 protected source digest and fresh-open143 meshes/138 curves/144 objects/6 drivers/'
        '82 images/41 original shaders plus four gain-only graphs/rollback mats pass. '
        '40 matched native renders/four actual opened Downloads sheets, native RGB profiles/masks/alpha/'
        'cache hashes checked. Author/current colours/full bank/cloth/game OPEN. '
        'No motion/physics/sprites/runtime/install/game/desktop. |')
    approval = ('## Dark Background And Colour R16, 2026-10-10\n\n'
        'Author: "Put them on a darker background, I think it needs to be slightly brighter". '
        'R15 colour remains unapproved; this requests another comparison, not motion/cloth/game acceptance. '
        'R16 keeps the current native lighting and outer-cloth balance, adds a small red-only material '
        'increase and composites the transparent native renders onto charcoal. Paired ON/OFF and eight-team '
        'sheets in Downloads; actual source/candidate hashes and checks: cloth_colour_r16/manifest.json. '
        'PROPOSED, X-ORDERS-03 OPEN. R15 source/media and inspection scene remain unchanged; no install.')
    design = ('## Hospitaller Dark Colour Comparison (2026-10-10)\n'
        'Review the colours against a dark neutral background and try a slightly brighter red. '
        'Keep actual lighting, native game RGB, black dye policy and cloak/coat balance unchanged; '
        'separate background contrast from material brightness. R16 proposal: '
        'art/hospitaller/cloth_colour_r16/manifest.json. Gains/appearance remain pending author verdict.')
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[
            json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md', text='', replace=[[old, new]]),
        dict(path='WORK_LOG.md', after='# Work log: who is editing what right now', text=log),
        dict(path='DESIGN.md', after=None, text=design),
        dict(path='art/hospitaller/APPROVALS.md', after=None, text=approval)]
    whole = sorted(path.relative_to(a.repo).as_posix() for path in folder.iterdir()
        if path.suffix in ('.py', '.json', '.md'))
    (a.out/'spec.json').write_text(json.dumps(dict(whole=whole, rows=rows), indent=2)+'\n')
    (a.out/'message.txt').write_text('art(hospitaller): refine red on charcoal review backgrounds\n\n'
        'R16 from R15 7cfc5998ac; absolute red dye1.25 to1.40, outer balance unchanged. '
        'Fresh saved gain-only/source protection, 40 matched native renders and four opened comparison '
        'sheets. Native RGB/deep-black policy/maps and animation preserved. '
        'Author colours/full bank/game remain OPEN; no export/install/desktop.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')
    print('OWNED R16 ROW COMMIT PREPARED', len(whole))


if __name__ == '__main__':
    main()
