import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from geometry import surface,tree
x=json.loads((S/'manifest_d.json').read_text());bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];g=surface(bpy.data.objects['Varangian_Armour_Torso'],True);ids={i for i,w in enumerate(g['w']) if sum(v for n,v in w.items() if n.endswith('_l') and n.startswith(('upperarm','lowerarm','hand')))>.85};g['t']=np.array([t for t in g['t'] if all(int(i) in ids for i in t)]);wrap=bpy.data.objects['Walk R2 cloak | Shoulder wrap'];w=surface(wrap);pairs=tree(g).overlap(tree(w));out=[]
for a,b in pairs:
 for i in w['t'][b]:out.append(w['v'][int(i)].tolist())
v=np.array(out);result=dict(candidate_sha256=x['candidate_sha256'],upperarm_head=list(rig.matrix_world@rig.pose.bones['upperarm_l'].head),upperarm_tail=list(rig.matrix_world@rig.pose.bones['upperarm_l'].tail),contact_points=out,contact_bbox=[v.min(axis=0).tolist(),v.max(axis=0).tolist()] if len(v) else None,corrective_values=[(k.name,k.value) for k in wrap.data.shape_keys.key_blocks if k.name.startswith('Axe') and k.value!=0],points=len(out))
record('cloth_diagnosis_d.json',result);print(json.dumps(result),flush=True)
