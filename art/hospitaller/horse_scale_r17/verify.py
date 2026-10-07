"""Fresh-open preservation and coherent mount scale, independent of build receipt."""
import hashlib
import itertools
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'mounted_posture_r14'))
sys.path.insert(1, str(here.parent / 'cosmetics_r12'))
import fit
import selection

source, candidate, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:3])
assert not out.exists()
cfg = json.loads((here / 'settings.json').read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
digest = lambda v: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()


def value(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    try:
        return list(v)
    except TypeError:
        return v.name if hasattr(v, 'name') else str(v)


def network(socket, seen=None):
    seen = set() if seen is None else seen
    if not socket.is_linked:
        return value(getattr(socket, 'default_value', None))
    link = socket.links[0]
    node = link.from_node
    if node.name in seen:
        return node.name
    props = {p: value(getattr(node, p)) for p in
             ('operation', 'blend_type', 'use_clamp', 'uv_map', 'attribute_name') if hasattr(node, p)}
    if node.type == 'TEX_IMAGE':
        props['image'] = node.image.name
    return [node.name, node.type, link.from_socket.name, props,
            [network(s, seen | {node.name}) for s in node.inputs]]


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    for obj in scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
    selection.select(scene, 'hospitaller', 'white_on_team', 'heater', 'gold', True)
    fit.update()
    raw, posed, basis, parents, rests = {}, {}, {}, {}, {}
    evaluated = {}
    worlds={obj.name:np.array(obj.matrix_world) for obj in scene.objects}
    for obj in scene.objects:
        basis[obj.name] = np.array(obj.matrix_basis)
        parents[obj.name] = (obj.parent.name if obj.parent else None, obj.parent_type, obj.parent_bone)
        if obj.type == 'ARMATURE':
            posed[obj.name] = {b.name: np.array(b.matrix_basis) for b in obj.pose.bones}
            rests[obj.name] = {b.name: np.array(b.matrix_local) for b in obj.data.bones}
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        data = dict(co=[list(v.co) for v in mesh.vertices], groups=[g.name for g in obj.vertex_groups],
                    weights=[[(g.group, g.weight) for g in v.groups] for v in mesh.vertices],
                    faces=[(list(p.vertices), p.material_index, p.use_smooth) for p in mesh.polygons],
                    uv={l.name: [list(v.uv) for v in l.data] for l in mesh.uv_layers},
                    colors={l.name: [list(v.color) for v in l.data] for l in mesh.color_attributes},
                    slots=[m.name if m else None for m in mesh.materials])
        raw[obj.name] = digest(data)
        if obj.name in cfg['mount_objects'] or obj.name in protected:
            points, faces = fit.evaluated(obj)
            evaluated[obj.name] = np.array(points)
    body=bpy.data.objects[json.loads(scene['r12_bank'])['copies']['Hospitaller R11 | rider body']]
    body_points, body_faces, body_ids=fit.body_regions(body)
    cloth=sorted(body_ids['outer_skirt']|body_ids['mail_skirt'])
    materials = {}
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        outputs = [n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL']
        materials[mat.name] = digest([[network(s) for s in n.inputs] for n in outputs])
    images = {im.name: [hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in im.packed_files]
              for im in bpy.data.images if im.packed_files}
    properties = {p: scene[p] for p in ('r12_bank', 'r16_cleanup', 'r16_rollback_bank', 'r14_straps')}
    return dict(raw=raw, posed=posed, basis=basis, parents=parents, rests=rests,
                evaluated=evaluated, worlds=worlds,materials=materials, images=images, properties=properties,
                cloth_points=np.array([body_points[i] for i in cloth]),cloth_ids=cloth,
                root=np.array(bpy.data.objects[cfg['rider_root']].matrix_world))


protected = ['Mounted lance shaft', 'Mounted lance steel leaf', 'R12 | swallowtail pennon',
             'R14 | enlarged forearm-supported heater', 'R14 | fitted shoulder mantle',
             'R14 | fitted back cape', 'R13 helmet | full stem and eye rims']
assert sha(source) == cfg['source_sha256']
before = capture(source)
after = capture(candidate)
for field in ('raw', 'parents', 'materials', 'images', 'properties'):
    assert before[field] == after[field], field
assert before['posed'].keys() == after['posed'].keys()
allowed = {'mixamorig:' + side + part for side in ('Left', 'Right') for part in ('UpLeg', 'Leg', 'Foot')}
changed = []
for rig, bones in before['posed'].items():
    assert bones.keys() == after['posed'][rig].keys()
    for name, original in bones.items():
        assert np.array_equal(before['rests'][rig][name], after['rests'][rig][name]), (rig, name, 'rest')
        altered = after['posed'][rig][name]
        if not np.array_equal(original, altered):
            assert rig == 'Templar' and name in allowed, (rig, name)
            changed.append(name)
        # Rigid pose bases: no translation, scale or limb-length workaround.
        assert np.allclose(original[:3, 3], altered[:3, 3], atol=1e-7)
        assert np.allclose(np.linalg.norm(original[:3, :3], axis=0),
                           np.linalg.norm(altered[:3, :3], axis=0), atol=1e-6)
scene = bpy.context.scene
receipt = json.loads(scene['r17_scale'])
exceptional = set(receipt['mount_roots']) | {cfg['rider_root']} | set(receipt['unparented_rider'])
for name, matrix in before['basis'].items():
    if name not in exceptional:
        assert np.array_equal(matrix, after['basis'][name]), name
pivot = Vector(receipt['pivot'])
scale = Matrix.Translation(pivot) @ Matrix.Scale(cfg['horse_uniform_scale'], 4) @ Matrix.Translation(-pivot)
translation = Vector(receipt['rider_translation'])
transport = Matrix.Translation(translation)
assert np.allclose(np.array(transport) @ before['root'], after['root'], atol=1e-6)
assert np.allclose(np.linalg.norm(before['root'][:3, :3], axis=0),
                   np.linalg.norm(after['root'][:3, :3], axis=0), atol=1e-7)
assert before['cloth_ids']==after['cloth_ids']
cloth_delta=after['cloth_points']-(before['cloth_points']+np.array(translation))
cloth_width_error=float(abs(cloth_delta[:,0]).max())
assert cloth_width_error<2e-5,cloth_width_error
assert float(cloth_delta[:,1].max())<2e-5
assert float(cloth_delta[:,1].min())>=-.10002
assert float(cloth_delta[:,2].min())>-2e-5
assert float(cloth_delta[:,2].max())<=.16002
body=bpy.data.objects[json.loads(scene['r12_bank'])['copies']['Hospitaller R11 | rider body']]
keys=body.data.shape_keys.key_blocks
assert [k.name for k in keys]==['Basis','R17 | preserve approved seated cloth']
cloth_ids=set(after['cloth_ids'])
for i,vertex in enumerate(body.data.vertices):
    assert vertex.co==keys['Basis'].data[i].co
    if i not in cloth_ids:
        assert vertex.co==keys[1].data[i].co
assert keys[1].value==1
mount_errors, prop_errors = {}, {}
for name in cfg['mount_objects']:
    assert np.allclose(np.array(scale)@before['worlds'][name],after['worlds'][name],atol=2e-5),(name,'world')
    if name not in before['evaluated']:
        continue
    points = before['evaluated'][name]
    expected = np.array([scale @ Vector(p) for p in points])
    error = float(np.linalg.norm(expected - after['evaluated'][name], axis=1).max())
    mount_errors[name] = error
    assert error < 2e-5, (name, error)
for name in protected:
    expected = before['evaluated'][name] + np.array(translation)
    error = float(np.linalg.norm(expected - after['evaluated'][name], axis=1).max())
    prop_errors[name] = error
    assert error < 2e-5, (name, error)
bank = json.loads(scene['r12_bank'])
count = 0
for args in itertools.product(('hospitaller', 'templar', 'jerusalem'),
                              ('white_on_team', 'team_on_white', 'quartered'), bank['shields'],
                              ('steel', 'gold'), (False, True)):
    selection.select(scene, *args)
    for obj, slots in bank['patterns'][args[0] + '/' + args[1]].items():
        for index, material in slots.items():
            assert bpy.data.objects[obj].data.materials[int(index)].name == material
    for strap in json.loads(scene['r14_straps']):
        assert bpy.data.objects[strap].hide_render == (args[2] != 'heater')
    count += 1
selection.select(scene, 'hospitaller', 'white_on_team', 'heater', 'gold', True)
report = dict(state='PROPOSED', source_sha256=sha(source), candidate_sha256=sha(candidate),
              raw_meshes_uv_weights_faces_colors_material_slots_exact=len(before['raw']),
              protected_upper_pose_rest_and_pose_scales_exact=True, changed_pose_bones=changed,
              unrelated_object_local_matrices_exact=True, rider_scale_unchanged=True,
              materials_networks_exact=len(before['materials']), packed_images_exact=len(before['images']),
              cosmetic_and_cleanup_banks_exact=True, appearance_combinations=count,
              mount_uniform_scale=cfg['horse_uniform_scale'], mount_affine_errors_m=mount_errors,
              reversible_static_cloth_key=True,protected_cloth_width_error_m=cloth_width_error,
              cloth_maximum_local_depth_move_m=float(abs(cloth_delta[:,1]).max()),
              cloth_maximum_side_hem_lift_m=float(cloth_delta[:,2].max()),
              held_props_upper_garments_translation_errors_m=prop_errors,
              scope='One reopened static pose; not joint physiology, drape quality, gait or in-game acceptance.')
out.write_text(json.dumps(report, indent=2))
print(json.dumps(report), flush=True)
