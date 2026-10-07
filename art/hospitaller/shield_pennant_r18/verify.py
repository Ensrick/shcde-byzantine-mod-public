"""Fresh-file preservation and equipped board checks, independent of build totals."""
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from common import DEFAULT, SHIELDS, SOURCE_SHA, select, sha
import fit

source, candidate, out = map(Path, sys.argv[sys.argv.index('--')+1:][:3])
assert sha(source) == SOURCE_SHA and not out.exists()
digest = lambda value:hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def scalar(value):
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    try:
        return list(value)
    except TypeError:
        return value.name if hasattr(value, 'name') else str(value)


def network(socket, seen=None):
    seen = set() if seen is None else seen
    if not socket.is_linked:
        return scalar(getattr(socket, 'default_value', None))
    link = socket.links[0]
    node = link.from_node
    if node.name in seen:
        return node.name
    properties = {p:scalar(getattr(node,p)) for p in ('operation','blend_type','uv_map','attribute_name','use_clamp') if hasattr(node,p)}
    if node.type == 'TEX_IMAGE':
        properties['image'] = node.image.name if node.image else None
    return [node.name,node.type,link.from_socket.name,properties,[network(s,seen|{node.name}) for s in node.inputs]]


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for obj in bpy.context.scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
    fit.update()
    result = dict(meshes={}, matrices={}, rigs={}, materials={}, images={}, evaluated={})
    for obj in bpy.context.scene.objects:
        result['matrices'][obj.name] = dict(basis=[list(r) for r in obj.matrix_basis],
            parent=obj.parent.name if obj.parent else None, type=obj.parent_type, bone=obj.parent_bone)
        if obj.type == 'ARMATURE':
            result['rigs'][obj.name] = digest({b.name:dict(pose=[list(r) for r in b.matrix_basis],
                rest=[list(r) for r in b.bone.matrix_local]) for b in obj.pose.bones})
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        result['meshes'][obj.name] = digest(dict(co=[list(v.co) for v in mesh.vertices],
            groups=[g.name for g in obj.vertex_groups], weights=[[(g.group,g.weight) for g in v.groups] for v in mesh.vertices],
            faces=[(list(p.vertices),p.material_index,p.use_smooth) for p in mesh.polygons],
            uvs={l.name:[list(d.uv) for d in l.data] for l in mesh.uv_layers},
            colors={l.name:[list(d.color) for d in l.data] for l in mesh.color_attributes},
            keys={k.name:dict(value=k.value,co=[list(p.co) for p in k.data]) for k in mesh.shape_keys.key_blocks} if mesh.shape_keys else {}))
        if obj.name in ('Kenchoo_Body_CC0_Gaits_PROOF','R15 | close seated tabard and mail',
            'R14 | fitted shoulder mantle','R14 | fitted back cape','Mounted lance shaft','Mounted lance steel leaf'):
            result['evaluated'][obj.name] = np.array(fit.evaluated(obj)[0])
    for mat in bpy.data.materials:
        if mat.use_nodes:
            result['materials'][mat.name] = digest([[network(s) for s in n.inputs] for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'])
    for image in bpy.data.images:
        if image.packed_files:
            result['images'][image.name] = [hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in image.packed_files]
    result['r17_scale'] = bpy.context.scene['r17_scale']
    return result


before = capture(source)
after = capture(candidate)
for field in ('meshes','matrices','rigs','materials','images'):
    for name, value in before[field].items():
        assert name in after[field] and value == after[field][name], (field,name)
assert before['r17_scale'] == after['r17_scale']
errors = {}
for name, points in before['evaluated'].items():
    error = float(np.linalg.norm(points-after['evaluated'][name],axis=1).max())
    assert error < 2e-6, (name,error)
    errors[name] = error
scene = bpy.context.scene
bank = json.loads(scene['r12_bank'])
extra = json.loads(scene['r18_bank'])
body = bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
bp, bf, regions = fit.body_regions(body)
assert len(regions['Left_hand']) == 134
report = dict(state='PROPOSED', source_sha256=sha(source), candidate_sha256=sha(candidate),
    preserved={k:len(before[k]) for k in ('meshes','matrices','rigs','materials','images')},
    preserved_r17_scale=True, evaluated_errors_m=errors, shields={})
obstacles = [body, bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']],
    bpy.data.objects[bank['copies']['Hospitaller R11 | back cape']],
    bpy.data.objects['Mounted lance shaft'], bpy.data.objects['Mounted lance steel leaf']]
mount_names = json.loads((Path(__file__).resolve().parent.parent/'horse_scale_r17/settings.json').read_text())['mount_objects']
mount_objects = [bpy.data.objects[n] for n in mount_names if bpy.data.objects[n].type == 'MESH']
for shape in SHIELDS:
    select(scene, dict(DEFAULT, shield=shape))
    board = bpy.data.objects[bank['shields'][shape]]
    points, faces = fit.evaluated(board)
    normal = -board.matrix_world.to_3x3().col[1].normalized()
    tree = fit.tree(points, faces)
    hits = [tree.ray_cast(bp[i],normal,1)[0] for i in regions['Left_hand']]
    assert all(p is not None for p in hits)
    counts = {obj.name:len(fit.crossings(points,faces,*fit.evaluated(obj))) for obj in obstacles}
    assert not any(counts.values()), (shape,counts)
    hand_faces = bf['Left_hand']
    counts['actual_hand'] = len(fit.crossings(points,faces,bp,hand_faces))
    assert counts['actual_hand'] == 0
    mount_counts = {obj.name:len(fit.crossings(points,faces,*fit.evaluated(obj))) for obj in mount_objects}
    assert not any(mount_counts.values()), (shape,'board/mount',mount_counts)
    assert normal.z > .17
    paint_slot = bank['shield_paint_slots'][shape]
    painted = [p for p in board.data.polygons if p.material_index == paint_slot]
    wooden = [p for p in board.data.polygons if p.material_index != paint_slot]
    assert painted and wooden
    front_depth = sum(p.center.y*p.area for p in painted)/sum(p.area for p in painted)
    rear_depth = sum(p.center.y*p.area for p in wooden)/sum(p.area for p in wooden)
    # The generated heater has inherited reversed face winding. Compare actual
    # surface positions along its front-depth axis, rather than trusting normals.
    assert front_depth < rear_depth-.005, (shape,'paint is not on outward front',front_depth,rear_depth)
    report['shields'][shape] = dict(crossings=counts, projected_hand_vertices=len(hits),
        all_hand_rays_hit=True, upward_normal_z=normal.z, board_vertices=len(points),
        straps=len(extra['straps'][shape]), lowest_world_z=min(p.z for p in points),
        paint_outward=True,paint_slot=paint_slot,front_depth=front_depth,rear_depth=rear_depth,
        reversed_paint_fixture_rejected=not (rear_depth < front_depth-.005),mount_crossings=mount_counts)
    assert min(p.z for p in points) > .005
    if shape == 'cataphract_kite_no_boss':
        assert len(board.data.vertices) == 360 and all(p.material_index != 1 for p in board.data.polygons)
report['coat_bank'] = extra['coats']
assert len(extra['coats']) == 6 and len(extra['black_materials']) > 0
report['scope'] = 'Static boards, unchanged protected rider/mount surfaces; no new full-mount contact or motion clearance'
out.write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
