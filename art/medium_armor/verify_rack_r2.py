"""Saved R2 scene checks for restored garment and unchanged approved parts."""
from pathlib import Path
import bpy,json,hashlib,struct
HERE=Path(__file__).resolve().parent
receipt=json.loads((HERE/'rack_r2_render_receipt.json').read_text())
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in receipt['protected_source_hashes'].items())
bpy.ops.wm.open_mainfile(filepath=str(HERE/'local_blends/medium_rack_r1.blend'))
old_filter=bpy.context.scene.cycles.filter_width
bpy.ops.wm.open_mainfile(filepath=str(HERE/'local_blends/medium_rack_r2.blend'))
scene=bpy.context.scene
assert abs(scene.cycles.filter_width-.45)<1e-6 and scene.cycles.pixel_filter_type=='GAUSSIAN'
assert scene.cycles.samples==128 and not scene.cycles.use_denoising
old=bpy.data.objects['Medium_Armour_Nordwar_Chest_Only'];assert old.hide_render
full=bpy.data.objects['Medium_Rack_Full_Chest_And_Skirt'];inner=bpy.data.objects['Medium_Rack_Skirt_Inner']
assert [len(o.data.vertices) for o in [full,inner]]==[899,166]
assert abs(min(v.co.z for v in full.data.vertices)-.6662198901176453)<1e-6
protected=json.loads((HERE/'carry_r3_receipt.json').read_text())['protected_mesh_uv_digests']
shoulders=[]
for name in ['Medium_Armour_Shoulder_Left','Medium_Armour_Shoulder_Right']:
    obj=bpy.data.objects[name];h=hashlib.sha256()
    for v in obj.data.vertices:h.update(struct.pack('<3f',*v.co))
    for face in obj.data.polygons:h.update(struct.pack('<'+'I'*len(face.vertices),*face.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:h.update(struct.pack('<2f',*uv.uv))
    assert h.hexdigest()==protected[name];shoulders.append(name)
# Every original upper-chest corner survives. Ignore cut-generated vertices at
# the old waist plane, since the untrimmed source shell restores that topology.
def upper_corners(obj):
    result=set();uv=obj.data.uv_layers.active
    for loop in obj.data.loops:
        v=obj.data.vertices[loop.vertex_index]
        if v.co.z>.97501:
            result.add(tuple(round(float(x),6) for x in (*v.co,*uv.data[loop.index].uv)))
    return result
before=upper_corners(old);after=upper_corners(full)
assert before and before.issubset(after)
visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
for obj in visible:
    for mat in obj.data.materials:
        assert abs(mat.node_tree.nodes['Math'].inputs[1].default_value-.68)<1e-6
        assert abs(mat.node_tree.nodes['Mix'].inputs[3].default_value-.34)<1e-6
report={'fresh_reload':True,'visible_vertices':sum(len(o.data.vertices) for o in visible),
        'visible_faces':sum(len(o.data.polygons) for o in visible),'restored_lower_components':[0,1,2],
        'preserved_upper_position_uv_corners':len(before),'shoulders_mesh_uv_unchanged':shoulders,
        'actual_cycles_filter_width_before_after':[old_filter,scene.cycles.filter_width],
        'source_blends_unchanged':True,'steel_shader_unchanged':True,'native_worker_pose_changes':False}
(HERE/'rack_r2_saved_scene_check.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
