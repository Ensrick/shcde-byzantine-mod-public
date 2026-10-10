"""Localize evaluated finger changes without changing protected fingers."""
import bpy, json, sys
from pathlib import Path
import numpy as np
out=Path(sys.argv[-1]);out.mkdir(exist_ok=False,parents=True)
def snap():
 bpy.context.scene.frame_set(240);bpy.context.view_layer.update();r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows={}
 for side in ['r','l']:
  hand=r.pose.bones['hand_'+side].matrix.inverted()
  for p in r.pose.bones:
   if p.name.endswith('_'+side) and p.name.startswith(('thumb_','index_','middle_','ring_','pinky_')):
    rows[p.name]=dict(local=np.array(hand@p.matrix).tolist(),basis=np.array(p.matrix_basis).tolist(),constraints=[dict(type=c.type,name=c.name) for c in p.constraints])
 o=bpy.data.objects['Male_Peasant_Arms'];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();names={g.index:g.name for g in o.vertex_groups}
 for side in ['r','l']:
  indices=[v.index for v in me.vertices if sum(g.weight for g in v.groups if names[g.group]=='hand_'+side or (names[g.group].endswith('_'+side) and names[g.group].startswith(('thumb_','index_','middle_','ring_','pinky_'))))>.999]
  rows['fist_'+side]=dict(local=[list(r.pose.bones['hand_'+side].matrix.inverted()@o.matrix_world@me.vertices[i].co) for i in indices],weights=[[(names[g.group],g.weight) for g in me.vertices[i].groups] for i in indices],indices=indices,modifiers=[dict(name=m.name,type=m.type) for m in o.modifiers])
 rows['object_matrices']=dict(local=np.array(o.matrix_world).tolist(),evaluated=np.array(ev.matrix_world).tolist(),rig=np.array(r.matrix_world).tolist(),armature=dict(object=o.modifiers['Armature'].object.name,preserve_volume=o.modifiers['Armature'].use_deform_preserve_volume))
 ev.to_mesh_clear();return rows
a=snap();bpy.ops.wm.open_mainfile(filepath='C:/CodexArtBackups/lord-varangian/elbow_join_r21/candidate_v1/Lord_Elbow_Join_R21.blend');b=snap()
result={n:dict(error=float(np.max(np.abs(np.array(a[n]['local'])-np.array(b[n]['local'])))),candidate=a[n],source=b[n]) for n in b}
(out/'fingers.json').write_text(json.dumps(result,indent=2));print(sorted([(n,v['error']) for n,v in result.items()],key=lambda x:-x[1])[:8],flush=True)
