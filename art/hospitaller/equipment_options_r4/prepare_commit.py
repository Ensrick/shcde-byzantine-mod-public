"""Commit only owned equipment source and row-owned shared evidence."""
import argparse
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--notes-only', action='store_true')
    args = p.parse_args()
    head = json.loads(subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    item = next(i for parent in head['deliverables'] for i in parent['items'] if i['id'] == 'X-ORDERS-03')
    old = item['evidence']
    assert 'R3 B PROPOSED' in old and (args.notes_only or 'R4' not in old), 'Owned evidence changed; reinspect rather than overwrite'
    extra = (' R4 PROPOSED local equipment review: author selected four shapes (two new heaters, original Crusader kite, retained clean triangle) and newest Nordling blade/guard with D Arming Sword 241012 octagonal pommel/finish. Four meshes remain source-shaped with36 independent paint choices and native red/blue proofs. First heater fitted to existing palm frame; other shield hand fits pending. Actual hand regression RED243 pommel pairs to0 final metal pairs;151 preserved body/mount samples and16 actual hand phases, about0.012 guard/pommel gaps. Original mesh/action signatures unchanged. Five inspected Downloads sheets; failed trials retained. New-source rights unresolved/private only. Full actions, fresh cloth, author equipment verdict and game integration OPEN. art/hospitaller/equipment_options_r4/manifest.json and FAILURE_REVIEW.md.')
    evidence = old + extra
    log = ('| 2026-10-08 | Sol (Codex, Hospitaller chat) | ~~Equipment options R4~~ | art/hospitaller/equipment_options_r4/, own DESIGN/X-ORDERS-03/provenance rows | PROPOSED: newest Nordling blade/guard plus D octagonal pommel/finish; four source-preserving shields with36 cross/pattern choices. First heater physical hand fit, other fits pending. Actual hand RED243/GREEN0,151 unchanged body/mount samples and16 hand phases; original meshes/actions intact. Five inspected and hash-verified Downloads sheets; source archives unchanged and failed trials retained. Author/full actions/fresh cloth/source rights OPEN; no prior approval, sprite/runtime/dependency/install/game/desktop changes |')
    design = ('\n## Crusader Equipment Choices R4 - 2026-10-08\n\n'
              'Author confirms four shield shapes: two newest downloaded heaters, the\n'
              'original purchased Crusader kite and the retained triangular kite.\n'
              'Cross and pattern remain independently selectable, with no new cosmetic\n'
              'distribution probability. A better triangular alternative remains open.\n\n'
              'For the one-handed branch, replace the Type XIV proposal with the newest\n'
              'Nordling blade/guard, using D Arming Sword 241012 for the authored\n'
              'octagonal pommel and supplied steel/leather finish. D, not round-pommel C,\n'
              'was explicitly selected. Retain the dark-brown grip. The author believes\n'
              'the pommel should fit the period; dating is not asserted without evidence.\n\n'
              'Preserve existing two-handed gear, mounted lance kit, R33/R34 transfer\n'
              'approvals and original fingers/body motion. Painted-source and first-heater\n'
              'fits are local review candidates, not source approval or game changes.\n')
    credits = ('\n## Crusader Equipment R4 Local Review - 2026-10-08\n\n'
               'Arming Sword 241012 by leeeck, CC BY4.0, remains credited above.\n'
               'The selected D pommel and supplied steel/leather maps are transferred\n'
               'to the newest Nordling blade/guard; dark-brown dye and equipment-only\n'
               'handle fitting are reversible local modifications.\n\n'
               'Nordling Sword Low Poly and the new templar-shield/medieval-shield\n'
               'downloads have unresolved source rights; private evaluation only.\n'
               'No CC0 claim, public source publication, sprites or installation.\n'
               'The original purchased Crusader kite and credited sheffrator triangle\n'
               'retain their earlier rights records. New fronts are painted with clean\n'
               'supplied grain and independently selectable crosses/patterns.\n'
               'Source/texture/candidate and final review hashes: equipment_options_r4/manifest.json.\n')
    unverified = {}
    for key, name in [('crusader_nordling_sword_r4', 'Nordling Sword Low Poly'),
                      ('crusader_templar_heater_r4', 'Templar Shield latest heater'),
                      ('crusader_medieval_heater_r4', 'Medieval Shield latest heater')]:
        unverified[key] = dict(title=name, licence='not confirmed', status='unverified', prepared=[], creditsRows=[], changes=None,
                               note='Private R4 equipment review only; source page, creator and rights unresolved. Not cleared for production release, sprite export or installation. Source hashes and scoped modifications in art/hospitaller/equipment_options_r4/manifest.json.')
    inserted = ''.join('    ' + json.dumps(k) + ': ' + json.dumps(v, indent=6) + ',\n' for k, v in unverified.items()) + '    "sword": {'
    whole = [str(f.relative_to(REPO)).replace('\\', '/') for f in sorted(HERE.iterdir()) if f.suffix in ('.py', '.md', '.json')]
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[old, evidence]]),
            dict(path='ISSUES.md', text='', replace=[[old, evidence]]),
            dict(path='WORK_LOG.md', after='# Work log: who is editing what right now', text=log),
            dict(path='DESIGN.md', after=None, text=design.lstrip('\n')),
            dict(path='CREDITS.md', after=None, text=credits.lstrip('\n')),
            dict(path='CREDITS.md', after="Our changes to leeeck's Arming Sword 241012:",
                 text='- R4: complete octagonal pommel/end cap and supplied steel/leather maps transferred to Nordling blade/guard; local brown dye, copied-grip fitting and pommel seating, originals retained.'),
            dict(path='tools/release/third_party_models.json', text='', replace=[['    "sword": {', inserted]])]
    if args.notes_only:
        assert 'R4 PROPOSED' in old
        whole = [str(Path(__file__).relative_to(REPO)).replace('\\', '/')]
        rows = [r for r in rows if r['path'] in ('DESIGN.md', 'CREDITS.md') and r.get('after') is None]
    gate = (REPO / 'tools/check_personal_paths.ps1').read_text(encoding='utf-8-sig')
    pattern = re.search(r"\[string\]\$Pattern = '([^']+)'", gate).group(1)
    fragments = [(REPO / f).read_text() for f in whole]
    fragments += [r['text'] for r in rows] + [new for r in rows for _, new in r.get('replace', [])]
    assert not any(re.search(pattern, f) for f in fragments), 'Personal literal in owned source or ledger row'
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(dict(whole=whole, rows=rows), indent=2) + '\n')
    message = 'docs(hospitaller): complete equipment choice and provenance notes' if args.notes_only else 'art(hospitaller): fit new arming sword and prepare four heraldic shield choices'
    (args.out / 'message.txt').write_text(message + '\n')
    print('PASS: owned privacy gate; isolated equipment files and shared ledger rows prepared.')


if __name__ == '__main__':
    main()
