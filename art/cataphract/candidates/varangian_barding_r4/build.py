"""Pattern-only horse armor candidate, preserving the current complete rider."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/varangian_barding_r4'
sys.path.insert(0,str(HERE));import pattern
spec=json.loads((HERE/'contract.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=R/spec['source'];original=R/spec['original_model'];assert sha(source)==spec['source_sha256'];assert sha(original)==spec['original_model_sha256']
receipt=json.loads((HERE/'texture_receipt.json').read_text())
for x in list(receipt['sources'].values())+list(receipt['tiles'].values()):assert sha(R/x['path'])==x['sha256']
meshes={o.name:pattern.geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
transforms={o.name:{'basis':list(map(list,o.matrix_basis)),'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'parent_inverse':list(map(list,o.matrix_parent_inverse)),
 'hide_render':o.hide_render,'modifiers':[(m.name,m.type,m.show_render,m.show_viewport) for m in o.modifiers]} for o in bpy.context.scene.objects}
poses={o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
rests={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
materials={o.name:[{'link':s.link,'material':s.material.name if s.material else None} for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
cal=pattern.calibrate(original,spec['crop_pixels_top_left']);print('## plate calibration',json.dumps(cal),flush=True)
shaders={};mappings={}
for name,(rows,cols,reverse) in spec['targets'].items():
 ob=bpy.data.objects[name];assert not ob.hide_render and len(ob.data.polygons)>500
 mappings[name]=pattern.original_uv_mapping(ob,rows,cols,reverse,cal)
 mat,shaders[name]=pattern.steel_shader(HERE/'textures',mappings[name],['_body','_neck','_head'][list(spec['targets']).index(name)])
 for slot in ob.material_slots:
  slot.link='OBJECT';slot.material=mat
 ob['lamellar_pattern_r4']='Original UVs; shader-only pattern mapping'
for n,h in meshes.items():assert pattern.geometry(bpy.data.objects[n])==h,n
assert sha(source)==spec['source_sha256'] and sha(original)==spec['original_model_sha256']
file=OUT/'_work/cataphract_varangian_horse_lamellar_r4.blend';file.parent.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
record={'contract':spec,'scene':str(file.relative_to(R)),'sha256':sha(file),'calibration':cal,'shaders':shaders,'mappings':mappings,
 'protected_meshes':meshes,'protected_poses':poses,'protected_rest_matrices':rests,'protected_transforms':transforms,'original_materials':materials,
 'texture_receipt':receipt,'coverage':spec['coverage'],'author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2))
print('## saved pattern candidate',file,flush=True)
