"""Preserve Nordling blade/guard and graft the selected authored octagonal pommel."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from components import components


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def world_points(obj):
    return np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--donor', type=Path, required=True)
    p.add_argument('--donor-textures', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(args.source))
    names = ['Blade_low', 'Guard_low', 'Hild_low', 'Knod_low']
    originals = [bpy.data.objects[n] for n in names]
    original_material = originals[0].data.materials[0]
    nodes, links = original_material.node_tree.nodes, original_material.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    surface = nodes.new('ShaderNodeBsdfPrincipled')
    links.new(surface.outputs[0], output.inputs['Surface'])
    for suffix, socket in [('BaseColor', 'Base Color'), ('Metallic', 'Metallic'), ('Roughness', 'Roughness'), ('Normal', 'Normal')]:
        texture = nodes.new('ShaderNodeTexImage')
        texture.image = bpy.data.images.load(str(args.source.parent.parent / 'textures' / ('Sword_low_sword_' + suffix + '.png')))
        if suffix != 'BaseColor':
            texture.image.colorspace_settings.name = 'Non-Color'
        if suffix == 'Normal':
            normal = nodes.new('ShaderNodeNormalMap')
            links.new(texture.outputs['Color'], normal.inputs['Color'])
            links.new(normal.outputs[0], surface.inputs[socket])
        else:
            links.new(texture.outputs['Color'], surface.inputs[socket])
        _ = texture.image.pixels[0]
        texture.image.pack()
    bpy.context.view_layer.update()
    points = np.concatenate([world_points(o) for o in originals])
    assert np.argmax(np.ptp(points, axis=0)) == 0
    assert world_points(originals[0])[:, 0].mean() < world_points(originals[2])[:, 0].mean(), 'Blade must point source -X'
    rotation = Matrix(((0, 1, 0), (0, 0, -1), (-1, 0, 0)))
    assert rotation.determinant() == 1
    height = np.ptp(points[:, 0])
    center = Vector((points.min(axis=0) + points.max(axis=0)) / 2)
    transform = Matrix.Scale(1 / height, 4) @ rotation.to_4x4() @ Matrix.Translation(-center)
    coords_before = {o.name: sha_array(o) for o in originals}
    for obj in originals:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = transform @ matrix
    bpy.context.view_layer.update()
    with bpy.data.libraries.load(str(args.donor), link=False) as (available, loaded):
        loaded.objects = ['Box1401']
        loaded.materials = ['01 - Defaultwef', '01 - Default']
    donor = loaded.objects[0]
    bpy.context.scene.collection.objects.link(donor)
    bpy.context.view_layer.update()
    donor_points = world_points(donor)
    selected = np.zeros(len(donor.data.vertices), dtype=bool)
    groups = components(donor.data)
    kept = [g for g in groups if donor_points[g, 2].mean() < -.4]
    print('DONOR COMPONENTS', [(len(g), float(donor_points[g, 2].mean())) for g in groups], flush=True)
    assert sorted(len(g) for g in kept) == [962, 11360], 'Selected D pommel and end cap must match the inspected source components'
    for group in kept:
        selected[group] = True
    assert 100 < sum(selected) < len(selected)
    assert all(selected[e.vertices[0]] == selected[e.vertices[1]] for e in donor.data.edges), 'Pommel extraction must not cut a connected donor surface'
    donor.data = donor.data.copy()
    bm = bmesh.new()
    bm.from_mesh(donor.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not selected[v.index]], context='VERTS')
    bm.to_mesh(donor.data)
    bm.free()
    donor.name = 'R4 | Arming Sword D octagonal pommel'
    bpy.context.view_layer.update()
    dp = world_points(donor)
    grip = world_points(originals[2])
    delta = Vector((0, 0, grip[:, 2].min() - dp[:, 2].max()))
    donor.matrix_world = Matrix.Translation(delta) @ donor.matrix_world
    metal, leather = loaded.materials
    materials = [metal, leather, *donor.data.materials]
    for mat in set(materials):
        for node in mat.node_tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image:
                im = node.image
                filename = Path(im.filepath.replace('\\', '/')).name
                matches = list(args.donor_textures.rglob(filename))
                assert matches, filename
                im.filepath = str(matches[0])
                im.reload()
                _ = im.pixels[0]
                assert im.has_data
                im.pack()
    leather = leather.copy()
    leather.name = 'R4 | D leather detail with dark brown dye'
    nodes, links = leather.node_tree.nodes, leather.node_tree.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    color = bsdf.inputs['Base Color'].links[0].from_socket
    dye = nodes.new('ShaderNodeMixRGB')
    dye.blend_type = 'MULTIPLY'
    dye.inputs[0].default_value = 1
    dye.inputs[2].default_value = (1, .46, .24, 1)
    links.new(color, dye.inputs[1])
    links.new(dye.outputs[0], bsdf.inputs['Base Color'])
    for obj in originals[:3]:
        obj.data.materials[0] = leather if obj.name == 'Hild_low' else metal
        assert coords_before[obj.name] == sha_array(obj)
    originals[-1].hide_render = originals[-1].hide_viewport = True
    originals[-1].hide_set(True)
    bpy.context.view_layer.update()
    pieces = [*originals[:3], donor]
    receipt = dict(status='PROPOSED isolated hybrid; in-hand fit follows', source_sha256=sha(args.source),
                   donor_sha256=sha(args.donor), source_geometry_unchanged={o.name: coords_before[o.name] for o in originals[:3]},
                   original_pommel_retained_hidden=originals[-1].name, pommel_vertices=len(donor.data.vertices),
                   donor_component_selection='Box1401 complete 11360-vertex octagonal pommel and 962-vertex end cap; centroid Z below -0.4',
                   pommel_uniform_scale=1, pommel_seat_z=float(grip[:, 2].min()),
                   grip_center=((grip.min(axis=0) + grip.max(axis=0)) / 2).tolist(),
                   pieces=[o.name for o in pieces], material_change='Authored D steel/leather maps; reversible dark-brown leather shader dye',
                   source_display_scale=1 / height, display_rotation=[list(row) for row in rotation],
                   license='Private review only; new source license verification remains open')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    saved = args.out / 'nordling_arming_hybrid.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
    receipt['candidate_sha256'] = sha(saved)
    (args.out / 'sword.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)


def sha_array(obj):
    return hashlib.sha256(np.array([tuple(v.co) for v in obj.data.vertices], dtype='<f4').tobytes()).hexdigest()


if __name__ == '__main__':
    main()
