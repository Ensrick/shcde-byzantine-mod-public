"""Isolated hybrid-sword proof, using the established catalogue light setup."""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'sword_options_r1'))
spec = importlib.util.spec_from_file_location('r4_sword_render_helpers', HERE.parent / 'sword_options_r1/render.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--original', type=Path, help='Original isolated assembly, when source is the fitted character')
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    if args.original:
        scene = bpy.context.scene
        scene.frame_set(270)
        names = json.loads((args.source.parent / 'fit.json').read_text())['sword_objects']
        pieces = [bpy.data.objects[n] for n in names]
        matrices = {o: o.matrix_world.copy() for o in pieces}
        with bpy.data.libraries.load(str(args.original), link=False) as (available, loaded):
            loaded.objects = ['Blade_low']
        reference = loaded.objects[0]
        scene.collection.objects.link(reference)
        bpy.context.view_layer.update()
        transform = reference.matrix_world @ matrices[pieces[0]].inverted()
        for obj in pieces:
            obj.animation_data_clear()
            obj.constraints.clear()
            obj.parent = None
            obj.matrix_world = transform @ matrices[obj]
        for obj in list(bpy.data.objects):
            if obj not in pieces:
                bpy.data.objects.remove(obj, do_unlink=True)
        bpy.context.view_layer.update()
    atlas = helpers.atlas_module()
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
    for label, target, angle, scale, size in [('full', (0, 0, -.02), 12, 1.25, (500, 800)),
                                              ('hilt', (0, 0, -.425), 25, .34, (700, 700))]:
        helpers.camera(target, math.radians(angle), 3, scale, size)
        bpy.context.scene.render.filepath = str(args.out / ('hybrid_' + label + '.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
