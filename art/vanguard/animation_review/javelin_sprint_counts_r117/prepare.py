"""Prepare visibility-only sprint variants and record the prior walk verdict."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
AR = HERE.parent
previous = AR / 'javelin_walk_counts_r116'
for name in ('build.py', 'verify.py', 'render.py', 'compose.py', 'README.md'):
    s = (previous / name).read_text(encoding='utf-8')
    s = s.replace('R116', 'R117').replace('r116', 'r117')
    s = s.replace('walk', 'sprint').replace('Walk', 'Sprint')
    if name == 'compose.py':
        assert 'len(frames) == 40' in s and 'sum(duration) == 1330' in s
        s = s.replace('len(frames) == 40', 'len(frames) == 20').replace('sum(duration) == 1330', 'sum(duration) == 670')
        s = s.replace('40 decoded matched-count frames;1330ms;', '20 decoded matched-count frames;670ms;')
    if name == 'README.md':
        s = s.replace('d22348dfe2627d5212cdac20e624e017c48d4bbbad4b64c9f56e5c593945cff3', '203a4b12a77af7530d85fb755c2d10695ffc48d2f72675fecf110c01327c2540')
        s = s.replace('R90/R101/R106', 'R92/R102/R106').replace('1–81', '1–41').replace('1–79', '1–39').replace('40-frame', '20-frame').replace('1.333 seconds', '0.667 seconds').replace('1,330ms', '670ms')
        s = s.replace('R115 reduced-count attentive-idle', 'R116 reduced-count walk').replace('“Ok next”', '“Good, next?”').replace('b3be439f', '479a305d')
        s = s.replace('Sprint, death/count coverage', 'Death/count coverage')
    p = HERE / name
    assert not p.exists()
    p.write_text(s, encoding='utf-8')

s = (AR / 'javelin_attentive_counts_r115/approve.py').read_text(encoding='utf-8')
s = s.replace('R115', 'R116').replace('r115', 'r116')
s = s.replace('javelin_attentive_counts_r116', 'javelin_walk_counts_r116')
s = s.replace('attentive idle', 'walk').replace('attentive_idle', 'walk')
s = s.replace('attentive variants', 'walk variants').replace('Reduced-count attentive idles', 'Reduced-count walk')
s = s.replace('Reduced-count walks', 'Reduced-count walk')
s = s.replace('Ok next', 'Good, next?').replace('b3be439f', '479a305d').replace('R108 body/arm/grips/appearance', 'R106 body/arm/grips/appearance')
assert not (previous / 'approve.py').exists()
(previous / 'approve.py').write_text(s, encoding='utf-8')

s = (previous / 'commit_owned.py').read_text(encoding='utf-8')
s = s.replace('R116', 'R117').replace('r116', 'r117')
s = s.replace('javelin_walk_counts_r117', 'javelin_sprint_counts_r117')
s = s.replace('javelin_attentive_counts_r115/approve.py', 'javelin_walk_counts_r116/approve.py').replace('javelin_attentive_counts_r115/approval.json', 'javelin_walk_counts_r116/approval.json')
s = s.replace('Vanguard reduced-count walk R117 and R115 approval', 'Vanguard reduced-count sprint R117 and R116 approval')
s = s.replace('R115 reduced-count attentive idles 3D-APPROVED by author. R117 one/two-javelin walk PROPOSED', 'R116 reduced-count walk 3D-APPROVED by author. R117 one/two-javelin sprint PROPOSED')
s = s.replace('art(vanguard): approve attentive variants and review reduced-count walk', 'art(vanguard): approve walk variants and review reduced-count sprint')
s = s.replace('Record exact R115 author approval. Prepare one- and two-javelin walk derivatives', 'Record exact R116 author approval. Prepare one- and two-javelin sprint derivatives')
assert not (HERE / 'commit_owned.py').exists()
(HERE / 'commit_owned.py').write_text(s, encoding='utf-8')

p = HERE.parents[3] / 'WORK_LOG.md'
raw = p.read_bytes()
marker = b'Vanguard reduced-count sprint R117 and R116 approval'
assert marker not in raw
row = b'| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard reduced-count sprint R117 and R116 approval | art/vanguard/animation_review/javelin_sprint_counts_r117/, own approval/checklist rows and U-VAN-02 evidence | ACTIVE: record walk-count approval; hide surplus spares on approved R106 sprint; verify and inspect complete matched-count views |'
p.write_bytes(raw.rstrip() + b'\n' + row + b'\n')
print('R117 scoped sprint recipes prepared.')
