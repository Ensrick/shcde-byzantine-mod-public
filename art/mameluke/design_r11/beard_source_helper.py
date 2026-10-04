"""Optional black Quaternius beard; off by default, source scene never edited.

Uses the same human-authored Hair_Beard donor as the Norse/Varangian option.
Attach in the actual Head rest frame, preserve all existing scene objects,
finger poses, materials and the helmet/mail. No random choice at render time.
"""
import hashlib
import json
import os
from pathlib import Path

import bpy
from mathutils import Matrix

REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO / 'art/varangian/head_variant_candidate'
OBJECT = 'Hoplite_CC0_Black_Beard'
ENV = 'HOPLITE_BEARD'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protected_digest(objects):
    """Baseline mesh/pose/weights/material bindings and object transforms."""
    digest = hashlib.sha256()
    for obj in sorted(objects, key=lambda obj: obj.name):
        rows = [obj.name, list(map(list, obj.matrix_world)), obj.hide_render, obj.hide_viewport]
        if obj.type == 'MESH':
            rows += [[list(v.co) for v in obj.data.vertices],
                     [list(p.vertices) for p in obj.data.polygons],
                     [[(g.group, g.weight) for g in v.groups] for v in obj.data.vertices],
                     [s.material.name if s.material else None for s in obj.material_slots]]
        elif obj.type == 'ARMATURE':
            rows += [[b.name, list(b.rotation_quaternion), list(b.location), list(b.scale)] for b in obj.pose.bones]
        digest.update(json.dumps(rows, sort_keys=True).encode())
    return digest.hexdigest()


def apply(rig=None):
    assert OBJECT not in bpy.data.objects, 'Beard already attached'
    rig = rig or bpy.data.objects['Shared_Humanoid_CC0_Rig']
    assert rig.type == 'ARMATURE' and 'Head' in rig.data.bones
    baseline = list(bpy.data.objects)
    before = protected_digest(baseline)
    provenance = json.loads((SOURCE / 'source_manifest.json').read_text())
    assets = SOURCE / 'assets'
    dependencies = ('Hair_Beard.gltf', 'Hair_Beard.bin', 'T_Hair_1_BaseColor.png',
                    'T_Hair_1_Normal.png', 'LICENSE_BaseCharacters.txt')
    for name in dependencies:
        assert sha(assets / name) == provenance['files'][name], name
    original = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(assets / 'Hair_Beard.gltf'))
    imported = list(set(bpy.data.objects) - original)
    donor = next(o for o in imported if o.type == 'ARMATURE')
    beard = next(o for o in imported if o.type == 'MESH' and o.name.startswith('Hair_Beard'))
    assert len(beard.data.vertices) == 596 and len(beard.data.polygons) > 0
    donor_rest = donor.matrix_world @ donor.data.bones['Head'].matrix_local
    target_rest = rig.data.bones['Head'].matrix_local
    beard.data.transform(target_rest @ donor_rest.inverted() @ beard.matrix_world)
    # Let the lower locks sit ahead of the neck mail, keeping mouth roots fixed.
    # Local Head Y is up and Z is forward on this actual rig.
    lower_fit_vertices = []
    for vertex in beard.data.vertices:
        local = target_rest.inverted() @ vertex.co
        t = max(0.0, min(1.0, (.02 - local.y) / .06))
        t = t*t*(3 - 2*t)
        if t:
            local.z += .025 * t
            vertex.co = target_rest @ local
            lower_fit_vertices.append(vertex.index)
    beard.data.update()
    beard.parent = rig
    beard.matrix_parent_inverse = Matrix.Identity(4)
    beard.matrix_basis = Matrix.Identity(4)
    beard.vertex_groups.clear()
    group = beard.vertex_groups.new(name='Head')
    group.add(list(range(len(beard.data.vertices))), 1, 'REPLACE')
    for mod in list(beard.modifiers):
        beard.modifiers.remove(mod)
    mod = beard.modifiers.new('Hoplite head follow', 'ARMATURE')
    mod.object = rig
    mod.use_deform_preserve_volume = True
    beard.name = OBJECT
    beard['anatomy_role'] = 'optional black facial beard'
    beard['source_author'] = 'Quaternius'
    beard['license'] = 'CC0 1.0 Universal'
    for index, old_material in enumerate(beard.data.materials):
        material = old_material.copy()
        material.name = f'Hoplite_Black_Beard_{index}'
        beard.data.materials[index] = material
        nodes, links = material.node_tree.nodes, material.node_tree.links
        shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        old = list(shader.inputs['Base Color'].links)
        if old:
            texture = old[0].from_socket
            links.remove(old[0])
            tint = nodes.new('ShaderNodeMixRGB')
            tint.name = 'Black hair strand tint'
            tint.blend_type = 'MULTIPLY'
            tint.inputs[0].default_value = 1
            tint.inputs[2].default_value = (.018, .016, .014, 1)
            links.new(texture, tint.inputs[1])
            links.new(tint.outputs[0], shader.inputs['Base Color'])
        else:
            shader.inputs['Base Color'].default_value = (.012, .011, .010, 1)
        shader.inputs['Metallic'].default_value = 0
        shader.inputs['Roughness'].default_value = .58
        if 'Specular IOR Level' in shader.inputs:
            shader.inputs['Specular IOR Level'].default_value = .25
    for obj in imported:
        if obj != beard:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    after = protected_digest(baseline)
    assert before == after, 'Attaching beard changed an existing mesh, pose or material binding'
    assert all(len(v.groups) == 1 and v.groups[0].weight == 1 for v in beard.data.vertices)
    return {'variant': 'black_beard', 'object': beard.name, 'vertices': len(beard.data.vertices),
            'faces': len(beard.data.polygons), 'head_weighted_vertices': len(beard.data.vertices),
            'protected_sha256_before': before, 'protected_sha256_after': after,
            'helmet_mail_and_skin_unchanged': True,
            'lower_lock_fit': {'max_forward_m': .025, 'modified_vertices': lower_fit_vertices,
                               'frame': 'Head rest-local +Z forward, +Y up; mouth roots above Y=0.02 m fixed'},
            'source_author': 'Quaternius', 'license': 'CC0 1.0 Universal',
            'source_url': provenance['source_url'],
            'dependencies_sha256': {name: sha(assets / name) for name in dependencies},
            'recipe_sha256': sha(Path(__file__)), 'status': 'appearance review candidate; no runtime pool'}


def apply_from_env():
    return apply() if os.environ.get(ENV) == 'black' else None
