"""Record this review only, preserving other owners' ledger rows and states."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent;R=H.parents[3]
review=json.loads((H/'self_review.json').read_text(encoding='utf-8'))
assert review['status']=='PROPOSED author review' and review['decoded_frames_inspected']==512
for gait in ['walk','canter']:
 assert json.loads((H/(gait+'_sample_fidelity.json')).read_text())['status'].startswith('PASS')
 assert len(json.loads((H/(gait+'_render_receipt.json')).read_text())['frames'])==(257 if gait=='walk' else 256)
rel=H.relative_to(R).as_posix()
note=(' R91 matching scale rider/horse static appearance 3D-APPROVED2026-10-10, author Excellent; '
      'art/cataphract/review/horse_scale_r91/author_approval.json. '
      'R92 steel/gilded scale walking and canter outfit combinations PROPOSED: '+rel+'/README.md. '
      'Original horse armor dynamics and unedited horse motion retained; corrected R81 shield chain, '
      'current scale body/helmet/R90 shoulders, approved cape/plume physics caches fitted '
      '(walking R52 native Cloth/filtering;canter R54 PBD/spring-chain), '
      'metal-mask gold shaders preserve worn source PBR maps.65 reopened samples per gait verify source '
      'horse matrices/raw cape/transferred evaluated plume;512 complete decoded review frames across '
      'eight native clips plus gilded close-up self-reviewed. Native dynamic cape trials failed and '
      'are excluded. Finite contacts/inherited fractional canter issues recorded; author verdict, '
      'other actions/loadouts/triangular catalog/export/game remain open. No install.')
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');d=json.loads(raw);cat=next(x for x in d['deliverables'] if x['id']=='U-CAT')
for target,key in [(cat,'current_parts')]+[(x,'evidence') for x in cat['items'] if x['id'] in ['U-CAT-02','U-CAT-03']]:
 old=target[key];assert 'R92 steel/gilded scale walking' not in old
 a=json.dumps(old,ensure_ascii=False);b=json.dumps(old+note,ensure_ascii=False);assert raw.count(a)==1;raw=raw.replace(a,b)
p.write_text(raw,encoding='utf-8')
p=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';d=json.loads(p.read_text(encoding='utf-8'))
d['matching_horse_scale_author_approval']='art/cataphract/review/horse_scale_r91/author_approval.json'
d['scale_movement_review']=rel+'/README.md';d['scale_movement_status']=note.strip()
d['scale_movement_receipts']=[rel+'/'+g+'_scene_receipt.json' for g in ['walk','canter']]
p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
p=R/'art/cataphract/APPROVALS.md';raw=p.read_text(encoding='utf-8')
raw=raw.replace('| Matching horse scale armor R91 | PROPOSED static review2026-10-10 |','| Matching horse scale armor R91 | 3D-APPROVED shown static appearance2026-10-10 |')
raw+='\n| Scale walking/canter and gilding R92 | PROPOSED author review2026-10-10 | '+rel+'/README.md; self_review.json; both scene receipts | '+note.strip()+' | Other actions/loadouts/export/game pending; no install |\n'
p.write_text(raw,encoding='utf-8')
p=R/'WORK_LOG.md';raw=p.read_text(encoding='utf-8');lines=raw.splitlines();matches=[i for i,s in enumerate(lines) if '| Scale movement and gilding R92 |' in s and 'Cataphract chat' in s];assert len(matches)==1
lines[matches[0]]='| 2026-10-10 | Sol (ChatGPT Codex, Cataphract chat) | PROPOSED Scale movement and gilding R92 | '+rel+'; own R91 approval/CURRENT/U-CAT rows | '+note.strip()+' |'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Recorded owned R92 review and R91 static verdict; author motion/game acceptance stays open')
