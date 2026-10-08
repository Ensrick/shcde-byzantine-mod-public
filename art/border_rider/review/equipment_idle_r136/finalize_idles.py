"""Publish portable receipts for the independently saved fresh cape loops."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def portable(v):
 if isinstance(v,dict):return {k:portable(x) for k,x in v.items()}
 if isinstance(v,list):return [portable(x) for x in v]
 if isinstance(v,str):
  return v.replace(str(R),'<repository>').replace(R.as_posix(),'<repository>')
 return v
for kind in ('relaxed','attentive'):
 root=R/'art/border_rider/review'/('equipment_'+kind+'_cape_r136')
 native=json.loads((O/('spear_'+kind+'_native_receipt.json')).read_text())
 loop=json.loads((root/'idle_loop_receipt.json').read_text());src=Path(loop['candidate'])
 assert sha(src)==loop['candidate_sha256']
 assert all(loop['max_contacts'][k]==0 for k in ('arms','horse','spear','quiver','shield'))
 assert loop['wind']==0 and loop['turbulence']==0 and loop['native_cache_baked']
 for name in ('idle_shot_capture_receipt.json','saved_segmented_input_fit.json','idle_shot_receipt.json','idle_loop_receipt.json'):
  p=root/name;dest=O/(kind+'_'+name);dest.write_text(json.dumps(dict(original_receipt_sha256=sha(p),data=portable(json.loads(p.read_text()))),indent=2)+'\n')
 rec=dict(id='spear_'+kind,candidate=src.relative_to(R).as_posix(),candidate_sha256=sha(src),source=native['candidate'],source_sha256=native['candidate_sha256'],frame_range=[loop['start'],loop['end']],fps=loop['fps'],cycle_seconds=(loop['end']-loop['start'])/loop['fps'],cape=dict(native_physics=True,cycles=loop['motion_cycles'],wind=0,turbulence=0,loop_fit_m=loop['maximum_loop_fit_m'],max_contacts=loop['max_contacts'],armor_residual_pending=loop['residual_armor_clearance_pending']),author_review='pending',installed=False)
 (O/('spear_'+kind+'_receipt.json')).write_text(json.dumps(rec,indent=2)+'\n')
 print('## R136 complete equipped idle receipt',kind,loop['max_contacts'])
