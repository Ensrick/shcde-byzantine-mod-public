import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/saddle_fit_r6'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/varangian_barding_r4'),str(R/'art/tools')]
import model,pattern,gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();spec=json.loads((HERE/'contract.json').read_text())
assert sha(R/spec['source'])==spec['source_sha256']
geos={o.name:pattern.geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
states={o.name:{'basis':list(map(list,o.matrix_basis)),'parent':o.parent.name if o.parent else None,
 'parent_type':o.parent_type,'parent_bone':o.parent_bone,'parent_inverse':list(map(list,o.matrix_parent_inverse)),
 'hide_render':o.hide_render,'modifiers':[(m.name,m.type,m.show_render,m.show_viewport) for m in o.modifiers],
 'materials':[{'link':s.link,'material':s.material.name if s.material else None} for s in o.material_slots] if o.type=='MESH' else []} for o in bpy.context.scene.objects}
poses={o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
rests={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
original=bpy.data.objects['Cataphract_R3_Full_Croup_Flanks_Tail_Split']
armor,regions=model.sections(original);bpy.context.view_layer.update()
tack,parts,report=model.tack(bpy.data.objects['BR_Tack'],armor,gk)
hidden=['BR_Tack','Cataphract_R5_Front_Quarter_Armor','Cataphract_R5_Hind_Quarter_Armor']
for name in hidden:bpy.data.objects[name].hide_render=True;bpy.data.objects[name].hide_viewport=True
bpy.context.view_layer.update()
for n,h in geos.items():assert pattern.geometry(bpy.data.objects[n])==h,n
file=OUT/'_work/cataphract_curved_saddle_narrow_gap_r6.blend';file.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
record={'contract':spec,'scene':str(file.relative_to(R)),'sha256':sha(file),'regions':regions,'saddle':report,
 'intentional_hidden':hidden,'protected_geometry':geos,'protected_states':states,'protected_poses':poses,'protected_rest_matrices':rests,
 'coverage':spec['coverage'],'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2))
assert sha(R/spec['source'])==spec['source_sha256'];print('## saddle fit saved',regions,report,flush=True)
