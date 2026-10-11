"""Prepare an isolated R32 rowcommit; never sweep the shared Git index."""
from pathlib import Path
import json
import subprocess
import sys

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[3]
sys.path.insert(0, str(REPO/'tools'))
from project_work_items import cell

proposal = json.loads((OWN/'PROPOSED_REVIEW.json').read_text())
assert proposal['status'] == 'PROPOSED FOR AUTHOR 3D REVIEW'
assert proposal['preservation']['status'] == 'PASS'
assert not proposal['installed'] and not proposal['sprites_exported']

def versions(path):
    return [(REPO/path).read_text(encoding='utf-8-sig'),
            subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:'+path], text=True, encoding='utf-8'),
            subprocess.check_output(['git', '-C', str(REPO), 'show', ':'+path], text=True, encoding='utf-8')]

path = 'PROJECT_WORK_ITEMS.json'
vv = versions(path)
data = json.loads(vv[0])
lord = next(p for p in data['deliverables'] if p['id'] == 'U-LORD')
suffix = {
    'U-LORD-01': ' Author2026-10-11 R31 waist feedback: Better; reports disconnected-looking scale elbow. R32 PROPOSED adds only two source-topology fitted elbow underlayers with exact prescribed0.72 radial inset; all existing R31 arms/closed fists/rig/actions/materials/waist/grip retained. Fresh saved241-half-phase preservation and independent actual adjoining-surface checks pass; all180 native walking frames, three stills and six closeups inspected. Failed DQS/recenter/unfitted-cloth trials preserved and adjacency/serializer regressions added. Complete three-view reviews and verified native ZIP in Downloads/Lord_Elbow_R32. Exact evidence: art/lord/varangian_base/elbow_fit_r32/PROPOSED_REVIEW.json. Author elbow verdict pending; source shoulder/rear trim limits disclosed, cape hidden during fitting. Equipped cape, other actions, sprites and install remain open.',
    'U-LORD-02': ' R32 preserves the complete R31 carry body motion, source actions, hand and mace matrices; only new fitted elbow cloth added. Fresh241-phase audit and all180 walking review frames checked. No new action completion; author elbow fit review and calm walk/greeting/inspection/other-action propagation remain open. See elbow_fit_r32/PROPOSED_REVIEW.json.',
    'U-LORD-03': ' R32 elbow fitting retains all prior cloak objects, modifiers and replay data exactly, hidden for fit review. Fresh equipped cape bake follows accepted model fitting; no cloth or game approval inferred. See elbow_fit_r32/PROPOSED_REVIEW.json.'
}
replacements = []
issue_replacements = []
issues = versions('ISSUES.md')
for item in lord['items']:
    if item['id'] not in suffix:
        continue
    old = item['evidence']
    assert 'R32 PROPOSED' not in old and suffix[item['id']] not in old
    new = old + suffix[item['id']]
    before = json.dumps(old, ensure_ascii=False)
    after = json.dumps(new, ensure_ascii=False)
    assert all(v.count(before) == 1 for v in vv), ('Shared evidence changed; re-read', item['id'])
    replacements.append([before, after])
    lines = [l for l in issues[0].splitlines() if l.startswith('| '+item['id']+' - ')]
    assert len(lines) == 1
    line = lines[0]
    assert all(v.count(line) == 1 for v in issues), ('Shared issue row changed', item['id'])
    columns = line.split(' | ')
    assert len(columns) == 4 and columns[2] == cell(old)
    columns[2] = cell(new)
    issue_replacements.append([line, ' | '.join(columns)])

section = '''## R32 elbow connection review (2026-10-11)

- [x] Preserve R31 Better waist response and every existing surface/rig/action/material/grip.
- [x] Reproduce open sleeve contours; retain rejected DQS, recentered shell and unfitted source-cloth natives.
- [x] Add two source-subset underlayers with exact prescribed radial fit; source UV/topology/skin/binding retained.
- [x] Fresh saved241-phase source/waist/hand/grip checks and independent native adjoining-surface diagnostics.
- [x] Inspect all180 complete native carry-walk frames, three stills and six elbow closeups; timing unchanged.
- [x] Verify Downloads ZIP CRC and every member SHA256 readback.
- [ ] Author elbow fit verdict; source rear shoulder opening/trim remain disclosed.
- [ ] Fresh equipped cape bake and other action reviews before sprite export/install.

Authority: [R32 proposal](elbow_fit_r32/PROPOSED_REVIEW.json), [visual review](elbow_fit_r32/VISUAL_REVIEW.json), [method and failed-trial prevention](elbow_fit_r32/README.md).'''
result = '2026-10-11 Sol Lord R32 RESULT: two fitted source-topology elbow cloth underlayers PROPOSED; every existing R31 surface, waist, rig, action, material, original hand and weapon grip exact. Fresh saved241-half-phase audit and independent actual adjoining-surface diagnostics complete; all180 native review frames/three stills/six closeups inspected, native Downloads ZIP CRC/member hashes verified. Source shoulder/rear trim limits disclosed, cape hidden for fitting; author elbow verdict/equipped cloth/other actions/export/install pending. Owned root claim RELEASED after isolated commit. Evidence art/lord/varangian_base/elbow_fit_r32/PROPOSED_REVIEW.json.'
whole = sorted(p.relative_to(REPO).as_posix() for p in OWN.rglob('*')
               if p.is_file() and '__pycache__' not in p.parts)
assert whole and all((REPO/p).stat().st_size < 5_000_000 for p in whole)
spec = {'whole': whole, 'rows': [
    {'path': 'PROJECT_WORK_ITEMS.json', 'after': None, 'text': '', 'replace': replacements},
    {'path': 'ISSUES.md', 'after': None, 'text': '', 'replace': issue_replacements},
    {'path': 'art/lord/varangian_base/CHECKLIST.md', 'after': None, 'text': section},
    {'path': 'WORK_LOG.md', 'after': None, 'text': result}
]}
out = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/commit_v1')
out.mkdir(exist_ok=False)
(out/'spec.json').write_text(json.dumps(spec, indent=2), encoding='utf-8')
(out/'message.txt').write_text('Fit Lord elbow underlayers while preserving R31 waist and grip\n\nRetain failed native trials and source-derived prescriptions. Verify complete native motion, adjoining surfaces, multi-angle review and native backup; author review and equipped cloth remain pending.\n', encoding='utf-8')
print('Isolated commit spec:', out, 'owned files', len(whole), 'shared row files', len(spec['rows']))
