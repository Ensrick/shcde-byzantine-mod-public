"""Local upper-haunch weight correction trial, retaining every native gait control."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
import bpy,numpy as np
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54'
sys.path.insert(0,str(H.parent/'design_r51'));import mameluke_scene as ms
m=ms.build('lance');m['fix_bindings']();horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];rig=m['horse'];old=np.load(W/'capture.npz')['collider_Horse']
by={g.index:g.name for g in horse.vertex_groups};rest=np.array([v.co[:] for v in horse.data.vertices]);bind_world=np.array([horse.matrix_world@v.co for v in horse.data.vertices]);print('## body bind range',bind_world.min(0).tolist(),bind_world.max(0).tolist(),flush=True)
weights=np.zeros((len(rest),len(by)))
for v in horse.data.vertices:
 for g in v.groups:weights[v.index,g.group]=g.weight
np.savez_compressed(D/'horse_bind_original.npz',rest=rest,world=bind_world,weights=weights,names=np.array([by[i] for i in range(len(by))]))
# Restrict weight transfer to high croup skin. Smooth fade leaves lower thigh,
# knee, hock, hoof, tail, belly and the forward torso completely untouched.
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
f=smooth((bind_world[:,2]-1.02)/.27)*smooth((bind_world[:,1]-.02)/.14)*(1-smooth((bind_world[:,1]-.72)/.12))
groups=[g for g in horse.vertex_groups if g.name.startswith(('BackShoulder.','BackLeg.','BackUpperLeg.'))]
dst=horse.vertex_groups['Back'];moved=np.zeros(len(rest))
for v in horse.data.vertices:
 for g in groups:
  w=weights[v.index,g.index];take=w*f[v.index]
  if take>0:g.add([v.index],w-take,'REPLACE');moved[v.index]+=take
 if moved[v.index]>0:dst.add([v.index],moved[v.index],'ADD')
rows=[];captured=[];untouched=moved==0
for k in range(32):
 m['pose'](k*.8/32,'riding',upper_t=0.);bpy.context.view_layer.update();ev=horse.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();q=np.array([ev.matrix_world@v.co for v in mesh.vertices]);ev.to_mesh_clear();assert q.shape==old[k].shape;captured.append(q)
 rows.append({'phase':k,'max_changed_mm':float(np.linalg.norm(q-old[k],axis=1).max()*1000),'max_protected_change_mm':float(np.linalg.norm(q[untouched]-old[k,untouched],axis=1).max()*1000)})
assert max(r['max_protected_change_mm'] for r in rows)<.01
np.savez_compressed(D/'horse_weight_probe.npz',body=np.array(captured),moved=moved,fade=f)
(H/'horse_weight_probe.json').write_text(json.dumps({'changed_vertices':int((moved>0).sum()),'weight_transfer':'BackShoulder/BackLeg/BackUpperLeg to Back, high croup only','gait_controls':'unchanged','rows':rows,'status':'isolated diagnostic, not approved'},indent=2)+'\n')
print('## local horse weight trial',int((moved>0).sum()),rows,flush=True)
