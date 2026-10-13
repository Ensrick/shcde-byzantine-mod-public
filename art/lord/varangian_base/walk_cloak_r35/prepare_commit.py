"""Isolate only this cloak prototype and its exact delivery-ledger rows."""
from pathlib import Path
import json
import subprocess
import sys

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[3]
sys.path.insert(0, str(REPO / 'tools'))
from project_work_items import cell

review = json.loads((OWN / 'PROPOSED_REVIEW.json').read_text())
assert review['visual_review'] == 'SELF-REVIEW COMPLETE; AUTHOR PENDING'
assert review['decision'] == 'REVIEWABLE PROTOTYPE; NECKLINE AND LOOP OPEN'

def versions(path):
    raw = [(REPO / path).read_bytes(),
           subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:' + path]),
           subprocess.check_output(['git', '-C', str(REPO), 'show', ':' + path])]
    return [b.decode('utf-8-sig', errors='surrogateescape') for b in raw]

shared = ['PROJECT_WORK_ITEMS.json', 'ISSUES.md',
          'art/lord/varangian_base/CHECKLIST.md', 'WORK_LOG.md', 'DESIGN.md']
vv = {p: versions(p) for p in shared}
board = json.loads(vv['PROJECT_WORK_ITEMS.json'][0])
lord = next(x for x in board['deliverables'] if x['id'] == 'U-LORD')
suffixes = {
    'U-LORD-01': ' Author2026-10-11 accepts R33 purple/R34 gold for next cloak review ("Good"). R35 adds one independent native-physics cape on exact R34; original model, equipment, rig, closed fists, purple/gold materials and complete carry preserved. Four complete MP4 angles and blue-cloak still provided for author review. No sprite/export/install acceptance. See art/lord/varangian_base/walk_cloak_r35/PROPOSED_REVIEW.json.',
    'U-LORD-03': ' R35 recorded native cloth prototype2026-10-11: actual301 simulation samples0..300 recovered without synthesis; full native120..240 cycle maps to unchanged actor240..360. Four complete2second MP4 angles reviewed, original wool PBR retained with scoped red/blue team tint. NOT export-ready: new neckline-strip contacts and283mm loop reset remain. Future attachment gate rejects the actual bad input (seven regressions pass); fitted upper attachment and settled continuous warmup are next. All-action cloth remains OPEN. See art/lord/varangian_base/walk_cloak_r35/PROPOSED_REVIEW.json and NEXT_CLOAK_FIX.md.'}
board_replacements = []
issue_replacements = []
for key, suffix in suffixes.items():
    item = next(x for x in lord['items'] if x['id'] == key)
    old = item['evidence']
    assert suffix not in old
    new = old + suffix
    before, after = [json.dumps(s, ensure_ascii=False) for s in (old, new)]
    assert all(v.count(before) == 1 for v in vv['PROJECT_WORK_ITEMS.json'])
    board_replacements.append([before, after])
    lines = [s for s in vv['ISSUES.md'][0].splitlines() if s.startswith('| ' + key + ' - ')]
    assert len(lines) == 1
    line = lines[0]
    assert all(v.count(line) == 1 for v in vv['ISSUES.md'])
    cols = line.split(' | ')
    assert len(cols) == 4 and cols[2] == cell(old)
    cols[2] = cell(new)
    issue_replacements.append([line, ' | '.join(cols)])

section = '''## R35 equipped cloak walk review (2026-10-11)

- [x] Author accepts current purple/gold R34 as the protected equipped source.
- [x] One new native-physics cape; exact recorded simulation replay, original wool shader and scoped team tint.
- [x] Four complete walk MP4s, all240 decoded frames reviewed; single four-angle video and blue cloak still.
- [x] Failed input fits/interrupted solve retained; actual attachment regression rejected by new gate.
- [ ] Correct upper attachment strip and283mm cycle reset; R35 is a prototype, not a seamless export.
- [ ] Author full-walk cloak verdict, remaining action cloth, final sprites and installation.

Evidence: [R35 review](walk_cloak_r35/PROPOSED_REVIEW.json), [next correction](walk_cloak_r35/NEXT_CLOAK_FIX.md).'''
result = '2026-10-11 Sol Lord R35 RESULT: full equipped carry-walk cloak prototype and four-angle MP4 preview retained. Native301 samples recovered without synthetic frames; original R34 model/materials/motion protected. Neckline crossings and283mm cycle seam remain OPEN; no export/install. Actual new input gate rejects bad attachment, seven regressions pass. Only own verified PNG sequences pruned after all240 frames reviewed; primary media/native/raw/failures retained. Claim released with isolated commit. art/lord/varangian_base/walk_cloak_r35/PROPOSED_REVIEW.json.'
design = '2026-10-11 Lord R35 review: keep approved R34 body and carry immutable; cloak is primary team-color surface with original textured wool PBR. New upper attachment must fit current armor; recorded native physics alone does not establish a seamless cloth loop. Four complete MP4 angles precede author acceptance/export/install. See art/lord/varangian_base/walk_cloak_r35/NEXT_CLOAK_FIX.md.'
claim = [s for s in vv['WORK_LOG.md'][0].splitlines() if 'Sol Lord R35 CLAIM:' in s]
assert len(claim) == 1 and not claim[0].startswith('~~')
assert all(v.count(claim[0]) == 1 for v in vv['WORK_LOG.md'])
whole = sorted(p.relative_to(REPO).as_posix() for p in OWN.rglob('*')
               if p.is_file() and '__pycache__' not in p.parts)
assert all((REPO / p).stat().st_size < 5_000_000 for p in whole)
spec = {'whole': whole, 'rows': [
    {'path': 'PROJECT_WORK_ITEMS.json', 'after': None, 'text': '', 'replace': board_replacements},
    {'path': 'ISSUES.md', 'after': None, 'text': '', 'replace': issue_replacements},
    {'path': 'art/lord/varangian_base/CHECKLIST.md', 'after': None, 'text': section},
    {'path': 'WORK_LOG.md', 'after': None, 'text': result,
     'replace': [[claim[0], '~~' + claim[0] + '~~ (R35 full-motion review recorded; next cloak corrections remain open.)']]},
    {'path': 'DESIGN.md', 'after': None, 'text': design}]}
out = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/commit')
out.mkdir(exist_ok=False)
(out / 'spec.json').write_text(json.dumps(spec, indent=2), encoding='utf-8')
(out / 'message.txt').write_text('art(lord): retain native cloak walk review and attachment gate\n\n'
    'Preserve R34 and record full multi-angle carry with native cloth replay.\n'
    'Disclose upper attachment contacts and unfinished loop; no export/install.\n'
    'Keep immutable failures, exact replay audit and all-frame video review.\n\n'
    'Agent: Sol (ChatGPT Codex)\n', encoding='utf-8')
print('Prepared R35 isolated commit', len(whole), 'files and owned ledger rows')
