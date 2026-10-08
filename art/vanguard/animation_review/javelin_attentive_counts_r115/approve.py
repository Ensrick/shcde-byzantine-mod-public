"""Record the exact author verdict on both complete R115 attentive variants."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
AR = HERE.parent
receipt = {
    'state': '3D-APPROVED', 'date': '2026-10-07', 'author_quote': 'Ok next',
    'review_commit': 'b3be439f', 'scene_hashes': {}, 'scenes': {},
    'scope': 'Both complete R115 attentive idle variants, one/two javelins, displayed side by side from front-quarter and throwing-arm side. No export/install, native count transition or game acceptance.'
}
for count in (2, 1):
    m = json.loads((HERE / f'manifest{count}.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest() == m['sha256']
    receipt['scene_hashes'][str(count)] = m['sha256']
    receipt['scenes'][str(count)] = m['scene']
(HERE / 'approval.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
p = AR / 'CURRENT_REVIEW.json'
d = json.loads(p.read_text(encoding='utf-8'))
for count in (2, 1):
    item = d[f'javelin_count{count}_attentive_idle_r115']
    assert item['sha256'] == receipt['scene_hashes'][str(count)]
    item.update(status='3D-APPROVED reduced-count attentive idle; no export/install', author_review=receipt['author_quote'], approval='javelin_attentive_counts_r115/approval.json')
p.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')
p = AR.parent / 'APPROVALS.md'
s = p.read_text(encoding='utf-8', errors='surrogateescape')
old = next(r for r in s.splitlines() if r.startswith('| Reduced-count attentive idles (R115) |'))
new = '| Reduced-count attentive idles (R115) | 3D-APPROVED | animation_review/javelin_attentive_counts_r115/approval.json; exact scene hashes, review commit b3be439f | Author: "Ok next" (2026-10-07), after both complete matched-count views | R108 body/arm/grips/appearance preserved; only surplus-spare visibility differs. Native export and game QA remain open. |'
p.write_text(s.replace(old, new, 1), encoding='utf-8', errors='surrogateescape')
print('R115 exact author approval recorded for both saved variants.')
