"""Scope the checked visibility-only recipe to the approved R106 walk."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
AR = HERE.parent
previous = AR / 'javelin_attentive_counts_r115'

def sub(text, old, new):
    assert old in text, old
    return text.replace(old, new)

for name in ('build.py', 'verify.py', 'render.py', 'compose.py'):
    s = (previous / name).read_text(encoding='utf-8')
    s = s.replace('R115', 'R116').replace('r115', 'r116')
    s = s.replace('vanguard-javelin-attentive-counts-r116', 'vanguard-javelin-walk-counts-r116')
    s = s.replace('attentive idles', 'walk loops').replace('attentive idle', 'walk').replace('attentive_javelin', 'walk_javelin').replace('attentive_counts', 'walk_counts')
    s = s.replace('javelin_attentive_r108/manifest.json', 'javelin_carry_r106/manifest_walk.json')
    s = s.replace('javelin_attentive_r108/approval.json', 'javelin_carry_r106/approval_walk.json')
    s = s.replace('javelin_attentive_r108/{view}_receipt.json', 'javelin_carry_r106/walk_{view}_receipt.json')
    s = s.replace('R108', 'R106')
    if name == 'compose.py':
        s = sub(s, 'len(frames) == 78', 'len(frames) == 40')
        s = sub(s, 'sum(duration) == 6500', 'sum(duration) == 1330')
        s = sub(s, '78 decoded matched-count frames;6500ms;', '40 decoded matched-count frames;1330ms;')
    p = HERE / name
    assert not p.exists()
    p.write_text(s, encoding='utf-8')

s = (AR / 'javelin_idle_counts_r114/approve.py').read_text(encoding='utf-8')
s = s.replace('R114', 'R115').replace('r114', 'r115').replace('relaxed', 'attentive')
s = s.replace('javelin_idle_counts_r115', 'javelin_attentive_counts_r115')
s = s.replace('Good next?', 'Ok next').replace('1d663701', 'b3be439f')
s = s.replace("write_text(json.dumps(receipt, indent=2) + '\\n')", "write_text(json.dumps(receipt, indent=2) + '\\n', encoding='utf-8')")
s = s.replace("write_text(json.dumps(d, indent=2) + '\\n')", "write_text(json.dumps(d, indent=2) + '\\n', encoding='utf-8')")
s = s.replace('R105 body/arm/grips/appearance', 'R108 body/arm/grips/appearance')
assert not (previous / 'approve.py').exists()
(previous / 'approve.py').write_text(s, encoding='utf-8')

p = HERE.parents[3] / 'WORK_LOG.md'
raw = p.read_bytes()
marker = b'Vanguard reduced-count walk R116 and R115 approval'
assert marker not in raw
row = b'| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard reduced-count walk R116 and R115 approval | art/vanguard/animation_review/javelin_walk_counts_r116/, own approval/checklist rows and U-VAN-02 evidence | ACTIVE: record attentive-count approval; hide surplus spares on approved R106 walk; verify and inspect complete matched-count views |'
p.write_bytes(raw.rstrip() + b'\n' + row + b'\n')
print('R116 recipes prepared; pose, grasp and equipment changes forbidden.')
