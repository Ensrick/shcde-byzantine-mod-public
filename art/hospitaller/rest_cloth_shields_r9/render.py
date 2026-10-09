"""Same native atlas lighting, fixed cameras and paired native-team masks."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]/'hoplite/sprites'))
import render_sprites as atlas
from fit_mantle import sha
from shields import select


def main():
    parser = argparse.ArgumentParser()
    for name in ('source', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--samples', type=int, default=32)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.source.parent/'fit.json').read_text())
    assert sha(args.source) == receipt['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(270)
    cfg = json.loads((HERE.parents[1]/'hoplite/sprites/sprite_config.json').read_text())
    cfg['render'].update(threads=6, persistent_data=False)
    for role in ('key', 'fill'):
        light = cfg['lighting']['presets'][cfg['lighting']['preset']][role]
        light['offset_m'] = [v*2.5 for v in light['offset_m']]
        light['size_m'] *= 2.5
        light['energy_w'] *= 6.25
    cfg['lighting']['target_m'] = [0, 0, 2.1]
    atlas.setup_render(cfg, args.samples)
    atlas.setup_lights(cfg, cfg['lighting']['preset'])
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 520, 620
    scene.render.dither_intensity = 0
    scene.cycles.seed = 0
    scene.cycles.use_adaptive_sampling = False
    camera = bpy.data.objects.new('R9 review camera', bpy.data.cameras.new('R9 review camera'))
    scene.collection.objects.link(camera)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 7.8
    scene.camera = camera
    shapes = json.loads(scene['r9_shields'])
    select(scene, 'templar_heater')
    visible = [o for o in scene.objects if o.type == 'MESH' and (not o.hide_render or o.name.startswith(('R9 board |', 'R9 support |')))]
    base = {o.name:list(o.data.materials) for o in visible}
    masks = {}
    for obj in visible:
        for mat in base[obj.name]:
            if mat.name in masks:
                continue
            mask = mat.copy()
            nodes, links = mask.node_tree.nodes, mask.node_tree.links
            output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            emission = nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value = (0, 0, 0, 1)
            if mask.get('r11_team_mask_node'):
                links.new(nodes[mask['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
            links.new(emission.outputs[0], output.inputs['Surface'])
            masks[mat.name] = mask
    views = [('front', 0), ('right', 270), ('front_left', 45), ('left', 90), ('back', 180)]
    for stage in ('neutral', 'mask'):
        for obj in visible:
            for slot, mat in zip(obj.material_slots, base[obj.name]):
                slot.material = masks[mat.name] if stage == 'mask' else mat
        scene.cycles.use_denoising = stage == 'neutral'
        for shape in shapes:
            select(scene, shape)
            folder = args.out/shape
            folder.mkdir(exist_ok=True)
            for name, degrees in views:
                target = Vector((0, 0, 2.3))
                angle = math.radians(degrees)
                direction = Vector((math.sin(angle), -math.cos(angle), .15)).normalized()
                camera.location = target+direction*16
                camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
                scene.render.filepath = str(folder/f'{stage}_{name}_270.png')
                bpy.ops.render.render(write_still=True)
                print('RENDERED', stage, shape, name, flush=True)
    (args.out/'render.json').write_text(json.dumps(dict(source_sha256=sha(args.source),
        shapes=list(shapes), views=[n for n, _ in views], samples=args.samples,
        lighting=cfg['lighting']['preset'], dimensions=[520,620], static_only=True), indent=2)+'\n')


if __name__ == '__main__':
    main()
