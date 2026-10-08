"""Saved-case attachments at every whole and half frame; released death ends."""
import bpy,sys,json,hashlib
import numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O))
import propagate as fit
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=json.loads((O/'inputs.json').read_text());audit=O/'bank_attachment_audit.json'
results=json.loads(audit.read_text())['actions'] if audit.exists() else []
for row in rows:
 rec=json.loads((O/(row['id']+'_receipt.json')).read_text());source=R/row['source'];candidate=R/rec['candidate']
 assert sha(source)==row['source_sha256'] and sha(candidate)==rec['candidate_sha256']
 assert rec['original_motion_curves_exact'] and not rec['sampled_equipment_contacts']
 if any(x['id']==row['id'] and x['candidate_sha256']==rec['candidate_sha256'] for x in results):continue
 results=[x for x in results if x['id']!=row['id']]
 bpy.ops.wm.open_mainfile(filepath=str(candidate));sc=bpy.context.scene;start,end=rec['frame_range']
 tack=bpy.data.objects['BR_Tack' if row['native'] else 'BR_R89_Display_BR_Tack'];case=bpy.data.objects['R136_Case'];peak=0.;count=0
 for f in np.arange(start,end+.1,.5):
  if rec['death_release'] is not None and f>=rec['death_release']:continue
  sc.frame_set(int(f),subframe=float(f-int(f)));tt=fit.tree(tack);ct=fit.tree(case)
  for n in ('R136_Saddle_Strap_1','R136_Saddle_Strap_2'):
   p=fit.world(bpy.data.objects[n]);peak=max(peak,float(tt.find_nearest(p[:4].mean(0))[3]),float(ct.find_nearest(p[-4:].mean(0))[3]))
  count+=1
 assert peak<.0005,(row['id'],peak)
 death=None
 if rec['death_release'] is not None:
  sc.frame_set(end);final=fit.world(case);z=float(final[:,2].min());bowz=float(fit.world(bpy.data.objects['R136_Cased_Bow'])[:,2].min())
  bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(end)
  original=next(o for o in bpy.data.objects if 'Curved_Leather_Bow_Case' in o.name and not o.hide_render)
  old=fit.world(original);delta=float(np.linalg.norm(final-old,axis=1).max());assert delta<5e-6,(row['id'],delta)
  death=dict(original_final_case_vertex_error_m=delta,case_min_z_m=z,bow_min_z_m=bowz,original_drop_preserved=True)
 results.append(dict(id=row['id'],candidate_sha256=rec['candidate_sha256'],half_frame_attachment_samples=count,max_endpoint_gap_m=peak,death_final=death))
 print('## R136 half-frame attachment audit',row['id'],count,peak,flush=True)
 (O/'bank_attachment_audit.json').write_text(json.dumps(dict(actions=results,contact_coverage='Existing propagation receipts: 10 selected whole/fractional phases per action; not every half-frame',attachment_coverage='Every whole and half frame before release; death final compared vertex-for-vertex with original',author_review='pending',installed=False),indent=2)+'\n')
