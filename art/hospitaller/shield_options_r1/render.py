"""Original downloaded shield geometry and real rear handles, fixed atlas lighting."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
from inventory_blender import load
sys.path.insert(0, str(HERE.parent / 'sword_options_r1'))
from render import atlas_module, tex, reset, camera


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    atlas = atlas_module()
    records = []
    for key in ('H', 'K', 'T'):
        source = load(args.root / key)
        selected = {'H': ['Heater shield'], 'K': ['Circle'],
                    'T': ['Main_Low', 'Diff_Low', 'Belts_Low', 'Rivets_Low.001']}[key]
        meshes = [bpy.data.objects[name] for name in selected]
        bpy.context.view_layer.update()
        world_matrices = {o.name: o.matrix_world.copy() for o in meshes}
        for o in meshes:
            o.parent = None
            o.matrix_world = world_matrices[o.name]
        bpy.context.view_layer.update()
        for obj in list(bpy.data.objects):
            if obj not in meshes:
                bpy.data.objects.remove(obj, do_unlink=True)
        notes = []
        if key == 'H':
            for image in bpy.data.images:
                matches = list((args.root / key).rglob(image.name))
                if matches:
                    image.filepath = str(matches[0])
                    image.reload()
                    _ = image.pixels[0]
                    assert image.has_data, image.name
            notes.append('Original Blender shader and supplied Shields1 textures; missing external paths restored.')
        elif key == 'K':
            for m in bpy.data.materials:
                if not m.users:
                    continue
                reset(m)
                stem = m.name.replace(' ', '_')
                for suffix, socket in [('albedo', 'Base Color'), ('metallic', 'Metallic'),
                                       ('roughness', 'Roughness'), ('normal', 'Normal')]:
                    ext = 'png' if suffix == 'normal' else 'jpg'
                    tex(m, args.root / key / 'textures' / f'{stem}_{suffix}.{ext}', socket, suffix != 'albedo')
            notes.append('Original named albedo/metallic/roughness/normal maps relinked; no repaint or geometry changes.')
        else:
            # No authored albedo was supplied. A neutral source proof is not a finished Crusader repaint.
            for m in bpy.data.materials:
                if m.users:
                    reset(m, color=(.32, .32, .32, 1))
                    tex(m, args.root / key / 'textures' / 'ShieldNormal.png', 'Normal')
                    tex(m, args.root / key / 'textures' / 'ShieldAO.png', 'Base Color', False)
            notes.append('Source supplied AO/normal only; neutral AO geometry proof, not authored color or finished repaint.')
        for m in bpy.data.materials:
            if not m.users or not m.use_nodes:
                continue
            for node in m.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image:
                    image = node.image
                    assert Path(bpy.path.abspath(image.filepath)).is_file(), image.filepath
                    _ = image.pixels[0]
                    assert image.has_data and image.size[0] > 0, image.name
                    image.pack()
        bpy.context.view_layer.update()
        points = np.array([tuple(o.matrix_world @ v.co) for o in meshes for v in o.data.vertices])
        imported_bounds = next(r for r in json.loads((args.root / 'objects.json').read_text()) if r['id'] == key)
        inspected = [r for r in imported_bounds['objects'] if r['name'] in selected]
        expected_lo = np.min([r['minimum'] for r in inspected], axis=0)
        expected_hi = np.max([r['maximum'] for r in inspected], axis=0)
        assert np.max(np.abs(points.min(axis=0) - expected_lo)) < 1e-5
        assert np.max(np.abs(points.max(axis=0) - expected_hi)) < 1e-5, 'Removing unrelated parents must preserve source frame'
        rotation = Matrix(((0, 1, 0), (-1, 0, 0), (0, 0, 1))) if key == 'K' else Matrix.Identity(3)
        transformed = points @ np.array(rotation).T
        bounds = [points.min(axis=0).tolist(), points.max(axis=0).tolist()]
        height = np.ptp(transformed[:, 2])
        center = Vector((transformed.min(axis=0) + transformed.max(axis=0)) / 2)
        matrix = Matrix.Scale(1 / height, 4) @ Matrix.Translation(-center) @ rotation.to_4x4()
        for o in meshes:
            o.matrix_world = matrix @ o.matrix_world
            o.hide_render = o.hide_viewport = False
            o.hide_set(False)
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
        for label, angle in [('front', 0), ('back', 180), ('side', 90), ('oblique', 40)]:
            camera((0, 0, 0), math.radians(angle), 3, 1.15, (340, 430))
            bpy.context.scene.render.filepath = str(args.out / f'{key}_{label}.png')
            bpy.ops.render.render(write_still=True)
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        saved = args.out / f'{key}_source_review.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
        records.append(dict(id=key, source_file=source.name, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                            candidate_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
                            objects=selected, vertices=sum(len(o.data.vertices) for o in meshes),
                            source_bounds=bounds, display_height=1, source_front='+X' if key == 'K' else '-Y',
                            front_proof='Source front boss/face versus actual rear pad and straps',
                            geometry_changes=0, notes=notes,
                            views=['front', 'back', 'side', 'oblique'], renderer='CYCLES', samples=32,
                            purpose='Local source review only; no shield selected/fitted/repainted or distributed'))
        print('SHIELD REVIEW', key, flush=True)
    (args.out / 'render.json').write_text(json.dumps(records, indent=2) + '\n')


if __name__ == '__main__':
    main()
