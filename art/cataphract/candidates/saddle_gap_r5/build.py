import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/saddle_gap_r5'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/varangian_barding_r4'),str(R/'art/tools')]
import split,pattern,gear_kit as gk
spec=json.loads((HERE/'contract.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/spec['source'])==spec['source_sha256']
original=bpy.data.objects[spec['original_body']]
geometry={o.name:pattern.geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
states={o.name:{'basis':list(map(list,o.matrix_basis)),'parent':o.parent.name if o.parent else None,
 'parent_type':o.parent_type,'parent_bone':o.parent_bone,'parent_inverse':list(map(list,o.matrix_parent_inverse)),
 'hide_render':o.hide_render,'modifiers':[(m.name,m.type,m.show_render,m.show_viewport) for m in o.modifiers],
 'materials':[{'link':s.link,'material':s.material.name if s.material else None} for s in o.material_slots] if o.type=='MESH' else []} for o in bpy.context.scene.objects}
poses={o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
rests={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
sections=[]
for name,limit,front in [(spec['front'],spec['gap_Y_bounds_m'][0],True),(spec['hind'],spec['gap_Y_bounds_m'][1],False)]:
 ob,report=split.make_section(original,name,limit,front);sections.append(report)
original.hide_render=True;original.hide_viewport=True;bpy.context.view_layer.update()
for name,h in geometry.items():assert pattern.geometry(bpy.data.objects[name])==h,name
for info in sections:
 ob=bpy.data.objects[info['name']];co,tris=split.used_world(ob,gk)
 info['evaluated_used_vertices']=len(co);info['evaluated_triangles']=len(tris);info['world_bounds_m']=[co.min(0).tolist(),co.max(0).tolist()]
 front=info['name']==spec['front']
 limit=spec['gap_Y_bounds_m'][0 if front else 1]
 assert (co[:,1].max()<=limit+.008 if front else co[:,1].min()>=limit-.008),info
 print('## armor section',json.dumps(info),flush=True)
file=OUT/'_work/cataphract_front_hind_saddle_gap_r5.blend';file.parent.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
record={'contract':spec,'scene':str(file.relative_to(R)),'sha256':sha(file),'sections':sections,
 'protected_geometry':geometry,'protected_states':states,'protected_poses':poses,'protected_rest_matrices':rests,
 'coverage':spec['coverage'],'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2))
assert sha(R/spec['source'])==spec['source_sha256'];print('## saved saddle gap candidate',file,flush=True)
