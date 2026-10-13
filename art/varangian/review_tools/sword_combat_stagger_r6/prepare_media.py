import json,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_stagger_r6';b=json.loads((O/'build_receipt_a.json').read_text());p=O/'progress.json';assert not p.exists();x={'candidate_sha256':b['candidate_sha256'],'state':'PREPARING_NATIVE_MEDIA','author_review':'PENDING','stages':{}}
for n in ['render_a','package_a','encode_a']:
 x['active_stage']=n;p.write_text(json.dumps(x,indent=2));z=subprocess.run([sys.executable,'-X','utf8',str(H/'run_stage.py'),n],cwd=R);x['stages'][n]='COMPLETE' if z.returncode==0 else 'FAILED';p.write_text(json.dumps(x,indent=2));assert z.returncode==0,n
x['state']='COMPLETE_MEDIA_NATIVE_INSPECTION_PENDING';p.write_text(json.dumps(x,indent=2));print('COMBAT_MEDIA_COMPLETE',flush=True)
