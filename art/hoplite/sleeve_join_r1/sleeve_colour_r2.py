"""Opt-in sleeve colour correction (R2: also accepts the sleeve_join_r1 192-face sleeves; gear/sleeve_colour.py stays frozen for other chains).

Changes only object-bound materials on the two padded sleeves. The shoulder
coat remains in the team mask. No source blend, texture, or mesh is saved.
"""
import hashlib

import bpy
import numpy as np

SLEEVES = ('Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R')


def geometry_digest():
    digest = hashlib.sha256()
    for obj in sorted(bpy.data.objects, key=lambda obj: obj.name):
        digest.update(obj.name.encode())
        digest.update(np.asarray(obj.matrix_world, dtype='<f8').tobytes())
        if obj.type == 'MESH':
            digest.update(np.asarray([tuple(v.co) for v in obj.data.vertices], dtype='<f8').tobytes())
            digest.update(np.asarray([i for p in obj.data.polygons for i in p.vertices], dtype='<i4').tobytes())
        elif obj.type == 'ARMATURE':
            for bone in obj.pose.bones:
                digest.update(np.asarray(bone.matrix, dtype='<f8').tobytes())
    return digest.hexdigest()


def linear(rgb):
    rgb = np.asarray(rgb, dtype=np.float64)
    return np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)


def apply(spec):
    if not spec:
        return None
    assert spec['kind'] == 'match_trousers'
    before = geometry_digest()
    legs = bpy.data.objects['Male_Peasant_Legs']
    image = bpy.data.images['T_Peasant_BaseColor']
    assert image.colorspace_settings.name == 'sRGB'
    w, h = image.size
    pixels = np.asarray(image.pixels[:]).reshape(h, w, 4)
    uv = legs.data.uv_layers.active.data
    points = np.array([np.mean([tuple(uv[i].uv) for i in p.loop_indices], axis=0)
                       for p in legs.data.polygons])
    xy = np.floor(points * np.array([w, h])).astype(int)
    samples = pixels[xy[:, 1] % h, xy[:, 0] % w, :3]
    target = np.median(linear(samples), axis=0)
    material = bpy.data.materials['Byzantine dark quilted padding'].copy()
    material.name = 'Candidate_Hoplite_Sleeves_Trouser_Colour'
    nodes, links = material.node_tree.nodes, material.node_tree.links
    texture = next(n for n in nodes if n.type == 'TEX_IMAGE' and n.image)
    assert texture.image.colorspace_settings.name == 'sRGB'
    quilt = np.asarray(texture.image.pixels[:]).reshape(-1, 4)[:, :3]
    mean = float(np.mean(linear(quilt) @ np.array([.2126, .7152, .0722])))
    grey = nodes.new('ShaderNodeRGBToBW')
    links.new(texture.outputs['Color'], grey.inputs['Color'])
    tint = nodes.new('ShaderNodeVectorMath')
    tint.operation = 'MULTIPLY'
    tint.inputs[1].default_value = tuple(target / mean)
    links.new(grey.outputs[0], tint.inputs[0])
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    links.new(tint.outputs['Vector'], bsdf.inputs['Base Color'])
    changed = []
    for name in SLEEVES:
        obj = bpy.data.objects[name]
        # 128 original faces, or 192 after the sleeve_join_r1 model repair (64 faces under the tunic sleeve).
        faces = len(obj.data.polygons)
        assert faces == 128 or (faces == 192 and obj.get('hoplite_sleeve_join')), (name, faces)
        assert len(obj.material_slots) == 1
        assert obj.material_slots[0].material.name == 'Byzantine dark quilted padding'
        obj.material_slots[0].link = 'OBJECT'
        obj.material_slots[0].material = material
        assert obj.data.materials[0].name == 'Byzantine dark quilted padding'
        changed.append({'object': name, 'faces': faces, 'material': material.name})
    after = geometry_digest()
    assert before == after, 'The colour correction changed geometry or pose'
    return {'kind': spec['kind'], 'trouser_object': legs.name,
            'trouser_texture': image.name, 'trouser_samples': len(samples),
            'trouser_median_linear_rgb': target.tolist(),
            'quilt_mean_linear_luminance': mean, 'changed': changed,
            'geometry_pose_sha256_before': before, 'geometry_pose_sha256_after': after,
            'geometry_and_source_material_unchanged': True}
