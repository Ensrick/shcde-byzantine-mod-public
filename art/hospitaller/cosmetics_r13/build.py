"""Derived helmet trim and four round bridle junction fittings, no pose edits."""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'cosmetics_r12'))
import appearance
import gear


def eye_edges(mesh):
    adjacent = {}
    for p in mesh.polygons:
        for key in p.edge_keys:
            adjacent.setdefault(tuple(sorted(key)), []).append(p)
    selected = []
    for ids, polygons in adjacent.items():
        a, b = [mesh.vertices[i].co for i in ids]
        if not all(p.y < -.15 and .014 <= p.z <= .09 and abs(p.x) > .035 for p in (a, b)):
            continue
        if a.x * b.x <= 0 or not any(p.normal.y < -.25 and abs(p.normal.z) < .8 for p in polygons):
            continue
        selected.append(ids)
    # Inset eye walls also pass the bounds; only the anterior rims form closed loops.
    graph = {}
    for a, b in selected:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    pending, loops = set(graph), []
    while pending:
        component, stack = set(), [next(iter(pending))]
        while stack:
            vertex = stack.pop()
            if vertex not in component:
                component.add(vertex)
                stack.extend(graph[vertex] - component)
        pending -= component
        if all(len(graph[i]) == 2 for i in component):
            loops.append(component)
    assert len(loops) == 2 and all(len(loop) == 8 for loop in loops), loops
    rim_vertices = set.union(*loops)
    selected = [edge for edge in selected if set(edge) <= rim_vertices]
    degrees = {i: len(graph[i]) for i in rim_vertices}
    assert len(selected) == 16 and set(degrees.values()) == {2}, (selected, degrees)
    assert sum(mesh.vertices[a].co.x > 0 for a, b in selected) == 8
    return selected


def trim(helmet, steel):
    obj = gear.copy_object(helmet, 'R13 helmet | full stem and eye rims')
    edges = eye_edges(obj.data)
    lo, hi = (-.34, -.46), (.34, .55)
    size = 1024
    x = lo[0] + (np.arange(size)+.5) * (hi[0]-lo[0])/size
    z = lo[1] + (np.arange(size)+.5) * (hi[1]-lo[1])/size
    xx, zz = np.meshgrid(x, z)
    distance = np.full(xx.shape, np.inf)
    for ids in edges:
        a, b = [obj.data.vertices[i].co for i in ids]
        dx, dz = b.x-a.x, b.z-a.z
        t = np.clip(((xx-a.x)*dx+(zz-a.z)*dz)/(dx*dx+dz*dz), 0, 1)
        distance = np.minimum(distance, np.hypot(xx-(a.x+t*dx), zz-(a.z+t*dz)))
    rim = np.clip((.020-distance)/.002+.5, 0, 1)
    stem = ((abs(xx) < .037) & (zz < .34)).astype(float)
    mask = np.maximum(stem, rim).astype(np.float32)
    pixels = np.ones((size,size,4), np.float32)
    pixels[:,:,:3] = mask[:,:,None]
    image = bpy.data.images.new('R13 actual eye-rim and full stem mask', width=size, height=size)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    uv = obj.data.uv_layers.new(name='R13 trim projection')
    gate = obj.data.color_attributes.new(name='R13 front and eye walls', type='FLOAT_COLOR', domain='CORNER')
    front = []
    for p in obj.data.polygons:
        allowed = p.center.y < -.15
        if allowed:
            front.append(p.index)
        for i in p.loop_indices:
            co = obj.data.vertices[obj.data.loops[i].vertex_index].co
            uv.data[i].uv = ((co.x-lo[0])/(hi[0]-lo[0]), (co.z-lo[1])/(hi[1]-lo[1]))
            gate.data[i].color = (float(allowed),)*3+(1,)
    mat = steel.copy()
    mat.name = 'R13 helmet | gold to base and around eye slits'
    mat.use_fake_user = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    original = shader.inputs['Base Color'].links[0].from_socket
    coords = nodes.new('ShaderNodeUVMap')
    coords.uv_map = uv.name
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    texture.extension = 'CLIP'
    links.new(coords.outputs[0], texture.inputs['Vector'])
    front_node = nodes.new('ShaderNodeVertexColor')
    front_node.layer_name = gate.name
    coverage = appearance.math(nodes, links, 'MULTIPLY', texture.outputs['Color'], front_node.outputs['Color'])
    tone = appearance.mix(nodes, links, 1, original, (1.8, 1.25, .28, 1), 'MULTIPLY')
    links.new(appearance.mix(nodes, links, coverage, original, tone), shader.inputs['Base Color'])
    return obj, mat, dict(eye_rim_edges=edges, eye_rim_edge_count=len(edges), eye_rim_width_world_m=.008,
                          stem_lower_local_z=min(v.co.z for v in obj.data.vertices), front_faces=len(front),
                          mask_image=image.name, mask_size=size, mask_local_bounds=[lo,hi])


def round_fittings(tack, material):
    world = [tack.matrix_world @ v.co for v in tack.data.vertices]
    components = gear.components(tack.data, weld=True)
    candidates = []
    for ids in components:
        p = np.array([tuple(world[i]) for i in ids])
        lo, hi = p.min(0), p.max(0)
        if lo[1] < -1.25 and hi[1] > -.98 and lo[2] > 1.30 and hi[2] < 1.90:
            candidates.extend(ids)
    assert candidates
    vertices, faces, weights, anchors = [], [], [], []
    inverse = tack.matrix_world.inverted()
    for side in (-1, 1):
        ids = [i for i in candidates if side*world[i].x>.03]
        for role, y, z in [('Cheek nose-band join', -1.257, 1.438), ('Brow junction', -1.026, 1.707)]:
            target = Vector((side*.13,y,z))
            nearest = min(ids, key=lambda i:(world[i]-target).length)
            center = world[nearest] + Vector((side*.002,0,0))
            first = len(vertices)
            # A shallow round head, not a diamond or a hanging ornament.
            for depth, radius in ((0,.007), (.0015,.0055)):
                for n in range(24):
                    angle = n*2*math.pi/24
                    vertices.append(tuple(inverse@(center+Vector((side*depth,radius*math.cos(angle),radius*math.sin(angle))))))
                    weights.append([(g.group,g.weight) for g in tack.data.vertices[nearest].groups])
            faces.append(tuple(first+24+n for n in range(24)))
            faces.append(tuple(first+n for n in reversed(range(24))))
            for n in range(24):
                faces.append((first+n,first+(n+1)%24,first+24+(n+1)%24,first+24+n))
            anchors.append(dict(role=role,side=side,source_vertex=nearest,source_surface_world=list(world[nearest]),
                                center_world=list(center),surface_offset_m=.002))
    mesh = bpy.data.meshes.new('R13 four round junction stud heads')
    mesh.from_pydata(vertices,[],faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new('R13 optional round bridle junction fittings',mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = tack.matrix_world.copy()
    for group in tack.vertex_groups:
        obj.vertex_groups.new(name=group.name)
    for i,groups in enumerate(weights):
        assert groups, 'Round fitting needs verified source skin weights'
        for index,weight in groups:
            obj.vertex_groups[index].add([i],weight,'REPLACE')
    for modifier in tack.modifiers:
        if modifier.type == 'ARMATURE':
            new = obj.modifiers.new('Same source horse rig','ARMATURE')
            new.object = modifier.object
            new.use_deform_preserve_volume = modifier.use_deform_preserve_volume
    return obj, dict(studs=4,diameter_m=.014,anchors=anchors,source_surface_vertices=len(candidates),
                     skinning='Nearest verified source-strap vertex weights and source horse armature; motion not reviewed')


source, out = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='b9b4c4ae7c332e3ed14251bd4e647502bda807ff02c50bfc9701eb7049fd1517'
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
for obj in bpy.context.scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bpy.context.view_layer.update()
scene = bpy.context.scene
bank = json.loads(scene['r12_bank'])
old_helmet = bpy.data.objects[bank['helmet']]
steel = bpy.data.materials[bank['helmet_finish']['steel']]
helmet,golden,trim_receipt = trim(old_helmet,steel)
old_ornaments = list(bank['ornaments'])
for name in old_ornaments:
    bpy.data.objects[name].hide_render = True
studs,stud_receipt = round_fittings(bpy.data.objects['Crusader R9 | quarter-turned stirrup irons'],
                                  bpy.data.materials[bank['fitting_finish']['gold']])
bank['helmet'] = helmet.name
bank['helmet_finish']['gold'] = golden.name
bank['ornaments'] = [studs.name]
scene['r12_bank'] = json.dumps(bank)
scene['r13_removed_diamond_objects'] = json.dumps(old_ornaments)
appearance.select(scene,'hospitaller','white_on_team','heater','gold',True)
assert not any(im.source=='FILE' and not im.packed_file for im in bpy.data.images)
candidate = out/'crusader_helm_junctions_r13.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
receipt = dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),
               source_helmet=old_helmet.name,candidate_helmet=helmet.name,removed_diamonds=old_ornaments,
               trim=trim_receipt,round_fittings=stud_receipt,
               unchanged='Riding pose, horse/rider/cloth/neck clasps and all shield geometry; no runtime/install')
(out/'build_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt),flush=True)
