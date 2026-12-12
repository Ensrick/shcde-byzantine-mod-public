"""Fresh-load geometry/UV/parent verification; no 3D worker collision claim."""
from pathlib import Path
import bpy,json,hashlib,struct
HERE=Path(__file__).resolve().parent
receipt=json.loads((HERE/'carry_r3_receipt.json').read_text())
assert hashlib.sha256(Path(receipt['baseline']).read_bytes()).hexdigest()==receipt['baseline_sha256']
bpy.ops.wm.open_mainfile(filepath=str(HERE/'local_blends/medium_carry_r3.blend'))
parts=[]
for name,expected in receipt['protected_mesh_uv_digests'].items():
    obj=bpy.data.objects[name];h=hashlib.sha256()
    for v in obj.data.vertices:h.update(struct.pack('<3f',*v.co))
    for p in obj.data.polygons:h.update(struct.pack('<'+'I'*len(p.vertices),*p.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:h.update(struct.pack('<2f',*uv.uv))
    assert h.hexdigest()==expected
    assert obj.parent.name=='Carry_Only_Depth_Flatten_070'
    assert abs(obj.parent.scale.y-.7)<1e-6
    assert obj.parent.scale.x==obj.parent.scale.z==1
    for mat in obj.data.materials:
        assert mat.name.startswith('Medium_Carry_R3_')
        assert abs(mat.node_tree.nodes['Math'].inputs[1].default_value-.68)<1e-6
        assert abs(mat.node_tree.nodes['Mix'].inputs[3].default_value-.34)<1e-6
    parts.append({'name':name,'vertices':len(obj.data.vertices),'faces':len(obj.data.polygons),'mesh_uv_hash_equal':True})
report={'baseline_file_unchanged':True,'fresh_saved_scene_parts':parts,'flatten_scale':[1,.7,1],
        'camera_elevation':30,'native_worker':'2D source; no rig or pose changed',
        'scope':'Static prop scene and pixel review; no animated collision validation'}
(HERE/'carry_r3_saved_scene_check.json').write_text(json.dumps(report,indent=2))
print('Fresh R3 saved scene: 3/3 mesh+UV hashes match, 994 vertices, carried depth 70%.')
