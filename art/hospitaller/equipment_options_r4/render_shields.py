"""Fresh-open all 36 selections and four-way source-preserving shield review."""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
import shields
sys.path.insert(0, str(HERE.parent / 'sword_options_r1'))
spec = importlib.util.spec_from_file_location('r4_shield_render_helpers', HERE.parent / 'sword_options_r1/render.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--extra-only', action='store_true')
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    atlas = helpers.atlas_module()
    cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text())
    cfg['render']['threads'] = 6
    cfg['render']['persistent_data'] = False
    cfg['lighting']['target_m'] = [0, 0, 0]
    atlas.setup_render(cfg, 24)
    atlas.setup_lights(cfg, cfg['lighting']['preset'])
    lights = {}
    for role in ('key', 'fill'):
        light = bpy.data.objects[f'Sprite_{role.title()}']
        light.location *= .5
        light.data.size *= .5
        light.data.energy *= .25
    bpy.context.view_layer.update()
    for role in ('key', 'fill'):
        light = bpy.data.objects[f'Sprite_{role.title()}']
        lights[light] = light.matrix_world.copy()
    scene = bpy.context.scene
    bank = json.loads(scene['r4_shield_bank'])
    base_materials = {m.name: m for m in list(bpy.data.materials)}
    masks = {}
    for name, mat in base_materials.items():
        copy = mat.copy()
        output = next(n for n in copy.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        emission = copy.node_tree.nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value = (0, 0, 0, 1)
        if copy.get('r11_team_mask_node'):
            copy.node_tree.links.new(copy.node_tree.nodes[copy['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
        copy.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
        masks[name] = copy
    records = []
    for shape in bank['shapes']:
        for key in ([] if args.extra_only else bank['materials']):
            cross, pattern = key.split('/')
            shields.select(scene, shape, cross, pattern)
            expected = set(bank['shapes'][shape]['objects'])
            assert {o.name for o in scene.objects if o.type == 'MESH' and not o.hide_render} == expected
            board = bpy.data.objects[bank['shapes'][shape]['board']]
            slot = bank['shapes'][shape]['paint_slot']
            original = board.data.materials[slot]
            originals = {o: list(o.data.materials) for o in scene.objects if o.type == 'MESH' and not o.hide_render}
            label = shape + '_' + cross + '_' + pattern
            for stage in ('neutral', 'mask'):
                if stage == 'mask':
                    for obj in scene.objects:
                        if obj.type != 'MESH' or obj.hide_render:
                            continue
                        for m in obj.material_slots:
                            if m.material and m.material.name in masks:
                                m.material = masks[m.material.name]
                    scene.cycles.use_denoising = False
                else:
                    scene.cycles.use_denoising = True
                for light, matrix in lights.items():
                    light.matrix_world = matrix
                helpers.camera((0, 0, 0), 0, 3, 1.45, (350, 440))
                scene.render.filepath = str(args.out / (label + '_' + stage + '.png'))
                bpy.ops.render.render(write_still=True)
                for obj, material_slots in originals.items():
                    for index, material in enumerate(material_slots):
                        obj.data.materials[index] = material
            records.append(dict(shape=shape, cross=cross, pattern=pattern, visible_objects=sorted(expected)))
        shields.select(scene, shape, 'hospitaller', 'white_on_team')
        for label, degrees in [('back', 180), ('profile', 90), ('oblique', 40)]:
            angle = math.radians(degrees)
            for light, matrix in lights.items():
                light.matrix_world = Matrix.Rotation(angle, 4, 'Z') @ matrix
            helpers.camera((0, 0, 0), angle, 3, 1.45, (350, 440))
            originals = {o: list(o.data.materials) for o in scene.objects if o.type == 'MESH' and not o.hide_render}
            for stage in ('neutral', 'mask'):
                if stage == 'mask':
                    for obj, slots in originals.items():
                        for index, material in enumerate(slots):
                            obj.data.materials[index] = masks[material.name]
                scene.cycles.use_denoising = stage == 'neutral'
                scene.render.filepath = str(args.out / (shape + '_' + label + '_' + stage + '.png'))
                bpy.ops.render.render(write_still=True)
                for obj, slots in originals.items():
                    for index, material in enumerate(slots):
                        obj.data.materials[index] = material
    (args.out / 'render.json').write_text(json.dumps(dict(selections=records, renderer='CYCLES', samples=24,
        views=['front for all 36 combinations', 'back/profile/oblique for all 4 shapes'],
        paired_masks=True, lighting='Native hoplite-b directions, camera-relative catalogue only'), indent=2) + '\n')


if __name__ == '__main__':
    main()
