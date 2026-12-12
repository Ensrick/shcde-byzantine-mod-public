"""Fresh saved-scene preservation check for the upright rack prop."""
from pathlib import Path
import bpy,json,hashlib,struct,math
HERE=Path(__file__).resolve().parent
receipt=json.loads((HERE/'rack_r1_render_receipt.json').read_text())
assert hashlib.sha256(Path(receipt['source']).read_bytes()).hexdigest()==receipt['source_sha256']
protected=json.loads((HERE/'carry_r3_receipt.json').read_text())['protected_mesh_uv_digests']
bpy.ops.wm.open_mainfile(filepath=str(HERE/'local_blends/medium_rack_r1.blend'))
parts=[]
for name,expected in protected.items():
    obj=bpy.data.objects[name];h=hashlib.sha256()
    for v in obj.data.vertices:h.update(struct.pack('<3f',*v.co))
    for face in obj.data.polygons:h.update(struct.pack('<'+'I'*len(face.vertices),*face.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:h.update(struct.pack('<2f',*uv.uv))
    assert h.hexdigest()==expected
    assert abs(obj.parent.scale.y-.7)<1e-6
    for material in obj.data.materials:
        assert abs(material.node_tree.nodes['Math'].inputs[1].default_value-.68)<1e-6
        assert abs(material.node_tree.nodes['Mix'].inputs[3].default_value-.34)<1e-6
        assert material.node_tree.nodes['Steel reflectance 1.50'].inputs[2].default_value[0]==1.5
    parts.append({'name':name,'vertices':len(obj.data.vertices),'faces':len(obj.data.polygons),'mesh_uv_hash_unchanged':True})
root=bpy.data.objects['Medium_Armour_Carry_Root']
assert abs(root.rotation_euler.x)<1e-6 and abs(root.rotation_euler.y)<1e-6
assert abs(root.rotation_euler.z-math.pi/4)<1e-6
result={'saved_scene_reload':True,'approved_source_file_unchanged':True,'parts':parts,
        'root_rotation_degrees':[0,0,45],'shader_values_unchanged':True,
        'coverage':'Upright lamellar source only; 2D rack fit reviewed separately, no gameplay check'}
(HERE/'rack_r1_saved_scene_check.json').write_text(json.dumps(result,indent=2))
print('Rack saved scene verified: 3 meshes, 994 vertices, UVs and approved steel shader unchanged.')
