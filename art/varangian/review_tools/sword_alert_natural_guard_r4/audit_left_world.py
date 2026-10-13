"""Resolve disclosed sleeve-layer counter change against actual frozen left geometry."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';sys.path.insert(0,str(H));import geometry
b=json.loads((O/'build_receipt_c.json').read_text());data={}
for label,path in [('source',R/b['source']),('candidate',O/b['candidate'])]:
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];row={'matrices':{n:np.array(rig.matrix_world@rig.pose.bones[n].matrix) for n in ['clavicle_l','upperarm_l','lowerarm_l','hand_l']},'surfaces':{}}
 for n in ['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso']:
  v,t,w=geometry.surface(n);row['surfaces'][n]=(np.array([tuple(p) for p in v]),t,w)
 data[label]=row
out={'candidate_sha256':b['candidate_sha256'],'left_world_matrix_max_error':{n:float(np.max(np.abs(a-data['candidate']['matrices'][n]))) for n,a in data['source']['matrices'].items()},'surface_regions':{}}
for n,(v,t,w) in data['source']['surfaces'].items():
 c=data['candidate']['surfaces'][n][0];ids=[i for i,p in enumerate(v) if p[0]>.05];arm=[i for i,p in enumerate(w) if geometry.armweight(p,'l')>.75];out['surface_regions'][n]={'positive_x_vertices':len(ids),'positive_x_max_delta_m':float(np.max(np.linalg.norm(c[ids]-v[ids],axis=1))), 'left_arm_vertices':len(arm),'left_arm_max_delta_m':float(np.max(np.linalg.norm(c[arm]-v[arm],axis=1))) if arm else None}
(O/'left_world_audit.json').write_text(json.dumps(out,indent=2)+'\n');print('LEFT_WORLD_AUDIT',json.dumps(out),flush=True)
