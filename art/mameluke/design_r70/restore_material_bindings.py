"""Actual source binding RED/GREEN; never change shader values or motion."""
from pathlib import Path
import sys,json,hashlib
import bpy
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
import importlib.util
sp=importlib.util.spec_from_file_location('preserve',R/'art/cataphract/candidates/rear_trim_r7/common.py');c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());B=json.loads((H/'body_receipt.json').read_text());O=Path(B['scene']).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(I['recipient']['path'])==I['recipient']['sha256']
bpy.ops.wm.open_mainfile(filepath=I['recipient']['path'])
expected={o.name:[{'link':slot.link,'material':slot.material.name if slot.material else None} for slot in o.material_slots] for o in bpy.context.scene.objects if o.type in ['MESH','CURVE']}
assert sha(B['scene'])==B['sha256'];bpy.ops.wm.open_mainfile(filepath=B['scene'])
def bindings(ob):return [{'link':slot.link,'material':slot.material.name if slot.material else None} for slot in ob.material_slots]
red={n:{'expected':slots,'actual':bindings(bpy.data.objects[n])} for n,slots in expected.items() if bindings(bpy.data.objects[n])!=slots}
assert red,'Expected source object-binding regression to reproduce'
assert set(red)<=set(B['allowed_mesh_changes']),list(red)
def motion_signature():
    return c.digest({a.name:[[fc.data_path,fc.array_index,[[list(k.co),k.interpolation] for k in fc.keyframe_points]] for fc in a.fcurves] for a in bpy.data.actions})
motion_before=motion_signature()
mesh_before={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
shader_before={m.name:c.material_hash(m) for m in bpy.data.materials}
for n,slots in expected.items():
    ob=bpy.data.objects[n];assert len(ob.material_slots)==len(slots),n
    for slot,want in zip(ob.material_slots,slots):slot.link=want['link'];slot.material=bpy.data.materials[want['material']] if want['material'] else None
patch=bpy.data.objects[B['underlap']['derived_falling_mesh']]
for slot,want in zip(patch.material_slots,expected[B['underlap']['original_mesh_unchanged']]):slot.link=want['link'];slot.material=bpy.data.materials[want['material']] if want['material'] else None
assert all(bindings(bpy.data.objects[n])==slots for n,slots in expected.items())
(H/'body_receipt_rejected_gray_materials.json').write_text(json.dumps(B,indent=2),encoding='utf-8')
out=O/'Mameluke_R70_Ordinary_Death_Body_Current_Materials_DRAFT.blend'
bpy.context.scene.frame_set(1);bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
assert all(bindings(bpy.data.objects[n])==slots for n,slots in expected.items())
assert motion_signature()==motion_before
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh_before.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in shader_before.items())
B['scene']=str(out);B['sha256']=sha(out);B['material_bindings']=expected
B['underlap']['original_material_bindings_retained']=True
(H/'body_receipt.json').write_text(json.dumps(B,indent=2),encoding='utf-8')
(H/'material_binding_regression.json').write_text(json.dumps({'failed_source_scene':str(O/'Mameluke_R70_Ordinary_Death_Body_DRAFT.blend'),
    'red_binding_mismatches':red,'corrected_scene_sha256':B['sha256'],'green_original_bindings_equal':True,
    'actual_saved_reopened_motion_curves_unchanged':True,'all_meshes_unchanged_from_geometry_checked_body':True,'shader_values_unchanged':True,
    'scope':'Restore actual object-level material link/assignment; no shader, geometry, pose, timing or team-color changes','installed':False},indent=2),encoding='utf-8')
print('## original shader-binding RED',list(red),'GREEN restored exact original assignments',flush=True)
checked=json.loads((H/'body_saved_checks_gray_geometry.json').read_text());assert not checked['failed_samples']
checked['material_only_corrected_scene_sha256']=B['sha256'];checked['motion_curves_and_meshes_identical_after_actual_reopen']=True
checked['original_material_object_bindings_verified']=True
checked['correction_scope']='Original geometry-check scene hash preserved; corrected scene carries identical curves/meshes/guards, exact source shader bindings restored. Dense checks not redundantly rerun.'
(H/'body_saved_checks.json').write_text(json.dumps(checked,indent=2),encoding='utf-8')
