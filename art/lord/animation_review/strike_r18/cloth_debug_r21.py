import bpy,json,numpy as np
from pathlib import Path
o=bpy.data.objects['Lord_R21_Cloth_Solver_Cape'];scene=bpy.context.scene;cloth=next(m for m in o.modifiers if m.type=='CLOTH')
def props(x):return {p.identifier:getattr(x,p.identifier) for p in x.bl_rna.properties if p.type in ['FLOAT','INT','BOOLEAN','ENUM','STRING'] and not p.is_readonly and not getattr(p,'is_array',False)}
d=dict(gravity=list(scene.gravity),use_gravity=scene.use_gravity,cloth=props(cloth.settings),collision=props(cloth.collision_settings),groups=[(g.name,g.index) for g in o.vertex_groups],counts={g.name:sum(any(w.group==g.index and w.weight>.99 for w in v.groups) for v in o.data.vertices) for g in o.vertex_groups})
for ob in bpy.data.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
scene.frame_set(1);bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();q=np.array([list(ev.matrix_world@v.co) for v in me.vertices]);ev.to_mesh_clear();d['initial_bounds']=[q.min(0).tolist(),q.max(0).tolist()]
pin=o.vertex_groups[cloth.settings.vertex_group_mass];d['pins']=[dict(id=v.index,co=list(v.co)) for v in o.data.vertices if any(w.group==pin.index and w.weight>.99 for w in v.groups)]
raw=np.load(Path(bpy.data.filepath).parent/'cloth_latest.npz');ids=[r['id'] for r in d['pins']];d['pin_error_mm']=np.linalg.norm(raw['positions'][ids]-q[ids],axis=1).tolist();d['raw_bounds']=[raw['positions'].min(0).tolist(),raw['positions'].max(0).tolist()];d['fps_base']=scene.render.fps_base
(Path(bpy.data.filepath).parent/'debug.json').write_text(json.dumps(d,indent=2));print('## debug',d['gravity'],d['cloth'],flush=True)
