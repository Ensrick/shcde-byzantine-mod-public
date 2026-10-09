"""Before/after isolation through one fixed baseline transform, never rescaled to fit."""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
spec = importlib.util.spec_from_file_location('r5_sword_helpers', HERE.parent / 'sword_options_r1/render.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.baseline), load_ui=False, use_scripts=False)
    bpy.context.scene.frame_set(270)
    blade_name = json.loads((args.baseline.parent / 'fit.json').read_text())['sword_objects'][0]
    baseline_blade = bpy.data.objects[blade_name].matrix_world.copy()
    with bpy.data.libraries.load(str(args.original), link=False) as (_, loaded):
        loaded.objects = ['Blade_low']
    reference = loaded.objects[0]
    bpy.context.scene.collection.objects.link(reference)
    bpy.context.view_layer.update()
    transform = reference.matrix_world @ baseline_blade.inverted()
    for tag, source in [('before', args.baseline), ('after', args.candidate)]:
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
        bpy.context.scene.frame_set(270)
        names = json.loads((source.parent / 'fit.json').read_text())['sword_objects']
        pieces = [bpy.data.objects[n] for n in names]
        matrices = {o: o.matrix_world.copy() for o in pieces}
        for obj in pieces:
            obj.parent = None
            obj.animation_data_clear()
            obj.constraints.clear()
            obj.delta_location = obj.delta_rotation_euler = (0, 0, 0)
            obj.delta_rotation_quaternion = (1, 0, 0, 0)
            obj.delta_scale = (1, 1, 1)
            obj.matrix_world = transform @ matrices[obj]
        for obj in list(bpy.data.objects):
            if obj not in pieces:
                bpy.data.objects.remove(obj, do_unlink=True)
        bpy.context.view_layer.update()
        cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text())
        cfg['render']['threads'] = 6
        cfg['render']['persistent_data'] = False
        cfg['lighting']['target_m'] = [0, 0, 0]
        atlas = helpers.atlas_module()
        atlas.setup_render(cfg, 32)
        atlas.setup_lights(cfg, cfg['lighting']['preset'])
        for role in ('key', 'fill'):
            light = bpy.data.objects[f'Sprite_{role.title()}']
            light.location *= .5
            light.data.size *= .5
            light.data.energy *= .25
        for label, target, angle, scale, size in [('full', (0, 0, -.02), 12, 1.65, (500, 800)),
                                               ('hilt', (0, 0, -.425), 25, .46, (600, 600))]:
            helpers.camera(target, math.radians(angle), 3, scale, size)
            bpy.context.scene.render.filepath = str(args.out / (tag + '_' + label + '.png'))
            bpy.ops.render.render(write_still=True)
    (args.out / 'render.json').write_text(json.dumps(dict(frame=270, samples=32, renderer='CYCLES',
        comparison_transform=[list(row) for row in transform], fixed_camera_scales=[1.65, .46],
        individual_normalization=False, lighting='native hoplite preset'), indent=2) + '\n')


if __name__ == '__main__':
    main()
