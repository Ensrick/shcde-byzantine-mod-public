"""Static shield and fitting candidates, isolated from the protected riding rig."""
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from appearance import linear, math, mix


def copy_object(old, name):
    new = old.copy()
    new.data = old.data.copy()
    new.name = name
    bpy.context.scene.collection.objects.link(new)
    new.hide_render = new.hide_viewport = False
    new.hide_set(False)
    old.hide_render = True
    return new


def components(mesh, weld=False):
    adjacent = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacent[a].add(b)
        adjacent[b].add(a)
    if weld:
        grouped = {}
        for v in mesh.vertices:
            grouped.setdefault(tuple(round(float(x), 5) for x in v.co), []).append(v.index)
        for ids in grouped.values():
            for i in ids:
                adjacent[i].update(ids)
    seen, result = set(), []
    for i in range(len(adjacent)):
        if i in seen:
            continue
        stack, ids = [i], []
        seen.add(i)
        while stack:
            j = stack.pop()
            ids.append(j)
            for k in adjacent[j] - seen:
                seen.add(k)
                stack.append(k)
        result.append(ids)
    return result


def shield_uv(mesh, scale, center_z, size=.30, center_x=0):
    for name in ('Fabric UV', 'Emblem UV', 'Jerusalem quarter UV'):
        layer = mesh.uv_layers.get(name) or mesh.uv_layers.new(name=name)
        for loop in mesh.loops:
            p = mesh.vertices[loop.vertex_index].co
            if name == 'Emblem UV':
                layer.data[loop.index].uv = (.5 + (p.x - center_x) * scale / (size / .9328125),
                                            .5 + (p.z - center_z) * scale / (size / .9328125))
            else:
                layer.data[loop.index].uv = (.5 + (p.x - center_x) / 1.66, .5 + (p.z - center_z) / 2.7)


def heater(source, kit_material):
    grip_components = [ids for ids in components(source.data)
                       if len(ids) == 14 and max(source.data.vertices[i].co.y for i in ids) > .03]
    assert grip_components, 'Identify the original handle independently of the board'
    grip_ids = set(i for ids in grip_components for i in ids)
    assert len(grip_components) == 2 and len(grip_ids) == 28
    # Reuse the entire native handle, including its mounting ends, not a new fist.
    old_to_new = {i: j for j, i in enumerate(sorted(grip_ids))}
    vertices = [tuple(source.data.vertices[i].co) for i in sorted(grip_ids)]
    faces = [tuple(old_to_new[i] for i in p.vertices) for p in source.data.polygons if set(p.vertices) <= grip_ids]
    handle_faces = len(faces)
    assert handle_faces
    rows = [(.68, .82), (.35, .82), (-.1, .78), (-.65, .59), (-1.3, .29), (-1.85, .012)]
    first = len(vertices)
    for depth in (-.095, -.0572):
        for z, width in rows:
            for step in range(5):
                x = width * (step / 2 - 1)
                vertices.append((x, depth - .168 * (1 - (x / .83376) ** 2), z))
    for layer in range(2):
        for row in range(len(rows) - 1):
            for col in range(4):
                a = first + layer * len(rows) * 5 + row * 5 + col
                quad = (a, a+1, a+6, a+5)
                faces.append(quad if layer == 0 else quad[::-1])
    perimeter = list(range(5)) + [r*5+4 for r in range(1, len(rows))] + list(range(28, 24, -1)) + [r*5 for r in range(4, 0, -1)]
    for a, b in zip(perimeter, perimeter[1:] + perimeter[:1]):
        faces.append((first+a, first+b, first+30+b, first+30+a))
    me = bpy.data.meshes.new('R12 heater board and native handle')
    me.from_pydata(vertices, [], faces)
    for m in source.data.materials:
        me.materials.append(m)
    back = bpy.data.materials.new('R12 heater | plain wooden back and edge')
    back.use_nodes = True
    back.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.14, .075, .028, 1)
    back.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .82
    me.materials.append(back)
    for i, p in enumerate(me.polygons):
        p.material_index = 0 if i < handle_faces else (1 if i < handle_faces + 20 else 2)
    obj = source.copy()
    obj.data = me
    obj.name = 'R12 shield | heater'
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render = False
    obj.hide_viewport = False
    obj.hide_set(False)
    shader_uv = source.data.uv_layers[0]
    # Original handle UVs are copied face by face in their unchanged native order.
    layer = me.uv_layers.new(name=shader_uv.name)
    old_polys = [p for p in source.data.polygons if set(p.vertices) <= grip_ids]
    for p, q in zip(old_polys, me.polygons[:handle_faces]):
        for a, b in zip(p.loop_indices, q.loop_indices):
            layer.data[b].uv = shader_uv.data[a].uv
    shield_uv(me, source.matrix_world.to_scale().z, -.32)
    obj.data.materials[1] = kit_material
    return obj, {'native_handle_vertices_reused_before_mount_fit': len(grip_ids), 'native_handle_faces': handle_faces,
                 'new_board_vertices': 60, 'new_board_height_local': 2.53, 'paint_size_m': .30}


def cataphract(source, path, kit_material):
    with bpy.data.libraries.load(str(path), link=False) as (available, appended):
        appended.meshes = list(available.meshes)
    assert len(appended.meshes) == 1
    mesh = appended.meshes[0].copy()
    removed = []
    for ids in components(mesh):
        p = np.array([tuple(mesh.vertices[i].co) for i in ids])
        lo, hi = p.min(0), p.max(0)
        if lo[0] > .40 and hi[0] < .58 and lo[2] > .11 and hi[2] < .28 and hi[1] < -.015:
            removed.extend(ids)
    assert len(removed) >= 145
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in removed], context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    grip_ids = [i for i, v in enumerate(source.data.vertices) if v.co.y > .08]
    assert grip_ids
    anchor = sum((source.matrix_world @ source.data.vertices[i].co for i in grip_ids), Vector()) / len(grip_ids)
    axes = [source.matrix_world.to_3x3().col[i].normalized() for i in range(3)]
    donor_pad = Vector((.4332, -.0063, .2927))
    scale = 1.02 / 1.00468814
    for vertex in mesh.vertices:
        p = (vertex.co - donor_pad) * scale
        world = anchor + sum((axes[i] * p[i] for i in range(3)), Vector())
        vertex.co = source.matrix_world.inverted() @ world
    obj = source.copy()
    obj.data = mesh
    obj.name = 'R12 shield | Cataphract kite no boss'
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render = False
    obj.hide_viewport = False
    obj.hide_set(False)
    obj.data.materials[0] = kit_material
    # Rebuild only the paint coordinates in the new shield's source-aligned frame.
    board_ids = max(components(mesh), key=len)
    points = np.array([tuple(mesh.vertices[i].co) for i in board_ids])
    center = Vector((points.min(0) + points.max(0)) / 2)
    scale_local = source.matrix_world.to_scale().z
    shield_uv(mesh, scale_local, center.z + .45, .36, center.x)
    return obj, {'donor_vertices': len(appended.meshes[0].vertices), 'removed_front_boss_vertices': len(removed),
                 'remaining_vertices': len(mesh.vertices), 'native_grip_anchor_world': list(anchor),
                 'uniform_world_scale': scale, 'paint_size_m': .36,
                 'front_shader': 'New paint branch without source boss AO/normal imprint'}


def clear_board(obj, body, native_handle=False):
    """Move only new shield boards outward; never move a hand or riding bone."""
    bpy.context.view_layer.update()
    groups = {g.index for g in body.vertex_groups if 'LeftHand' in g.name or ('Left' in g.name and 'Finger' in g.name)}
    hand_ids = {v.index for v in body.data.vertices if any(g.group in groups and g.weight > .01 for g in v.groups)}
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    hand_faces = [tuple(t.vertices) for t in mesh.loop_triangles if set(t.vertices) <= hand_ids]
    assert hand_ids and hand_faces
    hand = BVHTree.FromPolygons([evaluated.matrix_world @ v.co for v in mesh.vertices], hand_faces, all_triangles=True)
    evaluated.to_mesh_clear()
    parts = components(obj.data)
    board_ids = set(max(parts, key=len))
    if native_handle:
        moving = board_ids
    else:
        moving = board_ids | {i for p in obj.data.polygons if p.material_index in (0, 1) for i in p.vertices}
    original = [v.co.copy() for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    board_faces = [tuple(t.vertices) for t in obj.data.loop_triangles if set(t.vertices) <= board_ids]
    assert board_faces
    overlaps = []
    for step in range(21):
        offset = step * .01
        local = offset / obj.matrix_world.to_scale().y
        for i, v in enumerate(obj.data.vertices):
            v.co = original[i]
            if i in moving:
                v.co.y -= local
            elif native_handle and v.co.y < .03:
                # Extend only the board mounting ends, keeping the gripping section fixed.
                v.co.y -= local * min(1, max(0, (.03-v.co.y) / .18))
        obj.data.update()
        board = BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices], board_faces, all_triangles=True)
        count = len(hand.overlap(board))
        overlaps.append(count)
        if not count:
            return {'outward_board_adjustment_m': offset, 'left_hand_board_crossings': count,
                    'crossings_by_10mm_step': overlaps, 'hand_and_rig_changed': False,
                    'scope': 'Static board clearance only; handle enclosure and whole-body contact remain unqualified'}
    raise AssertionError(('New shield board cannot clear protected hand within 200 mm', obj.name, overlaps))


def fittings(source_helmet):
    steel = bpy.data.materials.new('R12 fittings | steel')
    steel.use_nodes = True
    shader = steel.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.21, .23, .25, 1)
    shader.inputs['Metallic'].default_value = .9
    shader.inputs['Roughness'].default_value = .3
    gold = steel.copy()
    gold.name = 'R12 fittings | gold'
    gold.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.48, .29, .055, 1)
    obj = copy_object(source_helmet, 'R12 helmet | optional face cross finish')
    uv = obj.data.uv_layers.new(name='R12 face trim coordinates')
    front = obj.data.color_attributes.new(name='R12 front face only', type='FLOAT_COLOR', domain='CORNER')
    selected = []
    for p in obj.data.polygons:
        allowed = p.normal.y < -.5 and p.center.y < -.15
        if allowed:
            selected.append(p.index)
        for index in p.loop_indices:
            co = obj.data.vertices[obj.data.loops[index].vertex_index].co
            uv.data[index].uv = (co.x, co.z)
            front.data[index].color = (float(allowed),) * 3 + (1,)
    assert selected
    original = obj.data.materials[0].copy()
    original.name = 'R12 helmet | original steel'
    original_uv = original.node_tree.nodes.new('ShaderNodeUVMap')
    original_uv.uv_map = obj.data.uv_layers[0].name
    for node in original.node_tree.nodes:
        if node.type == 'TEX_IMAGE' and not node.inputs['Vector'].is_linked:
            original.node_tree.links.new(original_uv.outputs[0], node.inputs['Vector'])
    golden = original.copy()
    golden.name = 'R12 helmet | gold face cross only'
    nodes, links = golden.node_tree.nodes, golden.node_tree.links
    sh = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    original_color = sh.inputs['Base Color'].links[0].from_socket
    original_uv = nodes.new('ShaderNodeUVMap')
    original_uv.uv_map = obj.data.uv_layers[0].name
    for node in nodes:
        if node.type == 'TEX_IMAGE' and not node.inputs['Vector'].is_linked:
            links.new(original_uv.outputs[0], node.inputs['Vector'])
    trim_uv = nodes.new('ShaderNodeUVMap')
    trim_uv.uv_map = uv.name
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(trim_uv.outputs[0], sep.inputs[0])
    vertical = math(nodes, links, 'LESS_THAN', math(nodes, links, 'ABSOLUTE', sep.outputs['X']), .037)
    vertical = math(nodes, links, 'MULTIPLY', vertical, math(nodes, links, 'GREATER_THAN', sep.outputs['Y'], -.39))
    vertical = math(nodes, links, 'MULTIPLY', vertical, math(nodes, links, 'LESS_THAN', sep.outputs['Y'], .34))
    horizontal = math(nodes, links, 'LESS_THAN', math(nodes, links, 'ABSOLUTE', math(nodes, links, 'SUBTRACT', sep.outputs['Y'], .075)), .024)
    gate = nodes.new('ShaderNodeVertexColor')
    gate.layer_name = front.name
    mask = math(nodes, links, 'MULTIPLY', math(nodes, links, 'MAXIMUM', vertical, horizontal), gate.outputs['Color'])
    tone = mix(nodes, links, 1, original_color, (1.8, 1.25, .28, 1), 'MULTIPLY')
    links.new(mix(nodes, links, mask, original_color, tone), sh.inputs['Base Color'])
    obj.data.materials[0] = original
    return obj, {'steel': original.name, 'gold': golden.name}, {'steel': steel.name, 'gold': gold.name}, {'front_gate_faces': len(selected), 'gate_face_indices': selected, 'rig_and_shell_geometry_unchanged': True}


def ornaments(tack, material):
    verts = [tack.matrix_world @ v.co for v in tack.data.vertices]
    groups = components(tack.data, weld=True)
    candidates = []
    for ids in groups:
        p = np.array([tuple(verts[i]) for i in ids])
        lo, hi = p.min(0), p.max(0)
        if lo[1] < -1.25 and hi[1] > -.98 and lo[2] > 1.30 and hi[2] < 1.90:
            candidates.extend(ids)
    assert candidates, 'No verified rein/neck strap surface selected'
    points, faces, anchors = [], [], []
    for side in (-1, 1):
        ids = [i for i in candidates if side * verts[i].x > .03]
        assert ids
        for y in np.linspace(-1.26, -1.02, 7):
            target = Vector((side * .14, y, 1.45 + (y + 1.26) * 1.04))
            nearest = min(ids, key=lambda i: (verts[i] - target).length)
            center = verts[nearest] + Vector((side * .005, 0, 0))
            if any((center - p).length < .025 for p in anchors):
                continue
            anchors.append(center)
            start = len(points)
            points.extend([tuple(center + Vector((0, -.021, 0))), tuple(center + Vector((0, 0, .016))),
                           tuple(center + Vector((0, .021, 0))), tuple(center + Vector((0, 0, -.016)))])
            faces.append(tuple(range(start, start+4)))
    assert len(anchors) >= 6
    mesh = bpy.data.meshes.new('R12 bridle neck ornaments | source strap anchors')
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(material)
    obj = bpy.data.objects.new('R12 optional bridle neck strap ornaments', mesh)
    bpy.context.scene.collection.objects.link(obj)
    solidify = obj.modifiers.new('Thin fitting plates', 'SOLIDIFY')
    solidify.thickness = .002
    obj.hide_render = True
    return obj, {'selected_strap_vertices': len(candidates), 'ornament_plates': len(anchors),
                 'anchors': [list(p) for p in anchors], 'scope': 'Static anchors on existing bridle neck strap; motion attachment not certified'}
