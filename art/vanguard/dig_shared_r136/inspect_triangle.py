import bpy,sys,json,importlib.util
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
p=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-sword-attentive-r121/vanguard_sword_attentive_r121.blend')
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1)
spec=importlib.util.spec_from_file_location('_r136_shield',R/'art/cataphract/shields/load.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old=bpy.data.objects['Vanguard_Kite_Shield'];obs=m.append_variant('long_kite/chevrons_white',old);m.tint_variant(obs,None)
def info(o):
 return {'name':o.name,'world':[list(r) for r in o.matrix_world], 'basis':[list(r) for r in o.matrix_basis], 'local_bounds':[[min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)] for i in range(3)] if o.type=='MESH' else None, 'area_normals':{str(k):list(sum((p.normal*p.area for p in o.data.polygons if p.material_index==k),Vector()).normalized()) for k in range(len(o.data.materials))} if o.type=='MESH' else None,'materials':[(mat.name,dict(mat)) for mat in o.data.materials] if o.type=='MESH' else []}
bpy.context.view_layer.update();out={'original':info(old),'donor':{k:info(v) for k,v in obs.items()}}
(H/'out/triangle_inventory.json').write_text(json.dumps(out,indent=2,default=str)+'\n');print(json.dumps(out,default=str))
