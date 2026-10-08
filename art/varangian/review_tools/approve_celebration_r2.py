"""Bind the author's 2026-10-08 verdict to the frozen R2 source, without touching art."""
from pathlib import Path
import hashlib, json
ROOT=Path(__file__).absolute().parents[3]
H=ROOT/'art/varangian/review_tools/sword_celebrate_r2'
OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
quote='Excellent, Next?'
scene=OUT/'Varangian_Sword_Celebration_R2.blend'
expected='b6607a30f6e1029298858e12600e955cef676a7bf02cf83ff34796471479f29d'
assert hashlib.sha256(scene.read_bytes()).hexdigest()==expected
def replace(p,a,b):
    raw=p.read_bytes(); aa=a.encode(); assert aa in raw,(p,a); p.write_bytes(raw.replace(aa,b.encode(),1))
log=ROOT/'WORK_LOG.md'
with log.open('ab') as f:f.write(b'\r\n- Sol (ChatGPT Codex), celebration R2 approval and sword disease ragdoll preview, own review_tools/sword_disease_r1 and sword checklist/approval/U-VAR rows, 2026-10-08\r\n')
for base in (H,OUT):
    p=base/'manifest.json';d=json.loads(p.read_text());d.update(state='3D-APPROVED',author_review={'quote':quote,'date':'2026-10-08','scope':'Complete source celebration, three views; sprites and runtime deferred'},proposal_commit='67d84e95');p.write_text(json.dumps(d,indent=2)+'\n')
p=H/'case.json';d=json.loads(p.read_text());d.update(state='3D-APPROVED',author_review={'quote':quote,'date':'2026-10-08','scope':'Complete source celebration'});p.write_text(json.dumps(d,indent=2)+'\n')
replace(H/'README.md','PROPOSED; complete source author review pending.','3D-APPROVED 2026-10-08: "Excellent, Next?" Complete source celebration; sprite and runtime review deferred.')
with (H/'README.md').open('a') as f:f.write('\nAuthor verdict closes the complete source gesture correction. Earlier pending statements describe proposal-stage evidence, retained below for provenance. Frozen scene SHA-256 '+expected+'.\n')
replace(H/'INCIDENT.md','OPEN: complete corrected source review pending.','CLOSED for source gesture correction, 2026-10-08: author "Excellent, Next?". Original failures and proposal-stage notes retained; no export or installation.')
p=ROOT/'art/varangian/CHECKLIST_SWORD_SHIELD.md'
replace(p,'Updated 2026-10-07.','Updated 2026-10-08.')
replace(p,'PROPOSED 2026-10-07; complete-motion author verdict pending after dual-arm/vigor correction | Review complete corrected action and recovery','3D-APPROVED 2026-10-08: "Excellent, Next?" | Freeze for the complete-unit sprite review')
replace(p,'approvals: 2 of 9 complete','approvals: 3 of 9 complete')
replace(p,'| 6 | Death A (disease) | B3 backward fall | none | not started | The melee death without the blood splatter','| 6 | Death A (disease) | B3 backward fall | Forward ragdoll adaptation in progress on the current sword/shield look | In progress 2026-10-08 | Complete current-loadout review, without blood')
with (ROOT/'art/varangian/APPROVALS.md').open('a') as f:f.write('\n| Sword-and-shield celebration R2 | 3D-APPROVED 2026-10-08: "Excellent, Next?" | 67d84e95; blend SHA-256 `'+expected+'` | review_tools/sword_celebrate_r2; complete quarter, side and game MP4s | Complete-unit sprite export and runtime timing |\n')
p=ROOT/'PROJECT_WORK_ITEMS.json'
replace(p,'sword overhead and horizontal approved; voice/install baselines retained.','sword overhead, horizontal and celebration R2 approved; voice/install baselines retained.')
replace(p,'Sword celebration R2 is proposed with both props raised and shaken from shoulders/elbows, planted feet and fresh cloth;','Sword celebration R2 is 3D-approved 2026-10-08 (author: Excellent, Next?), scene b6607a30 from proposal67d84e95, with both props raised and shaken from shoulders/elbows, planted feet and fresh cloth;')
replace(p,'Shield/rest/walk corrections, deaths and climbing remain pending;','Current sword/shield disease death adaptation is in progress; shield/rest/walk corrections, other deaths and climbing remain pending;')
print('CELEBRATION_APPROVAL_RECORDED',expected)
