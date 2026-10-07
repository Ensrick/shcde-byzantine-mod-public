"""Fresh-open source preservation and independently evaluated enlarged boards."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'shield_pennant_r18'))
import bpy
from mathutils import Vector
from common import DEFAULT, SHIELDS, select, sha
import fit


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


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
    props = {p: scalar(getattr(node, p)) for p in ('operation', 'blend_type', 'uv_map', 'attribute_name', 'use_clamp') if hasattr(node, p)}
    if node.type == 'TEX_IMAGE':
        props['image'] = node.image.name if node.image else None
    return [node.name, node.type, link.from_socket.name, props, [network(s, seen | {node.name}) for s in node.inputs]]


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for obj in bpy.context.scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
    fit.update()
    result = dict(meshes={}, matrices={}, rigs={}, materials={}, images={})
    for obj in bpy.context.scene.objects:
        result['matrices'][obj.name] = dict(basis=[list(r) for r in obj.matrix_basis],
            parent=obj.parent.name if obj.parent else None, type=obj.parent_type, bone=obj.parent_bone)
        if obj.type == 'ARMATURE':
            result['rigs'][obj.name] = digest({b.name: dict(pose=[list(r) for r in b.matrix_basis],
                rest=[list(r) for r in b.bone.matrix_local]) for b in obj.pose.bones})
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        result['meshes'][obj.name] = digest(dict(co=[list(v.co) for v in mesh.vertices],
            groups=[g.name for g in obj.vertex_groups], weights=[[(g.group, g.weight) for g in v.groups] for v in mesh.vertices],
            faces=[(list(p.vertices), p.material_index, p.use_smooth) for p in mesh.polygons],
            uvs={layer.name: [list(v.uv) for v in layer.data] for layer in mesh.uv_layers},
            keys={k.name: dict(value=k.value, co=[list(p.co) for p in k.data]) for k in mesh.shape_keys.key_blocks} if mesh.shape_keys else {}))
    for mat in bpy.data.materials:
        if mat.use_nodes:
            result['materials'][mat.name] = digest([[network(s) for s in n.inputs] for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'])
    for image in bpy.data.images:
        if image.packed_files:
            result['images'][image.name] = [hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in image.packed_files]
    result['horse_scale'] = bpy.context.scene['r17_scale']
    return result


def verify(source, candidate, out):
    assert sha(source) == '29e9f57b2aeef2e9c1414e00f016f637d494b0e9e2de62f2e03d6bb0738755f1'
    assert not out.exists()
    before, after = capture(source), capture(candidate)
    for field in ('meshes', 'matrices', 'rigs', 'materials', 'images'):
        for name, value in before[field].items():
            assert value == after[field].get(name), (field, name)
    assert before['horse_scale'] == after['horse_scale']
    scene = bpy.context.scene
    bank, extra = json.loads(scene['r12_bank']), json.loads(scene['r18_bank'])
    recipe = json.loads(scene['r20_kite_scale'])
    body = bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
    bp, bf, regions = fit.body_regions(body)
    assert len(regions['Left_hand']) == 134
    obstacles = [body, bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']],
        bpy.data.objects[bank['copies']['Hospitaller R11 | back cape']],
        bpy.data.objects['Mounted lance shaft'], bpy.data.objects['Mounted lance steel leaf']]
    mount_names = json.loads((Path(__file__).resolve().parent.parent / 'horse_scale_r17/settings.json').read_text())['mount_objects']
    obstacles += [bpy.data.objects[n] for n in mount_names if bpy.data.objects[n].type == 'MESH']
    report = dict(state='PROPOSED', source_sha256=sha(source), candidate_sha256=sha(candidate),
        preserved={key: len(before[key]) for key in ('meshes', 'matrices', 'rigs', 'materials', 'images')}, shields={})
    for shape in SHIELDS:
        select(scene, dict(DEFAULT, shield=shape))
        board = bpy.data.objects[bank['shields'][shape]]
        points, faces = fit.evaluated(board)
        tree = fit.tree(points, faces)
        normal = -board.matrix_world.to_3x3().col[1].normalized()
        active_straps = set(extra['straps'][shape])
        visible = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render
                   and o != board and o.name not in active_straps]
        equipped = {o.name: o for o in obstacles + visible}
        hits = [tree.ray_cast(bp[i], normal, 1)[0] for i in regions['Left_hand']]
        assert all(p is not None for p in hits)
        assert all(tree.ray_cast(bp[i] + Vector((2, 0, 0)), normal, 1)[0] is None for i in regions['Left_hand'])
        counts = {o.name: len(fit.crossings(points, faces, *fit.evaluated(o))) for o in equipped.values()}
        counts['actual_hand'] = len(fit.crossings(points, faces, bp, bf['Left_hand']))
        assert not any(counts.values()), (shape, counts)
        assert min(p.z for p in points) > .005
        scale_error, grip_error, guide_error, return_error = 0, 0, 0, 0
        mounts = []
        if shape != 'heater':
            spec = recipe['shields'][shape]
            old = bpy.data.objects[spec['source_board']]
            anchor = Vector(spec['anchor_world'])
            old_points, _ = fit.evaluated(old)
            shift = normal * spec['outward_clearance_m']
            scale_error = max((p - (anchor + (q - anchor) * 1.15 + shift)).length for p, q in zip(points, old_points))
            assert scale_error < 2e-6, (shape, scale_error)
            old_uv = {l.name: [list(v.uv) for v in l.data] for l in old.data.uv_layers}
            assert old_uv == {l.name: [list(v.uv) for v in l.data] for l in board.data.uv_layers}
            # The scale test must reject a flattened or 5% sideways-expanded fixture.
            width = board.matrix_world.to_3x3().col[0].normalized()
            bad = [p + width * (p-anchor).dot(width) * .05 for p in points]
            assert max((p-q).length for p, q in zip(bad, points)) > .005
            old_parts = [bpy.data.objects[n] for n in spec['source_straps']]
            new_parts = [bpy.data.objects[n] for n in extra['straps'][shape]]
            source_grip, _ = fit.evaluated(old_parts[1])
            candidate_grip, _ = fit.evaluated(new_parts[1])
            grip_error = max((p-q).length for p, q in zip(source_grip, candidate_grip))
            assert grip_error < 1e-7
            source_strap, _ = fit.evaluated(old_parts[0])
            candidate_strap, _ = fit.evaluated(new_parts[0])
            guide_error = max((p-q).length for p, q in zip(source_strap[2:52], candidate_strap[2:52]))
            assert guide_error < 1e-7
            mounts += [(candidate_strap[0]+candidate_strap[1])/2, (candidate_strap[52]+candidate_strap[53])/2]
            for old_part, new_part in zip(old_parts[2:], new_parts[2:]):
                op, _ = fit.evaluated(old_part)
                np, _ = fit.evaluated(new_part)
                return_error = max(return_error, max((p-q).length for p, q in zip(op[:16], np[:16])))
                mounts.append(sum(np[16:], Vector()) / 16)
            assert return_error < 1e-7
            residuals = [tree.find_nearest(p)[3] for p in mounts]
            # Bone-parent world/local round trips are float32, not exact reals.
            assert max(residuals) < 25e-6, (shape, 'saved board seating residuals', residuals)
            assert max(tree.find_nearest(p + normal * .001)[3] for p in mounts) > 25e-6, '1 mm unseated fixture was not rejected'
            assert all(bpy.data.objects[n].hide_render for n in [old.name, *spec['source_straps']])
        if shape == 'cataphract_kite_no_boss':
            assert len(board.data.vertices) == 360 and all(p.material_index != 1 for p in board.data.polygons)
        report['shields'][shape] = dict(vertices=len(points), all_134_hand_rays_hit=True,
            shifted_hand_fixture_rejected=True, crossings=counts, lowest_z_m=min(p.z for p in points),
            uniform_scale_error_m=scale_error, palm_grip_error_m=grip_error, forearm_guide_error_m=guide_error,
            handle_return_end_error_m=return_error, board_seat_residual_m=max((tree.find_nearest(p)[3] for p in mounts), default=0))
    report['scope'] = 'Static shield targets only; protected R18 scene data exact. Full mount contacts and mounted motion not reassessed.'
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    verify(*map(Path, sys.argv[sys.argv.index('--') + 1:][:3]))
