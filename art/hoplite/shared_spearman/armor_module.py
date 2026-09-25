"""Fit the project-authored Hoplite cuirass to the derived shared spearman.

The source .blend files remain unchanged. Blender 4.4.
Call apply_torso_armor(rig, source_hoplite_blend) from the local builder.
"""

from math import atan2, cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Matrix


def _add_mail_gorget(rig, material):
    """A front throat bib within the helmet aventail's open 104-degree face."""
    scene = bpy.context.scene
    rings = (
        (1.492, 0.093, 0.086),
        (1.508, 0.087, 0.081),
        (1.530, 0.080, 0.074),
        (1.545, 0.076, 0.070),
    )
    # The Hoplite helmet's mail starts 52 degrees to either side of the front
    # centerline. Leave four degrees of clearance on both sides instead of
    # layering a complete mail ring under its side and rear aventail.
    n = 17
    front_half_angle = 48 * pi / 180
    vertices = [
        (a * cos(-pi / 2 - front_half_angle + 2 * front_half_angle * j / (n - 1)),
         b * sin(-pi / 2 - front_half_angle + 2 * front_half_angle * j / (n - 1)) + 0.005, z)
        for z, a, b in rings for j in range(n)
    ]
    faces = [
        (k*n+j, k*n+j+1, (k+1)*n+j+1, (k+1)*n+j)
        for k in range(len(rings)-1) for j in range(n-1)
    ]
    mesh = bpy.data.meshes.new('Byzantine_Mail_Gorget_Mesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    uv = mesh.uv_layers.new(name='Mail_UV')
    for poly in mesh.polygons:
        k, j = divmod(poly.index, n-1)
        # Preserve the source mail's pattern size. The bib covers 96/360 of
        # the old ring, so it should span the same fraction of its texture.
        u0 = 0.36 + j/(n-1) * (96/360)
        u1 = 0.36 + (j+1)/(n-1) * (96/360)
        coords = ((u0, k/4), (u1, k/4),
                  (u1, (k+1)/4), (u0, (k+1)/4))
        for li, coord in zip(poly.loop_indices, coords):
            uv.data[li].uv = coord
        poly.use_smooth = True
    obj = bpy.data.objects.new('Byzantine_Mail_Gorget', mesh)
    scene.collection.objects.link(obj)
    obj.parent = rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Identity(4)
    obj['front_half_angle_degrees'] = 48
    chest = obj.vertex_groups.new(name='spine_03')
    neck = obj.vertex_groups.new(name='neck_01')
    for k, weight in enumerate((0.0, 0.20, 0.60, 0.85)):
        ids = list(range(k*n, (k+1)*n))
        if weight < 1: chest.add(ids, 1-weight, 'REPLACE')
        if weight > 0: neck.add(ids, weight, 'REPLACE')
    armature = obj.modifiers.new('Shared 65 bone skin', 'ARMATURE')
    armature.object = rig
    armature.use_deform_preserve_volume = True
    return obj


def apply_torso_armor(rig, source_hoplite_blend, body=None):
    """Fit existing Hoplite armor, brown upper tunic, and narrow mail collar.

    The original two-layer cream skirt, buckle, trousers, and boots are kept.
    It does not alter arms, pose, animation actions, or source .blend files.
    Returns the new cuirass and gorget objects.
    """
    source_hoplite_blend = Path(source_hoplite_blend)
    body = body or bpy.data.objects['Male_Peasant_Body']
    if 'Byzantine_Quilted_Cuirass' in bpy.data.objects:
        raise ValueError('Torso armor is already fitted')
    with bpy.data.libraries.load(str(source_hoplite_blend), link=False) as (source, target):
        if 'Armor' not in source.objects or 'mail' not in source.materials:
            raise ValueError('Expected Hoplite Armor object and mail material')
        target.objects = ['Armor']
        target.materials = ['mail']
    armor = target.objects[0]
    mail_material = target.materials[0]
    bpy.context.scene.collection.objects.link(armor)
    armor.name = 'Byzantine_Quilted_Cuirass'
    armor.data.transform(Matrix.Diagonal((0.87, 0.93, 1.0, 1.0)))
    armor.parent = rig
    armor.matrix_parent_inverse = Matrix.Identity(4)
    armor.matrix_basis = Matrix.Identity(4)
    armor.vertex_groups.clear()
    for mod in list(armor.modifiers):
        armor.modifiers.remove(mod)
    groups = {name: armor.vertex_groups.new(name=name) for name in
              ('pelvis', 'spine_01', 'spine_02', 'spine_03')}
    stations = ((0.81, 'pelvis'), (1.03, 'spine_01'),
                (1.17, 'spine_02'), (1.35, 'spine_03'))
    for vertex in armor.data.vertices:
        z = vertex.co.z
        if z <= stations[0][0]:
            weights = ((stations[0][1], 1.0),)
        elif z >= stations[-1][0]:
            weights = ((stations[-1][1], 1.0),)
        else:
            for (za, ga), (zb, gb) in zip(stations, stations[1:]):
                if za <= z <= zb:
                    t = (z-za)/(zb-za)
                    weights = ((ga, 1-t), (gb, t))
                    break
        for group_name, weight in weights:
            if weight > 1e-5:
                groups[group_name].add([vertex.index], weight, 'REPLACE')
        # Shorten the cuirass from the waist upward to expose the original
        # buckle; do not move its top edge away from the shoulder geometry.
        vertex.co.z = 1.125 + (z-1.07) * ((1.435-1.125)/(1.435-1.07))
        # Clearance for the shared shirt's upper back (positive Y).
        if vertex.co.y > 0:
            vertex.co.y += 0.032 * min(1.0, max(0.0, (vertex.co.z-1.10)/0.20))
    armor.data.update()
    armature = armor.modifiers.new('Shared 65 bone skin', 'ARMATURE')
    armature.object = rig
    armature.use_deform_preserve_volume = True

    image = bpy.data.images.get('quilted_leather_brown.png')
    if image is None:
        raise ValueError('Hoplite quilted leather image was not loaded')
    quilt = bpy.data.materials.new('Byzantine_Brown_Padded_Linen')
    quilt.use_nodes = True
    nodes = quilt.node_tree.nodes
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.90
    uv_node = nodes.new('ShaderNodeUVMap')
    uv_node.uv_map = 'Byzantine_Quilt'
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.extension = 'REPEAT'
    quilt.node_tree.links.new(uv_node.outputs['UV'], tex.inputs['Vector'])
    quilt.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

    old_active = body.data.uv_layers.active_index
    uv = body.data.uv_layers.get('Byzantine_Quilt') or body.data.uv_layers.new(name='Byzantine_Quilt')
    for poly in body.data.polygons:
        for li in poly.loop_indices:
            point = body.data.vertices[body.data.loops[li].vertex_index].co
            u = ((atan2(point.y, point.x) + pi/2) / (2*pi)) % 1.0
            uv.data[li].uv = (u*1.4, (point.z-0.6)*1.6)
    body.data.uv_layers.active_index = old_active
    quilt_index = len(body.data.materials)
    body.data.materials.append(quilt)
    for poly in body.data.polygons:
        if all(body.data.vertices[i].co.z > 1.115 for i in poly.vertices):
            poly.material_index = quilt_index

    gorget = _add_mail_gorget(rig, mail_material)
    return armor, gorget
