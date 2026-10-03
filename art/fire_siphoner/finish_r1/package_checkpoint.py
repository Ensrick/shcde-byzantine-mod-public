"""Verified final binary/check/review backup; no game or Downloads writes."""
from pathlib import Path
import zipfile,json,hashlib
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'final_receipt.json').read_text());assert sha(r['candidate'])==r['candidate_sha256']
for file in ('final_motion_checks.json','final_bank_checks.json','export_pose_checks.json','sprite_smoke_checks.json'):assert json.loads((HERE/file).read_text())['complete']
files=[HERE/'fire_siphoner_final_art_r1.blend',REPO/'art/tools/anim_cookbook.py',REPO/'runtime/preview/tools/unit_fire_siphoner_final.py']
files+=list(HERE.glob('*.py'))+list(HERE.glob('*.md'))+list(HERE.glob('*.json'))
files+=[HERE/'native'/name for name in ('arrow.npz','forward.npz','arrow_final_display.npz','forward_final_display.npz')]
files+=list((HERE/'review').glob('*.png'))+list((HERE/'review').glob('*.gif'))
files+=list((HERE/'sprite_smoke/frames').rglob('*.png'))+list((HERE/'sprite_smoke/frames').rglob('*.json'))
files=sorted(set(p for p in files if p.name!='backup_receipt.json'));hashes={str(p.relative_to(REPO)).replace('\\','/'):sha(p) for p in files};out=HERE/'fire_siphoner_final_art_20261003.zip'
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
 for p in files:z.write(p,str(p.relative_to(REPO)).replace('\\','/'))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for name,h in hashes.items():assert hashlib.sha256(z.read(name)).hexdigest()==h,name
(HERE/'backup_receipt.json').write_text(json.dumps({'archive':str(out),'sha256':sha(out),'bytes':out.stat().st_size,'candidate_sha256':r['candidate_sha256'],'verified_members':hashes,'game_modified':False},indent=2));print('VERIFIED CHECKPOINT',out,len(hashes),out.stat().st_size)
