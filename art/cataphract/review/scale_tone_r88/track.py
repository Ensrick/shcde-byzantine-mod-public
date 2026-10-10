from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
claim='Scale armor tone R88';review='art/cataphract/review/scale_tone_r88/README.md'
p=R/'WORK_LOG.md';s=p.read_text(encoding='utf-8')
if '--finish' not in sys.argv:
 d=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));cat=next(x for x in d['deliverables'] if x['id']=='U-CAT');part=next(x for x in cat['items'] if x['id']=='U-CAT-03')
 print('Owned work item',part['id'],part['status'])
 assert not any('ACTIVE '+claim in line for line in s.splitlines())
 s+='\n| 2026-10-10 | Sol (ChatGPT Codex, Cataphract chat) | ACTIVE '+claim+' | '+review+'; own U-CAT-03/current review | Material-only match of full scale metal to lamellar/helmet. Preserve R87 helmet placement, original PBR pixels, body/rig/pose/cloth and all geometry. Headless previews, no game writes. |\n'
 p.write_text(s,encoding='utf-8');sys.exit()
r=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert json.loads((H/'saved_checks.json').read_text(encoding='utf-8'))['status'].startswith('PASS')
status='PROPOSED R88 scale-body steel tone,2026-10-10: isolated torso/boots material copies, metallic-map-only desaturation/darkening and worn roughness, original leather/packed texture pixels/normal details preserved. All geometry/shape keys/UVs/weights/rigs/poses/attachments/helmet/material originals preserved on reopened native. Five native views and exact R87 comparison references self-reviewed. Author/motion/team/variants/export/game remain OPEN; no install.'
p=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';d=json.loads(p.read_text(encoding='utf-8'));d['scale_outfit_review']=review;d['scale_outfit_scene']=r['scene'];d['scale_outfit_scene_sha256']=r['scene_sha256'];d['scale_outfit_status']=status;d['scale_tone_receipt']='art/cataphract/review/scale_tone_r88/scene_receipt.json';d['scale_helmet_fit_inherited']='Exact R87 geometry/placement preserved; helmet fitting author review remains pending.';p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=R/'art/cataphract/APPROVALS.md';s=p.read_text(encoding='utf-8');s+='\n| '+claim+' | PROPOSED static review,2026-10-10 | review/scale_tone_r88/README.md; scene_receipt.json; saved_checks.json | Metal-only tone/roughness with original texture pixels and R87 geometry retained; five native views/matched comparisons | Author/export/full appearance and game OPEN; no install |\n';p.write_text(s,encoding='utf-8')
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');d=json.loads(raw);cat=next(x for x in d['deliverables'] if x['id']=='U-CAT');part=next(x for x in cat['items'] if x['id']=='U-CAT-03')
for a,b in [(cat['current_parts'],cat['current_parts']+' Latest R88: '+status+' '+review),(part['evidence'],part['evidence']+' Latest R88: '+status+' '+review)]:
 a=json.dumps(a,ensure_ascii=False);b=json.dumps(b,ensure_ascii=False);assert raw.count(a)==1;raw=raw.replace(a,b)
p.write_text(raw,encoding='utf-8')
p=R/'WORK_LOG.md';s=p.read_text(encoding='utf-8');old=next(x for x in s.splitlines() if 'ACTIVE '+claim in x and 'Cataphract chat' in x);new='| 2026-10-10 | Sol (ChatGPT Codex, Cataphract chat) | ~~'+claim+'~~ | '+review+' | '+status+' |';p.write_text(s.replace(old,new),encoding='utf-8')
