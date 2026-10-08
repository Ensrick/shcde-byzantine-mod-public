"""Scope the checked reduced-count recipe to the approved attentive idle."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
previous = AR / 'javelin_idle_counts_r114'
for name in ('build.py', 'verify.py', 'render.py', 'compose.py'):
    text = (previous / name).read_text(encoding='utf-8')
    text = text.replace('R114', 'R115').replace('r114', 'r115')
    text = text.replace('relaxed', 'attentive').replace('Relaxed', 'Attentive')
    text = text.replace('javelin_palm_r105', 'javelin_attentive_r108')
    text = text.replace('R105', 'R108').replace('r105', 'r108')
    text = text.replace('vanguard-javelin-idle-counts-r115', 'vanguard-javelin-attentive-counts-r115')
    p = HERE / name
    if p.exists():
        assert p.read_text(encoding='utf-8') == text, 'Refuse to replace an existing recipe.'
    else:
        p.write_text(text, encoding='utf-8')

text = (previous / 'record.py').read_text(encoding='utf-8')
text = text.replace('R114', 'R115').replace('r114', 'r115')
text = text.replace('relaxed', 'attentive').replace('Relaxed', 'Attentive')
text = text.replace('javelin_idle_counts_r115', 'javelin_attentive_counts_r115')
text = text.replace('vanguard-javelin-idle-counts-r115', 'vanguard-javelin-attentive-counts-r115')
text = text.replace('Approved R105 full attentive idle', 'Approved R108 full attentive idle')
text = text.replace('R113 approval preserved', 'R114 approval preserved')
text = text.replace('fixed R105 camera bank', 'fixed R108 camera bank')
old = "new = '| Alert/attentive idle with javelin | 984–1239 | R103/R104 rejected; R105 corrected grip/attentive idle approved; R107 ranged combat only, R108 attentive idle approved; R115 one/two-javelin attentive idles proposed after full checks/material review | Reduced-count attentive idle coverage and native migration/export remain |'"
assert old in text
text = text.replace("startswith('| Alert/attentive idle with javelin |')", "startswith('| Alert/relaxed idle with javelin |')")
text = text.replace(old, "new = '| Alert/relaxed idle with javelin | 984–1239 | R103/R104 rejected; R105 corrected grip/relaxed idle and R114 reduced-count relaxed idles approved; R107 ranged combat only; R108 attentive idle approved; R115 one/two-javelin attentive idles proposed after full checks/material review | Reduced-count gait/death coverage and native migration/export remain |'")
start = text.index("item['evidence'] = ")
end = text.index('\n', start)
text = text[:start] + "item['evidence'] = 'R105 grip/relaxed idle, corrected-grip R106 walk/sprint, R108 attentive idle, R111/R112/R113 full/reduced-count throws and R114 reduced-count relaxed idles 3D-approved. R107 ranged-combat only; rejected R109/R110 preserved. R115 one/two-javelin attentive idles proposed after complete saved/material checks. Remaining reduced-count gait/death coverage, native export and game acceptance open.'" + text[end:]
p = HERE / 'record.py'
assert not p.exists()
text = text.replace('.read_text()', ".read_text(encoding='utf-8', errors='surrogateescape')")
text = text.replace('p.write_text(s)', "p.write_text(s, encoding='utf-8', errors='surrogateescape')")
text = text.replace('p.write_text(s.replace(old, new, 1))', "p.write_text(s.replace(old, new, 1), encoding='utf-8', errors='surrogateescape')")
text = text.replace("write_text(json.dumps(media, indent=2) + '\\n')", "write_text(json.dumps(media, indent=2) + '\\n', encoding='utf-8')")
text = text.replace("write_text(json.dumps(m, indent=2) + '\\n')", "write_text(json.dumps(m, indent=2) + '\\n', encoding='utf-8')")
text = text.replace("write_text(json.dumps(d, indent=2) + '\\n')", "write_text(json.dumps(d, indent=2) + '\\n', encoding='utf-8')")
text = text.replace("write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\\n')", "write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\\n', encoding='utf-8')")
p.write_text(text, encoding='utf-8')

text = (previous / 'commit_owned.py').read_text(encoding='utf-8')
text = text.replace("'art/vanguard/animation_review/javelin_idle_counts_r114',", "'art/vanguard/animation_review/javelin_attentive_counts_r115',")
text = text.replace('javelin_count1_r113/approve.py', 'javelin_idle_counts_r114/approve.py').replace('javelin_count1_r113/approval.json', 'javelin_idle_counts_r114/approval.json')
text = text.replace('Vanguard reduced-count relaxed idles R114 and R113 approval', 'Vanguard reduced-count attentive idles R115 and R114 approval')
text = text.replace('art/vanguard/animation_review/javelin_idle_counts_r114/, own approval/checklist rows', 'art/vanguard/animation_review/javelin_attentive_counts_r115/, own approval/checklist rows')
text = text.replace('R113 last-javelin throw 3D-APPROVED by author. R114 one/two-javelin relaxed idles PROPOSED', 'R114 reduced-count relaxed idles 3D-APPROVED by author. R115 one/two-javelin attentive idles PROPOSED')
text = text.replace("prefix='vanguard-r114-'", "prefix='vanguard-r115-'")
text = text.replace('art(vanguard): approve last throw and review reduced-count relaxed idles', 'art(vanguard): approve relaxed variants and review reduced-count attentive idles')
text = text.replace('Record exact R113 author approval. Prepare one- and two-javelin relaxed idle derivatives from approved R105, changing surplus-spare visibility only. Saved motion/model/material comparisons and complete matched-count material review passed; author approval of R114 and native export/install remain pending.', 'Record exact R114 author approval. Prepare one- and two-javelin attentive idle derivatives from approved R108, changing surplus-spare visibility only. Saved motion/model/material comparisons and complete matched-count material review passed; author approval of R115 and native export/install remain pending.')
p = HERE / 'commit_owned.py'
assert not p.exists()
p.write_text(text, encoding='utf-8')

text = '''"""Record the exact author verdict on both complete R114 relaxed variants."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
receipt = {
    'state': '3D-APPROVED', 'date': '2026-10-07', 'author_quote': 'Good next?',
    'review_commit': '1d663701', 'scene_hashes': {}, 'scenes': {},
    'scope': 'Both complete R114 relaxed idle variants, one/two javelins, displayed side by side from front-quarter and throwing-arm side. No export/install, native count transition or game acceptance.'
}
for count in (2, 1):
    m = json.loads((HERE / f'manifest{count}.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
    receipt['scene_hashes'][str(count)] = m['sha256']
    receipt['scenes'][str(count)] = m['scene']
(HERE / 'approval.json').write_text(json.dumps(receipt, indent=2) + '\\n')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text(encoding='utf-8'))
for count in (2, 1):
    item = d[f'javelin_count{count}_relaxed_idle_r114']
    assert item['sha256'] == receipt['scene_hashes'][str(count)]
    item.update(status='3D-APPROVED reduced-count relaxed idle; no export/install', author_review=receipt['author_quote'], approval='javelin_idle_counts_r114/approval.json')
p.write_text(json.dumps(d, indent=2) + '\\n')
p = AR.parent / 'APPROVALS.md'
s = p.read_text(encoding='utf-8', errors='surrogateescape')
old = next(r for r in s.splitlines() if r.startswith('| Reduced-count relaxed idles (R114) |'))
new = '| Reduced-count relaxed idles (R114) | 3D-APPROVED | animation_review/javelin_idle_counts_r114/approval.json; exact scene hashes, review commit 1d663701 | Author: "Good next?" (2026-10-07), after both complete matched-count views | R105 body/arm/grips/appearance preserved; only surplus-spare visibility differs. Native export and game QA remain open. |'
p.write_text(s.replace(old, new, 1), encoding='utf-8', errors='surrogateescape')
print('R114 exact author approval recorded for both saved variants.')
'''
p = previous / 'approve.py'
assert not p.exists()
p.write_text(text, encoding='utf-8')

p = HERE.parents[3] / 'WORK_LOG.md'
raw = p.read_bytes()
marker = b'Vanguard reduced-count attentive idles R115 and R114 approval'
assert marker not in raw
row = b'| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard reduced-count attentive idles R115 and R114 approval | art/vanguard/animation_review/javelin_attentive_counts_r115/, own approval/checklist rows and U-VAN-02 evidence | ACTIVE: record relaxed-count approval; hide surplus spares on approved R108 attentive idle, verify and inspect complete matched-count views |'
p.write_bytes(raw.rstrip() + b'\n' + row + b'\n')
print('R115 scoped recipes prepared; source pose and equipment edits forbidden.')
