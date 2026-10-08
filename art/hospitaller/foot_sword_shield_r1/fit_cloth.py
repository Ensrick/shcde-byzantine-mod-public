"""Pre-bake closed skin envelopes and bounded garment fitting, never output filtering."""
import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:]
source_root, out = map(Path, args[:2])
out.mkdir(parents=True, exist_ok=False)
r = json.loads((source_root / 'build.json').read_text())
source = source_root / 'foot_shield_prepared.blend'
assert hashlib.sha256(source.read_bytes()).hexdigest() == r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
scene.frame_set(1)
rig = bpy.data.objects['Templar']
body = bpy.data.objects[r['body']]
collection = bpy.data.collections['Foot R1 | isolated garment contacts']


def evaluated(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    p = [ev.matrix_world @ v.co for v in mesh.vertices]
    f = [tuple(t.vertices) for t in mesh.loop_triangles]
    ev.to_mesh_clear()
    return p, f


points, _ = evaluated(body)
groups = {g.index: g.name for g in body.vertex_groups if g.name in rig.pose.bones}
selections = {}
for vertex in body.data.vertices:
    weights = [(g.weight, groups[g.group]) for g in vertex.groups if g.group in groups and g.weight > 0]
    assert weights
    name = max(weights)[1]
    if 'Hand' in name:
        name = 'mixamorig:' + ('LeftHand' if 'LeftHand' in name else 'RightHand')
    selections.setdefault(name, []).append(vertex.index)
hulls = []
for name, ids in selections.items():
    if len(ids) < 8:
        continue
    matrix = rig.matrix_world @ rig.pose.bones[name].matrix
    bm = bmesh.new()
    for i in ids:
        bm.verts.new(matrix.inverted() @ points[i])
    result = bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
    unused = {v for v in result['geom_unused'] + result['geom_interior']
              if isinstance(v, bmesh.types.BMVert) and v.is_valid}
    if unused:
        bmesh.ops.delete(bm, geom=list(unused), context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    assert len(bm.faces) >= 4 and all(e.is_manifold for e in bm.edges)
    mesh = bpy.data.meshes.new('Foot R1 closed skin hull ' + name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('Foot R1 | closed skin ' + name, mesh)
    collection.objects.link(obj)
    obj.parent, obj.parent_type, obj.parent_bone = rig, 'BONE', name
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Translation((0, -rig.data.bones[name].length, 0))
    obj.hide_render = True
    obj.modifiers.new('Foot R1 | closed outward contact', 'COLLISION')
    obj.collision.use_normal = True
    obj.collision.use_culling = True
    obj.collision.thickness_outer = .02
    obj.collision.cloth_friction = .3
    hulls.append(obj)
bpy.context.view_layer.update()
trees = []
for obj in hulls:
    p, f = evaluated(obj)
    trees.append(BVHTree.FromPolygons(p, f, all_triangles=True))
fits = {}
for name in r['garments']:
    obj = bpy.data.objects[name]
    initial = np.array([list(obj.matrix_world @ v.co) for v in obj.data.vertices])
    coords = initial.copy()
    adjacent = [set() for _ in coords]
    for edge in obj.data.edges:
        a, b = edge.vertices
        adjacent[a].add(b)
        adjacent[b].add(a)
    for iteration in range(30):
        delta = np.zeros_like(coords)
        for i, p in enumerate(coords):
            for tree in trees:
                nearest, normal, _, distance = tree.find_nearest(Vector(p))
                signed = (Vector(p) - nearest).dot(normal)
                if distance < .18 and signed < .035:
                    delta[i] += np.array(normal) * min(.035 - signed, .025)
        if np.linalg.norm(delta, axis=1).max() < .0005:
            break
        blurred = np.array([sum((delta[j] for j in neighbours), np.zeros(3)) / len(neighbours)
                            if neighbours else delta[i] for i, neighbours in enumerate(adjacent)])
        coords += .7 * delta + .3 * blurred
    displacement = np.linalg.norm(coords - initial, axis=1)
    assert displacement.max() < .7, 'Stop unbounded initial cloth fitting'
    inverse = obj.matrix_world.inverted()
    local = np.array([list(inverse @ Vector(p)) for p in coords], dtype=np.float32)
    obj.data.vertices.foreach_set('co', local.ravel())
    obj.data.update()
    cloth = next(m for m in obj.modifiers if m.type == 'CLOTH')
    group = obj.vertex_groups[cloth.settings.vertex_group_mass]
    floor = .3 if 'mantle' in name else .2
    for vertex in obj.data.vertices:
        weight = sum(g.weight for g in vertex.groups if g.group == group.index)
        group.add([vertex.index], max(weight, floor), 'REPLACE')
    fits[name] = dict(maximum_prebake_displacement=float(displacement.max()),
                     guided_weight_floor=floor, original_upper_pins_retained=True,
                     post_bake_projection=False, vertices=len(local))
bpy.ops.wm.save_as_mainfile(filepath=str(out / 'foot_shield_prepared.blend'), compress=True)
r['candidate_sha256'] = hashlib.sha256((out / 'foot_shield_prepared.blend').read_bytes()).hexdigest()
r['prebake_fit'] = dict(source_prepared_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                       hulls=[obj.name for obj in hulls], fits=fits,
                       purpose='Separate closed collision surfaces and soft native garment guidance; review pending')
(out / 'build.json').write_text(json.dumps(r, indent=2))
print('PREBAKE_FITTED', json.dumps(r['prebake_fit']), flush=True)
