import bpy,json,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent; O=Path('D:/CodexArt/shcde-mameluke-design/design_r55');O.mkdir(parents=True,exist_ok=True)
rig=bpy.data.objects['AnimalArmature'];s=bpy.context.scene
rows={'actions':[(a.name,list(a.frame_range)) for a in bpy.data.actions], 'current_frame':s.frame_current,
      'bones':[(b.name,b.parent.name if b.parent else None) for b in rig.data.bones],
      'transforms':{n:np.array(bpy.data.objects[n].matrix_world).tolist() for n in ('AnimalArmature','Horse_Turntable','Review_Turntable')},
      'back_matrix':np.array(rig.matrix_world@rig.pose.bones['Back'].matrix).tolist()}
out={}
for name in ('Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R13_Arched_Tail_Opening_Leather'):
 ob=bpy.data.objects[name]
 for m in ob.modifiers:
  if m.type=='SOLIDIFY':m.show_viewport=False
 dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg);me=e.to_mesh()
 q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);out[name]=q
 rows[name]={'verts':len(q),'faces':[list(p.vertices) for p in me.polygons],'bbox':[q.min(0).tolist(),q.max(0).tolist()]};e.to_mesh_clear()
np.savez_compressed(O/'original_reference.npz',**out)
(O/'original_reference.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('## original reference actions',rows['actions'],flush=True)
print('## original reference frame',s.frame_current,flush=True)
