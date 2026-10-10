"""Native R15/R16 red comparison; dark backgrounds are compositing, not lighting."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'cloth_colour_r15'))
import render as prior


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def select(mat, rgb, red_gain):
    prior.recipe.select(mat, rgb)
    if prior.recipe.profile(rgb)['red']:
        mat.node_tree.nodes['R15 | selected native dye gain'].outputs[0].default_value = red_gain


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads(a.source.with_name('material.json').read_text())
    bake = json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source) == receipt['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(bake['start'])
    prior.trim_render_scene(scene)
    cfg = json.loads((HERE.parents[1]/'hoplite/sprites/sprite_config.json').read_text())
    cfg['render'].update(threads=2, persistent_data=False)
    for role in ('key', 'fill'):
        light = cfg['lighting']['presets'][cfg['lighting']['preset']][role]
        light['offset_m'] = [v*2.5 for v in light['offset_m']]
        light['size_m'] *= 2.5
        light['energy_w'] *= 6.25
    cfg['lighting']['target_m'] = [0, 0, 2.1]
    prior.atlas.setup_render(cfg, 32)
    prior.atlas.setup_lights(cfg, cfg['lighting']['preset'])
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    assert any(device.use for device in prefs.devices)
    scene.cycles.device = 'GPU'
    scene.render.resolution_x, scene.render.resolution_y = 480, 576
    scene.render.resolution_percentage = 100
    scene.render.dither_intensity = 0
    scene.cycles.seed = 0
    scene.cycles.use_adaptive_sampling = False
    camera = bpy.data.objects.new('R16 matched review', bpy.data.cameras.new('R16 fixed camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 8.8
    views = dict(front=(0, .15), right=(270, .15), quarter=(45, .15), rear=(180, .15),
        game=(315, math.tan(math.radians(cfg['camera']['elevation_deg']))))
    visible = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
    after = {o.name: list(o.data.materials) for o in visible}
    before = {name: list(mats) for name, mats in after.items()}
    palette = json.loads(prior.recipe.PALETTE.read_text())['colours']
    rgb = next(c['rgb'] for c in palette if c['index'] == 1)
    # Exercise actual RGB selection on native candidate shaders. Non-red/black
    # profiles must have exactly the inherited gains, not the brighter red gain.
    profile_checks = []
    for c in palette:
        for name, target in receipt['targets'].items():
            mat = after[name][target['slot']]
            select(mat, c['rgb'], receipt['red_gain_after'])
            profile = prior.recipe.profile(c['rgb'])
            expected = (prior.recipe.linear(.13)/prior.recipe.linear(.32) if profile['black']
                else receipt['red_gain_after'] if profile['red'] else 1)
            actual = mat.node_tree.nodes['R15 | selected native dye gain'].outputs[0].default_value
            assert abs(expected-actual) < 1e-6
            profile_checks.append(dict(index=c['index'], role=target['role'], gain=actual))
    roles = {name: target['role'] for name, target in receipt['targets'].items()}
    for name, target in receipt['targets'].items():
        before[name][target['slot']] = bpy.data.materials[target['original']]
        select(before[name][target['slot']], rgb, receipt['red_gain_before'])
        select(after[name][target['slot']], rgb, receipt['red_gain_after'])
    masks = {(mat.name, kind): prior.mask_copy(mat, roles.get(name, 'other') if kind == 'roles' else None)
        for name, mats in after.items() for mat in mats for kind in ('mask', 'roles')}
    garments = [bpy.data.objects[g['display']] for g in bake['garments']]
    outputs = []
    for variant, slots in (('before', before), ('after', after)):
        for state in ('clothed', 'bare'):
            for obj in garments:
                obj.hide_render = state == 'bare'
            for kind in ('neutral', 'mask', 'roles') if variant == 'after' else ('neutral',):
                for obj in visible:
                    for slot, mat in zip(obj.material_slots, slots[obj.name]):
                        slot.material = mat if kind == 'neutral' else masks[mat.name, kind]
                scene.cycles.use_denoising = kind == 'neutral'
                for view, (degrees, elevation) in views.items():
                    angle = math.radians(degrees)
                    direction = Vector((math.sin(angle), -math.cos(angle), elevation)).normalized()
                    camera.location = Vector((0, -.25, 2.7))+direction*16
                    camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
                    path = a.out/f'{variant}_{state}_{kind}_{view}.png'
                    scene.render.filepath = str(path)
                    bpy.ops.render.render(write_still=True)
                    outputs.append(dict(path=str(path), sha256=sha(path)))
                print('R16 RENDERED', variant, state, kind, flush=True)
    (a.out/'render.json').write_text(json.dumps(dict(candidate_sha256=sha(a.source), frame=bake['start'],
        files=outputs, views=list(views), palette_sha256=sha(prior.recipe.PALETTE), red_rgb=rgb,
        samples=32, dimensions=[480, 576], lighting=cfg['lighting'], profile_checks=profile_checks,
        matched_cameras_frame_lighting=True, background_changes_lighting=False), indent=2)+'\n')
    print('R16 NATIVE REVIEW COMPLETE', len(outputs), flush=True)


if __name__ == '__main__':
    main()
