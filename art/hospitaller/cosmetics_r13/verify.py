"""Fresh-open preservation and actual rim/attachment/selection checks."""
import hashlib
import itertools
import json
from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'cosmetics_r12'))
import appearance
import gear

source, candidate, report = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:3]]
assert not report.exists()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def evaluated(obj):
    e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = e.to_mesh()
    mesh.calc_loop_triangles()
    points = np.array([list(e.matrix_world @ v.co) for v in mesh.vertices])
    faces = [list(t.vertices) for t in mesh.loop_triangles]
    e.to_mesh_clear()
    return points, faces


def geometry(obj):
    return dict(vertices=[list(v.co) for v in obj.data.vertices],
                weights=[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices],
                groups=[g.name for g in obj.vertex_groups],
                faces=[(list(p.vertices),p.material_index,p.use_smooth) for p in obj.data.polygons],
                uv={l.name:[list(v.uv) for v in l.data] for l in obj.data.uv_layers},
                colors={l.name:[list(v.color) for v in l.data] for l in obj.data.color_attributes})


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for obj in bpy.context.scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
    bpy.context.view_layer.update()
    meshes, rigs = {}, {}
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            meshes[obj.name] = dict(hash=hashlib.sha256(json.dumps(geometry(obj)).encode()).hexdigest(),
                                    matrix=np.array(obj.matrix_world), evaluated=evaluated(obj),
                                    materials=[m.name if m else None for m in obj.data.materials])
        elif obj.type == 'ARMATURE':
            rigs[obj.name] = {b.name: (np.array(b.matrix),np.array(b.bone.matrix_local),np.array(b.scale))
                              for b in obj.pose.bones}
    return meshes, rigs


old, rigs = capture(source)
new, current_rigs = capture(candidate)
assert all(new[name]['hash'] == data['hash'] for name,data in old.items())
matrix_delta = max(float(abs(data['matrix']-new[name]['matrix']).max()) for name,data in old.items())
evaluated_delta = 0
for name,data in old.items():
    p,f = data['evaluated']
    q,g = new[name]['evaluated']
    assert f == g and p.shape == q.shape
    evaluated_delta = max(evaluated_delta,float(abs(p-q).max()))
rig_delta = max(float(abs(a-b).max()) for name,bones in rigs.items() for bone,values in bones.items()
                for a,b in zip(values,current_rigs[name][bone]))
assert matrix_delta == evaluated_delta == rig_delta == 0
scene = bpy.context.scene
bank = json.loads(scene['r12_bank'])
receipt = json.loads((candidate.parent/'build_receipt.json').read_text())
changed_materials = {name:(data['materials'],new[name]['materials']) for name,data in old.items()
                     if data['materials'] != new[name]['materials']}
assert set(changed_materials) <= set(bank['clasps'])
helmet = bpy.data.objects[bank['helmet']]
original = bpy.data.objects[receipt['source_helmet']]
p,f = evaluated(original)
q,g = evaluated(helmet)
assert f == g and p.shape == q.shape and float(abs(p-q).max()) == 0
assert len(helmet.data.vertices) == 216 and len(helmet.data.polygons) == 197
assert not any(im.source == 'FILE' and not im.packed_file for im in bpy.data.images)

trim = receipt['trim']
image = bpy.data.images[trim['mask_image']]
pixels = np.array(image.pixels[:]).reshape(trim['mask_size'],trim['mask_size'],4)
lo,hi = np.array(trim['mask_local_bounds'])


def mask_value(x,z):
    uv = (np.array([x,z])-lo)/(hi-lo)
    col,row = np.clip((uv*trim['mask_size']).astype(int),0,trim['mask_size']-1)
    return float(pixels[row,col,0])


rim_samples = []
for a,b in trim['eye_rim_edges']:
    ca,cb = helmet.data.vertices[a].co,helmet.data.vertices[b].co
    for t in (0,.5,1):
        co = ca.lerp(cb,t)
        rim_samples.append(mask_value(co.x,co.z))
assert len(rim_samples) == 48 and min(rim_samples) == 1
assert mask_value(0,trim['stem_lower_local_z']) == 1
gate = helmet.data.color_attributes['R13 front and eye walls']
back_faces = [p for p in helmet.data.polygons if p.center.y >= -.15]
assert back_faces and all(gate.data[i].color[0] == 0 for p in back_faces for i in p.loop_indices)
steel = bpy.data.materials[bank['helmet_finish']['steel']]
gold = bpy.data.materials[bank['helmet_finish']['gold']]
assert gold.use_fake_user
steel_shader = next(n for n in steel.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
gold_shader = next(n for n in gold.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
maps = ('Metallic','Roughness','Normal','Specular IOR Level')
for name in maps:
    a,b = steel_shader.inputs[name],gold_shader.inputs[name]
    assert [(l.from_node.name,l.from_socket.name) for l in a.links] == [(l.from_node.name,l.from_socket.name) for l in b.links]
    if not a.is_linked:
        assert str(a.default_value) == str(b.default_value)

stud = bpy.data.objects[bank['ornaments'][0]]
tack = bpy.data.objects['Crusader R9 | quarter-turned stirrup irons']
components = gear.components(stud.data)
assert len(components) == 4 and all(len(ids) == 48 for ids in components)
stud_eval,_ = evaluated(stud)
tack_eval,_ = evaluated(tack)
distances = []
for ids,anchor in zip(components,receipt['round_fittings']['anchors']):
    source_vertex = tack.data.vertices[anchor['source_vertex']]
    expected_weights = [(g.group,g.weight) for g in source_vertex.groups]
    assert expected_weights and all([(g.group,g.weight) for g in stud.data.vertices[i].groups] == expected_weights for i in ids)
    center = stud_eval[ids].mean(0)
    distances.append(float(np.linalg.norm(center-tack_eval[anchor['source_vertex']])))
assert max(distances) < .0036, distances
assert [g.name for g in stud.vertex_groups] == [g.name for g in tack.vertex_groups]
assert next(m.object for m in stud.modifiers if m.type == 'ARMATURE') == next(m.object for m in tack.modifiers if m.type == 'ARMATURE')
combinations = list(itertools.product(('hospitaller','templar','jerusalem'),
                                    ('white_on_team','team_on_white','quartered'),
                                    bank['shields'],('steel','gold'),(False,True)))
for cross,pattern,shield,finish,fittings in combinations:
    appearance.select(scene,cross,pattern,shield,finish,fittings)
    assert all(bpy.data.objects[n].hide_render for n in receipt['removed_diamonds'])
    assert original.hide_render
    assert stud.hide_render == (not fittings)
    assert helmet.data.materials[0].name == bank['helmet_finish'][finish]
    assert [key for key,name in bank['shields'].items() if not bpy.data.objects[name].hide_render] == [shield]
    assert all(bpy.data.objects[n].data.materials[0].name == bank['fitting_finish'][finish] for n in bank['clasps'])
assert len(combinations) == 108
result = dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),
              source_meshes_exact=len(old),source_matrix_delta_m=matrix_delta,
              source_evaluated_delta_m=evaluated_delta,rig_delta=rig_delta,
              allowed_material_slot_changes=changed_materials,derived_helmet_geometry_delta_m=0,
              eye_rim_samples=len(rim_samples),minimum_rim_mask=min(rim_samples),base_stem_mask=1,
              ungilded_back_faces=len(back_faces),unchanged_metal_maps=list(maps),
              round_studs=4,stud_center_to_source_vertex_m=distances,stud_weight_binding_exact=True,
              choice_combinations_checked=len(combinations),removed_diamonds_always_hidden=True,
              unpacked_file_images=0,source_unchanged=sha(source)==receipt['source_sha256'],
              limits='Static preservation, mask and attachment checks; not motion, whole-body contact, final atlas or runtime acceptance')
assert result['source_unchanged']
report.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
