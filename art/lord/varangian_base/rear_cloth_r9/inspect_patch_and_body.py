"""Read-only body timing and labelled rear bridge selection; no scene save."""
import bpy,sys,json
from pathlib import Path
import numpy as np
P=Path(__file__).parent.parent;sys.path[:0]=[str(P),str(P.parents[1]/'tools')]
import gear_kit as gk
OUT=Path(sys.argv[-1]);assert not OUT.exists();OUT.mkdir(parents=True)
scene=bpy.context.scene;report=json.loads((Path(bpy.data.filepath).parent/'report.json').read_text())
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];cl=next(m for m in cape.modifiers if m.type=='CLOTH');cl.show_viewport=cl.show_render=False
previous={};rows=[]
for f in range(120,301):
 scene.frame_set(f);bpy.context.view_layer.update();observations=[]
 for name in report['protected_objects']:
  v,_=gk.world_mesh(bpy.data.objects[name])
  if name in previous and len(v):observations.append(dict(object=name,maximum_step_m=float(np.linalg.norm(v-previous[name],axis=1).max())))
  previous[name]=v
 if observations:rows.append(dict(frame=f,objects=observations))
(OUT/'body_timing.json').write_text(json.dumps(dict(observations=rows,fps=60,scope='Actual protected model/weapon at every native frame; observed displacements, not a universal motion-quality pass.'),indent=2))
selected=[p.index for p in cape.data.polygons if set(p.vertices)&{456,457,458}]
assert selected==[398,399,400,401,402,403]
mat=bpy.data.materials.new('DIAGNOSTIC CYAN rear neckline bridge');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(0,.7,.9,1);bs.inputs['Roughness'].default_value=.8
cape.data.materials.append(mat)
for i in selected:cape.data.polygons[i].material_index=len(cape.data.materials)-1
(OUT/'patch_selection.json').write_text(json.dumps(dict(faces=selected,free_vertices=[456,457,458],purpose='Highlight the free rear throat-bridge end, not the main back cape or source body. No edits saved.'),indent=2))
scene.frame_start=scene.frame_end=120
sys.argv=[sys.argv[0],'--all5',str(OUT/'views')]
script=P/'render_motion_checkpoint_r19.py';code=script.read_text();__file__=str(script)
exec(compile(code,str(script),'exec'),globals())
print('## Body timing and six-face rear bridge inspected',flush=True)
