"""Commit this round and its own board rows without staging other chats' work."""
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
    folder = a.repo/'art/hospitaller/cloth_colour_r15'
    manifest = json.loads((folder/'manifest.json').read_text())
    assert manifest['issue'] == 'X-ORDERS-03' and manifest['status'].startswith('PROPOSED')
    board = json.loads(subprocess.check_output(['git', '-C', str(a.repo), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    parent = next(x for x in board['deliverables'] if x['id'] == 'X-ORDERS')
    item = next(x for x in parent['items'] if x['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    old = item['evidence']
    extra = (' R15 colour PROPOSED2026-10-10: author reports red dark and cloak/mantle darker than coat. '
        'Material-only private copies of exact R14 quiet/inspection frozen scenes; native red linear gain1.25 '
        'and outer-cloth balance1.12 behind existing team mask. Native RGB unchanged, historical0.13 black '
        'selector retained, white print/source maps preserved. Four original materials retained for rollback '
        'after quiet A orphan-save failure; B passes actual save/reopen mesh/key/UV/weight/action/object/driver/'
        'packed-image/original-shader preservation. No motion/rig/geometry edit. '
        '100 matched five-view ON/OFF native Cycles renders, red/blue/black profiles, eight-team sheets and '
        'reduced96px game-camera proof in Downloads; mask/alpha/tint/hash readback and four negative receipt checks. '
        'All five final sheets actually opened. Author colours/current idle-cloth/full bank/game remain OPEN. '
        'No sprites/runtime/config/install/game/desktop. art/hospitaller/cloth_colour_r15/manifest.json.')
    new = old+extra
    log = ('| 2026-10-10 | Sol (Codex, Hospitaller chat) | ~~Cloth colour R15~~ | '
        'art/hospitaller/cloth_colour_r15/, own X-ORDERS-03 and material decision rows | '
        'PROPOSED reversible red-only dye lift and cloak/mantle balance; native RGB/deep-black selector/source '
        'white print/packed maps unchanged. Saved/reopened exact R14 geometry, curves, frozen cloth, object and '
        'original-shader protection; quiet A orphan-material save rejected, B retains originals. '
        '100 matched native renders/five sheets in Downloads actually opened, masks/alpha/hash readback and '
        'four receipt negatives checked. Colour/current idle/full bank/game author review OPEN. '
        'No sprite/runtime/config/install/game/desktop. |')
    approval = ('## Cloth Colour Feedback And R15, 2026-10-10\n\n'
        'Author: "I\'ve noticed the Red colors look a bit dark on the model, and the cloak/mantle still '
        'are slightly darker than his coat". This is colour correction feedback, not approval of the new '
        'R14 quiet motion or all cloth contacts. Existing scoped R4/R11 appearance and R13 shown-inspection '
        'motion approvals remain historical; current colour and cloth review remain pending.\n\n'
        'R15 copies the exact R14 quiet/inspection scenes with removable native-team-mask dye layers only. '
        'Red is lightly lifted and cloak/mantle balanced toward the coat; original material/texture data and '
        'animation are preserved. Native RGB and deep-black dye policy unchanged. Five matched still sheets '
        'in Downloads; source/candidate hashes and native evidence: cloth_colour_r15/manifest.json. '
        'PROPOSED, not 3D-approved/exported/installed; X-ORDERS-03 remains OPEN.')
    design = ('## Hospitaller Cloth Colour Balance (2026-10-10)\n'
        'The author requests a slightly lighter red and cloak/mantle closer to the coat colour. '
        'Use removable masked material edits; preserve native game RGB, historical deep-black dye, '
        'white cross print, textures and existing motion. R15 matched proposal: '
        'art/hospitaller/cloth_colour_r15/manifest.json. Numerical gains and current appearance '
        'remain subject to author review; no new idle/cloth/game acceptance is inferred.')
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[
            json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md', text='', replace=[[old, new]]),
        dict(path='WORK_LOG.md', after='# Work log: who is editing what right now', text=log),
        dict(path='DESIGN.md', after=None, text=design),
        dict(path='art/hospitaller/APPROVALS.md', after=None, text=approval)]
    whole = sorted(path.relative_to(a.repo).as_posix() for path in folder.iterdir()
        if path.suffix in ('.py', '.json', '.md'))
    (a.out/'spec.json').write_text(json.dumps(dict(whole=whole, rows=rows), indent=2)+'\n')
    (a.out/'message.txt').write_text('art(hospitaller): lighten red and balance outer cloth\n\n'
        'R15 reversible masked material-only copies from R14 cf1a7b24cc. '
        'Actual fresh-open source protection, 100 matched native renders and five reviewed sheets. '
        'Preserve original shaders/maps and deep-black native colour policy. '
        'Failed orphan-material save retained; original materials now survive rollback. '
        'Author colour/current motion/full bank/game acceptance OPEN. No export/install/desktop.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')
    print('OWNED MATERIAL ROW COMMIT PREPARED', len(whole))


if __name__ == '__main__':
    main()
