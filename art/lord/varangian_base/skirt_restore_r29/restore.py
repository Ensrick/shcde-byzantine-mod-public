"""Restore exact pre-R28 skirt geometry and skin; preserve the separate carry."""
import bpy,sys,json,hashlib
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
failed=Path(bpy.data.filepath);assert sha(failed)=='35b0a6e40f7654421dc0a25f0ce8a64c43057545aae4b40c2905287f6e3d09cc'
original=Path('C:/CodexArtBackups/lord-varangian/carry_waist_r27/candidate_v7/Lord_R27_Carry_Waist.blend');assert sha(original)=='953f1d25c9faa6f2d8ac28a27b715d6ecf61f523de43147990416539aff729ee'
name='Lord_R12_Articulated_Lamellar_Skirt'
def state(o):
 return dict(co=[list(v.co) for v in o.data.vertices],faces=[list(p.vertices) for p in o.data.polygons],uv=[[list(x.uv) for x in u.data] for u in o.data.uv_layers],weights=[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices],groups=[g.name for g in o.vertex_groups],materials=[m.name for m in o.data.materials])
bpy.ops.wm.open_mainfile(filepath=str(original));saved=state(bpy.data.objects[name])
bpy.ops.wm.open_mainfile(filepath=str(failed));o=bpy.data.objects[name];before=state(o)
assert before['faces']==saved['faces'] and before['uv']==saved['uv'] and before['materials']==saved['materials'] and before['groups']==saved['groups']
o.data=o.data.copy()
for v,p,w in zip(o.data.vertices,saved['co'],saved['weights']):
 v.co=p
 for g in o.vertex_groups:g.remove([v.index])
 for n,x in w.items():o.vertex_groups[n].add([v.index],x,'REPLACE')
o.data.update();bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
assert state(o)==saved,'Exact original skirt restoration failed'
candidate=out/'Lord_R29_Restored_Skirt.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'restore.json').write_text(json.dumps(dict(status='ORIGINAL SKIRT RESTORED; COLLISION REPAIR NOT CLAIMED',candidate=str(candidate),candidate_sha256=sha(candidate),failed_source=str(failed),failed_source_sha256=sha(failed),original_skirt_source=str(original),original_skirt_source_sha256=sha(original),vertices=len(saved['co']),exact_original_skirt_geometry_uv_topology_skin_materials=True,original_skirt_state_sha256=hashlib.sha256(json.dumps(saved,sort_keys=True).encode()).hexdigest(),scope='Only skirt raw coordinates and source skin restored. No scale/inset/lumbar blending/thigh cap. Separate tucked arm fit and all other model parts left unchanged. Existing original skirt/waist clipping remains open.'),indent=2))
print('## R29 exact original skirt restored',len(saved['co']),flush=True)
