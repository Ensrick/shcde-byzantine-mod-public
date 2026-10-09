"""Fixed native sprite lighting, full-body angles, optional unobstructed arm views."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ART = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ART / 'hoplite/sprites'))
import render_sprites as atlas


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--samples', type=int, default=32)
    parser.add_argument('--diagnostic', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(270)
    cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text())
    cfg['render']['threads'] = 6
    cfg['render']['persistent_data'] = False
    for role in ('key', 'fill'):
        light = cfg['lighting']['presets'][cfg['lighting']['preset']][role]
        light['offset_m'] = [v * 2.5 for v in light['offset_m']]
        light['size_m'] *= 2.5
        light['energy_w'] *= 6.25
    cfg['lighting']['target_m'] = [0, 0, 2.1]
    atlas.setup_render(cfg, args.samples)
    atlas.setup_lights(cfg, cfg['lighting']['preset'])
    scene.render.resolution_percentage = 100
    scene.render.dither_intensity = 0
    scene.cycles.seed = 0
    scene.cycles.use_adaptive_sampling = False
    camera = bpy.data.objects.new('R6 fixed review camera', bpy.data.cameras.new('R6 fixed review camera'))
    scene.collection.objects.link(camera)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 7.8
    scene.camera = camera
    if args.diagnostic:
        for obj in scene.objects:
            if 'shield |' in obj.name or 'R6 | settled' in obj.name or 'R6 | fitted static' in obj.name:
                obj.hide_render = True
    visible = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
    base = {o.name: list(o.data.materials) for o in visible}
    masks = {}
    for obj in visible:
        obj.hide_viewport = False
        obj.hide_set(False)
        for material in base[obj.name]:
            if material.name in masks:
                continue
            mask = material.copy()
            nodes, links = mask.node_tree.nodes, mask.node_tree.links
            output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            emission = nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value = (0, 0, 0, 1)
            if mask.get('r11_team_mask_node'):
                links.new(nodes[mask['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
            links.new(emission.outputs[0], output.inputs['Surface'])
            masks[material.name] = mask
    views = [('front', 0), ('right', 270), ('front_left', 45), ('left', 90), ('back', 180)]
    if args.diagnostic:
        views = [('front', 0), ('right', 270), ('oblique', 310)]
    for stage in ('neutral', 'mask'):
        for obj in visible:
            for slot, material in zip(obj.material_slots, base[obj.name]):
                slot.material = masks[material.name] if stage == 'mask' else material
        scene.cycles.use_denoising = stage == 'neutral'
        for name, degrees in views:
            target = Vector((0, 0, 2.3))
            angle = math.radians(degrees)
            direction = Vector((math.sin(angle), -math.cos(angle), .15)).normalized()
            camera.location = target + direction * 16
            camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
            scene.render.resolution_x, scene.render.resolution_y = (520, 620)
            scene.render.filepath = str(args.out / f'{stage}_{name}_270.png')
            bpy.ops.render.render(write_still=True)
            print('RENDERED', stage, name, flush=True)
    (args.out / 'render.json').write_text(json.dumps(dict(
        source_sha256=hashlib.file_digest(args.source.open('rb'), 'sha256').hexdigest(), frame=270,
        renderer='CYCLES', samples=args.samples, lighting=cfg['lighting']['preset'], native_mask=True,
        views=[n for n, _ in views], dimensions=[520, 620], material_edits=False,
        diagnostic=args.diagnostic, complete_action=False), indent=2) + '\n')


if __name__ == '__main__':
    main()
