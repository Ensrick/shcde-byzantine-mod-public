"""Actual reopened idle equipment/cape surfaces, every whole and half phase."""
import bpy,sys,json,hashlib
import numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O));import propagate as fit
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();results=[]
for kind in ('relaxed','attentive'):
 root=R/'art/border_rider/review'/('equipment_'+kind+'_cape_r136')
 cap=json.loads((root/'idle_shot_capture_receipt.json').read_text());p=Path(cap['candidate']);assert sha(p)==cap['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(91)
 protected={o.name:fit.mesh_digest(o) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('BR_R89_Display_')}
 assert len(protected)>15
 rec=json.loads((O/('spear_'+kind+'_receipt.json')).read_text());p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
 assert all(fit.mesh_digest(bpy.data.objects[n])==h for n,h in protected.items()),'Captured original mesh/keys/UV/slots changed'
 case=bpy.data.objects['BR_R89_Display_R136_Case'];tack=bpy.data.objects['BR_R89_Display_BR_Tack'];cape=bpy.data.objects['BR_R89_Loop_Fitted_Cloth'];peak=0.;contacts={};samples=0
 for f in np.arange(rec['frame_range'][0],rec['frame_range'][1]+.1,.5):
  sc.frame_set(int(f),subframe=float(f-int(f)));samples+=1;ct=fit.tree(case);tt=fit.tree(tack);cloth=fit.tree(cape)
  for n in fit.NN:
   ob=bpy.data.objects['BR_R89_Display_'+n];hits=len(cloth.overlap(fit.tree(ob)))
   if hits:contacts[n]=max(contacts.get(n,0),hits)
  for n in ('R136_Saddle_Strap_1','R136_Saddle_Strap_2'):
   points=fit.world(bpy.data.objects['BR_R89_Display_'+n]);peak=max(peak,float(ct.find_nearest(points[-4:].mean(0))[3]),float(tt.find_nearest(points[:4].mean(0))[3]))
 assert peak<.0005 and not contacts,(kind,peak,contacts)
 results.append(dict(kind=kind,candidate_sha256=rec['candidate_sha256'],protected_display_records=len(protected),samples=samples,max_strap_endpoint_gap_m=peak,cape_equipment_triangle_contacts=contacts))
 print('## R136 final saved cloth equipment audit',kind,samples,peak,contacts,flush=True)
 (O/'saved_cloth_audit.json').write_text(json.dumps(dict(results=results,author_review='pending',installed=False),indent=2)+'\n')
