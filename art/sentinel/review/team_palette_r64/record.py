"""Freeze the author's R63 paint verdict without rewriting historical receipts."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
UNIT=HERE.parents[1]
R63=HERE.parent/'shields_finish_r63'
inventory=json.loads((R63/'candidate_inventory.json').read_text(encoding='utf-8'))
rows=[]
for item in inventory['patterns']:
    path=UNIT/item['candidate']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==item['candidate_sha256']
    rows.append({k:item[k] for k in ('number','key','candidate','candidate_sha256')})
changed=[r for r in rows if r['number'] in (2,4,5,7)]
receipt={'date':'2026-10-07','state':'3D-APPROVED','author_words':'Excellent.',
         'implementation_commit':'4af7404b','scope':'White flower/border and diamonds; both pale gold crosses. Pattern layouts and unrelated approvals retained.',
         'candidates':changed,'preview_sha256':json.loads((R63/'checks.json').read_text())['media']['shield_patterns_red_blue.jpg'],
         'deferred':'Sprite masks, spawn-bank integration, staged export/install and in-game acceptance.'}
(R63/'approval.json').write_text(json.dumps(receipt,indent=2)+'\n')
for row in rows:
    row.update(status='author_approved_3d',approval='review/shields_finish_r63/approval.json' if row['number'] in (2,4,5,7) else 'shield_patterns_r15/APPROVED_PATTERNS.json')
(HERE/'APPROVED_PATTERNS.json').write_text(json.dumps({'date':'2026-10-07','scope':'Latest approved seven-pattern inventory after R63 paint verdict; no runtime integration implied.','patterns':rows},indent=2)+'\n')
