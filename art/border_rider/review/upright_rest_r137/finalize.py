"""Bind successful native cloth output to portable review receipts."""
import json,hashlib,sys
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def portable(v):
 if isinstance(v,dict):return {k:portable(x) for k,x in v.items()}
 if isinstance(v,list):return [portable(x) for x in v]
 if isinstance(v,str):return v.replace(str(R),'<repository>').replace(R.as_posix(),'<repository>')
 return v
for kind in sys.argv[1:] or ('lift','relaxed'):
 root=R/'art/border_rider/review'/('upright_'+kind+'_cape_r137')
 name='idle_loop_receipt.json' if kind=='relaxed' else 'idle_shot_receipt.json'
 loop=json.loads((root/name).read_text());src=Path(loop['candidate']);assert sha(src)==loop['candidate_sha256']
 assert all(loop['max_contacts'][k]==0 for k in ('arms','horse','quiver','spear','shield'))
 assert loop['native_cache_baked'] and loop['wind']==0 and loop['turbulence']==0
 native=json.loads((O/(kind+'_native_receipt.json')).read_text())
 rec=dict(id=kind,candidate=src.relative_to(R).as_posix(),candidate_sha256=sha(src),source=native['candidate'],source_sha256=native['candidate_sha256'],frame_range=[loop['start'],loop['end']],fps=loop['fps'],lift_seconds=1.5 if kind=='lift' else None,cycle_seconds=320/30 if kind=='relaxed' else None,cloth=dict(native_physics=True,wind=0,turbulence=0,cycles=loop['motion_cycles'],loop_fit_m=loop.get('maximum_loop_fit_m'),max_contacts=loop['max_contacts'],armor_residual_pending=loop['max_contacts']['armor']>0),installed=False,author_review='pending')
 (O/(kind+'_receipt.json')).write_text(json.dumps(rec,indent=2)+'\n')
 for file in ('idle_shot_capture_receipt.json','saved_segmented_input_fit.json','idle_shot_receipt.json',name):
  p=root/file
  data=json.loads(p.read_text());s=json.dumps(dict(original_receipt_sha256=sha(p),data=portable(data)),indent=2)
  (O/(kind+'_'+file)).write_text(s+'\n')
 print(kind,'complete cloth',loop['max_contacts'])
