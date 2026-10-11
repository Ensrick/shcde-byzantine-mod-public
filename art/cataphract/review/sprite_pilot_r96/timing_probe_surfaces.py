"""Read-only native gait period probe; not a timing or animation edit."""
from pathlib import Path
import json,hashlib,bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
spec=next(a for a in json.loads((H/'approved_sources.json').read_text(encoding='utf8'))['actions'] if a['action']=='walk')
p=R/spec['scene'];assert sha(p)==spec['sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
summary=[]
for rig in rigs:
 samples={}
 for frame in [0,8,16,24,32,40,48,56,64,72,80,88,96,104,112,120,128]:
  bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
  samples[frame]={b.name:np.array(b.matrix_basis,dtype=float) for b in rig.pose.bones}
 values=[]
 for step in [8,16,32,64,128]:
  pairs=[(a,a+step) for a in samples if a+step in samples]
  errors={n:max(float(np.abs(samples[a][n]-samples[b][n]).max()) for a,b in pairs) for n in samples[0]}
  values.append({'offset_frames':step,'pairs':len(pairs),'max_basis_difference':max(errors.values()),'changed_bones':[n for n,e in errors.items() if e>2e-6]})
 summary.append({'rig':rig.name,'bones':len(rig.pose.bones),'offset_comparisons':values})
visible=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
surfaces={}
for frame in [0,8,16,24,32,40,48,56,64,72,80,88,96,104,112,120,128]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();surfaces[frame]={}
 for o in visible:
  e=o.evaluated_get(dg);mesh=e.to_mesh();v=np.array([tuple(e.matrix_world@x.co) for x in mesh.vertices]);e.to_mesh_clear();surfaces[frame][o.name]=v
surface_results=[]
for n in surfaces[0]:
 pairs=[(a,a+32) for a in surfaces if a+32 in surfaces]
 errors=[float(np.linalg.norm(surfaces[a][n]-surfaces[b][n],axis=1).max()) for a,b in pairs]
 surface_results.append({'object':n,'vertices':len(surfaces[0][n]),'offset_frames':32,'pairs':len(pairs),'maximum_vertex_distance_metres':max(errors)})
assert sha(p)==spec['sha256']
dest=H/'timing_probe_surfaces.json';assert not dest.exists()
dest.write_text(json.dumps({'source':spec['scene'],'sha256':spec['sha256'],'rig_basis_comparisons':summary,'surface_periodicity_32':surface_results,'scope':'Finite native basis and evaluated-surface periodicity probe. No hoof contact, timing correction, altered sample/export or game acceptance.'},indent=2)+'\n',encoding='utf8')
print('## R96 read-only gait timing probe complete',flush=True)
