"""Render original shield meshes in a common source-review frame, not a unit fitting."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
from probe import load


def helper():
    sys.path.insert(0, str(HERE.parent / 'sword_options_r1'))
    spec = importlib.util.spec_from_file_location('shield_catalog_render_helpers', HERE.parent / 'sword_options_r1/render.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def invert_gloss(material):
    bsdf = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    link = next(l for l in material.node_tree.links if l.to_socket == bsdf.inputs['Roughness'])
    original = link.from_socket
    material.node_tree.links.remove(link)
    node = material.node_tree.nodes.new('ShaderNodeMath')
    node.operation = 'SUBTRACT'
    node.inputs[0].default_value = 1
    material.node_tree.links.new(original, node.inputs[1])
    material.node_tree.links.new(node.outputs[0], bsdf.inputs['Roughness'])


def relink_original(meshes, root):
    notes = []
    for material in {m for o in meshes for m in o.data.materials if m}:
        if not material.use_nodes:
            continue
        for node in material.node_tree.nodes:
            if node.type != 'TEX_IMAGE' or not node.image or not any(o.is_linked for o in node.outputs):
                continue
            image = node.image
            if image.packed_file or image.source == 'GENERATED':
                _ = image.pixels[0]
                assert image.has_data
                continue
            basename = Path(image.filepath.replace('\\', '/')).name
            matches = list(root.rglob(basename))
            assert matches, f'Missing original texture: {basename}'
            image.filepath = str(matches[0])
            image.reload()
            _ = image.pixels[0]
            assert image.has_data
            image.pack()
            notes.append('Relinked original ' + basename)
    return notes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--jobs', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    helpers = helper()
    atlas = helpers.atlas_module()
    records = []
    for job in json.loads(args.jobs.read_text()):
        source = Path(job['source'])
        load(source)
        meshes = [bpy.data.objects[n] for n in job['objects']] if 'objects' in job else [o for o in bpy.data.objects if o.type == 'MESH']
        extraction = None
        if 'component_world_x_min' in job:
            assert len(meshes) == 1
            obj = meshes[0]
            selected = [(obj.matrix_world @ v.co).x >= job['component_world_x_min'] for v in obj.data.vertices]
            assert any(selected) and not all(selected)
            assert all(selected[e.vertices[0]] == selected[e.vertices[1]] for e in obj.data.edges), 'Selection would cut through a connected source component'
            extraction = dict(original_vertices=len(obj.data.vertices), kept_vertices=sum(selected),
                              method='Entire disconnected source components, not a geometric cut')
            obj.data = obj.data.copy()
            mesh = bmesh.new()
            mesh.from_mesh(obj.data)
            mesh.verts.ensure_lookup_table()
            bmesh.ops.delete(mesh, geom=[v for v in mesh.verts if not selected[v.index]], context='VERTS')
            mesh.to_mesh(obj.data)
            mesh.free()
            assert len(obj.data.vertices) == extraction['kept_vertices']
        original_matrices = {o: o.matrix_world.copy() for o in meshes}
        points = np.array([tuple(o.matrix_world @ v.co) for o in meshes for v in o.data.vertices])
        geometry_hashes = {o.name: hashlib.sha256(np.array([tuple(v.co) for v in o.data.vertices], dtype='<f4').tobytes()).hexdigest() for o in meshes}
        for obj in meshes:
            if job.get('freeze_channels'):
                obj.animation_data_clear()
                obj.constraints.clear()
                obj.delta_location = (0, 0, 0)
                obj.delta_rotation_euler = (0, 0, 0)
                obj.delta_rotation_quaternion = (1, 0, 0, 0)
                obj.delta_scale = (1, 1, 1)
            obj.parent = None
            obj.matrix_world = original_matrices[obj]
        bpy.context.view_layer.update()
        for obj in list(bpy.data.objects):
            if obj not in meshes:
                bpy.data.objects.remove(obj, do_unlink=True)
        actual = np.array([tuple(o.matrix_world @ v.co) for o in meshes for v in o.data.vertices])
        assert np.max(np.abs(actual - points)) < 1e-5, 'Parent removal changed the source frame'
        root = Path(job.get('textures_root', str(source.parent)))
        notes = []
        if job.get('neutral'):
            for material in {m for o in meshes for m in o.data.materials if m}:
                helpers.reset(material, color=(.45, .45, .45, 1))
            notes.append('Neutral geometry-only inspection; not an authored color preview.')
        if job.get('maps') or job.get('material_maps'):
            for material in {m for o in meshes for m in o.data.materials if m}:
                helpers.reset(material, color=(.5, .5, .5, 1))
                mapping = job.get('maps') or job['material_maps'][material.name.replace(' ', '_')]
                for socket, name in mapping.items():
                    path = root / name
                    assert path.is_file(), path
                    helpers.tex(material, path, socket, socket != 'Base Color')
                if job.get('gloss'):
                    invert_gloss(material)
            notes.append('Supplied maps reconstructed in Principled shader; original board geometry and UV unchanged.')
        notes.extend(relink_original(meshes, root))
        rotation = original_matrices[meshes[0]].to_3x3().normalized().inverted() if job['rotation'] == 'OBJECT_LOCAL' else Matrix(job['rotation'])
        assert abs(rotation.determinant() - 1) < 1e-6
        transformed = points @ np.array(rotation).T
        span = np.ptp(transformed, axis=0)
        height = max(span[0], span[2])
        center = Vector((transformed.min(axis=0) + transformed.max(axis=0)) / 2)
        transform = Matrix.Scale(1 / height, 4) @ Matrix.Translation(-center) @ rotation.to_4x4()
        for obj in meshes:
            obj.matrix_world = transform @ obj.matrix_world
            obj.hide_render = obj.hide_viewport = False
            obj.hide_set(False)
        cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text())
        cfg['render']['threads'] = 6
        cfg['render']['persistent_data'] = False
        cfg['lighting']['target_m'] = [0, 0, 0]
        atlas.setup_render(cfg, 32)
        atlas.setup_lights(cfg, cfg['lighting']['preset'])
        for role in ('key', 'fill'):
            light = bpy.data.objects[f'Sprite_{role.title()}']
            light.location *= .5
            light.data.size *= .5
            light.data.energy *= .25
        bpy.context.view_layer.update()
        light_matrices = {bpy.data.objects[f'Sprite_{role.title()}']: bpy.data.objects[f'Sprite_{role.title()}'].matrix_world.copy() for role in ('key', 'fill')}
        bpy.context.scene.render.resolution_percentage = 100
        for label, angle in [('front', 0), ('back', 180), ('profile', 90), ('oblique', 40)]:
            # A source catalogue needs equally lit rear straps; this is not the fixed game light pass.
            light_turn = Matrix.Rotation(math.radians(angle), 4, 'Z')
            for light, original in light_matrices.items():
                light.matrix_world = light_turn @ original
            helpers.camera((0, 0, 0), math.radians(angle), 3, 1.45, (430, 540))
            bpy.context.scene.render.filepath = str(args.out / f"{job['id']}_{label}.png")
            bpy.ops.render.render(write_still=True)
        for obj in meshes:
            assert hashlib.sha256(np.array([tuple(v.co) for v in obj.data.vertices], dtype='<f4').tobytes()).hexdigest() == geometry_hashes[obj.name]
        # Imported, now-unused image datablocks can retain nonexistent author-drive paths.
        # Purge only the isolated review copy before packing its actual used textures.
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        saved = args.out / f"{job['id']}_source_review.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
        records.append(dict(id=job['id'], source_name=source.name,
            source_sha256=hashlib.file_digest(source.open('rb'), 'sha256').hexdigest(),
            review_sha256=hashlib.file_digest(saved.open('rb'), 'sha256').hexdigest(),
            objects=[o.name for o in meshes], source_bounds=[points.min(axis=0).tolist(), points.max(axis=0).tolist()],
            vertices=sum(len(o.data.vertices) for o in meshes), geometry_sha256=geometry_hashes,
            geometry_changed=False, notes=notes, original_front=job.get('front_proof', 'Awaiting visual orientation review'),
            disconnected_component_extraction=extraction,
            frame=bpy.context.scene.frame_current, samples=32, renderer='CYCLES',
            lighting='Native hoplite-b directions and energies, camera-relative for source catalogue only',
            views=['front', 'back', 'profile', 'oblique']))
        (args.out / 'render_receipt.json').write_text(json.dumps(records, indent=2) + '\n')
        print('RENDER COMPLETE', job['id'], flush=True)


if __name__ == '__main__':
    main()
