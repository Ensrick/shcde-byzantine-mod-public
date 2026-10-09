"""Complaint-focused matched grip views; cloak/mantle/shield hidden only for this diagnostic."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(ART / 'hoplite/sprites'))
import render_sprites as atlas


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source))
    scene = bpy.context.scene
    scene.frame_set(270)
    cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text())
    cfg['render']['threads'] = 6
    cfg['render']['persistent_data'] = False
    lights = cfg['lighting']['presets'][cfg['lighting']['preset']]
    for role in ('key','fill'):
        lights[role]['offset_m'] = [v * 2.5 for v in lights[role]['offset_m']]
        lights[role]['size_m'] *= 2.5
        lights[role]['energy_w'] *= 6.25
    cfg['lighting']['target_m'] = [0,0,2.1]
    atlas.setup_render(cfg,32)
    atlas.setup_lights(cfg,cfg['lighting']['preset'])
    hidden = []
    for obj in scene.objects:
        if not obj.hide_render and ('frozen native display' in obj.name or 'heater' in obj.name.lower()):
            obj.hide_render = True
            hidden.append(obj.name)
    camera = bpy.data.objects.new('R3 diagnostic camera',bpy.data.cameras.new('R3 diagnostic camera'))
    scene.collection.objects.link(camera)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = .95
    scene.camera = camera
    scene.render.resolution_x,scene.render.resolution_y = 520,430
    target = scene.objects['Templar'].matrix_world @ scene.objects['Templar'].pose.bones['mixamorig:RightHand'].head
    target += Vector((0,0,-.05))
    for label,degrees in [('right',270),('front',0),('oblique',310)]:
        angle = math.radians(degrees)
        direction = Vector((math.sin(angle),-math.cos(angle),.2)).normalized()
        camera.location = target + direction * 12
        camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = str(args.out / f'{label}.png')
        bpy.ops.render.render(write_still=True)
    receipt = dict(source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
                   diagnostic_only=True, frame=270, hidden_for_diagnostic=hidden,
                   body_and_hand_hidden=False, views=['right','front','oblique'],renderer='CYCLES',samples=32,
                   lighting=cfg['lighting']['preset'],material_changes=False)
    (args.out / 'render.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    main()
