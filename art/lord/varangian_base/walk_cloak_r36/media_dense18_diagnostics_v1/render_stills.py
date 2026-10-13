"""Three authorized failed-contact stills; saved native replay only, no full bank/save."""
from pathlib import Path
import importlib.util
import json
import os
import sys
import time
import uuid
import bpy
import numpy as np
from mathutils import Vector

OWN = Path(__file__).resolve().parent
FROZEN = OWN.parent / 'media_dense18_v1'
sys.dont_write_bytecode = True
sys.path.insert(0, str(FROZEN))
import media_common as mc
import render as original
import cloth_preview
import pixel_guard

OUT = mc.ROOT / 'diagnostics_dense18_v1'
REQUESTS = (('rear', 330), ('right_side', 330), ('rear_quarter', 282))
EXPECTED_CANDIDATE = '9e39ac33462566ebcc9eec0c523df6d717d4d0a0e103d5d2f8771ebd7f09af2d'


def main():
    started = time.monotonic()
    print('## R36 diagnostic-only process', os.getpid(), flush=True)
    freeze = mc.read_json(FROZEN / 'FREEZE.json')
    mc.require(mc.recipe_hashes() == freeze['production_recipes'], 'Frozen dense media recipes changed')
    mc.require(Path(bpy.app.binary_path).resolve() == mc.BLENDER.resolve(), 'Wrong Blender executable')
    inputs = mc.candidate_inputs(Path(bpy.data.filepath))
    mc.require(inputs['source_sha256'] == EXPECTED_CANDIDATE, 'Wrong diagnostic candidate')
    mc.check_executables(blender=True)
    deps = mc.check_dependencies()
    profile = deps['render_runtime']
    mc.require(sys.version == profile['python_version'] and mc.sha(sys.executable) == profile['python_sha256'], 'Native Python changed')
    mc.require(np.__version__ == profile['numpy_version'] and mc.sha(np.__file__) == profile['numpy_init_sha256'], 'Native NumPy changed')
    mc.require((importlib.util.find_spec('PIL') is not None) == profile['pillow_available'], 'Native Pillow profile changed')
    OUT.mkdir(exist_ok=False)
    pending_folder = OUT / '_pending'
    pending_folder.mkdir()
    cape, replay = original.replay_check(inputs)
    sys.path[:0] = [str(mc.REPO / 'art/tools'), str(mc.REPO / 'art/hoplite/sprites'), str(mc.REPO / 'art/lord/varangian_base')]
    import gear_kit as gk
    import render_sprites as rs
    import game_team_tint
    scene = bpy.context.scene
    original_slots = [(slot, slot.link, slot.material) for slot in cape.material_slots]
    mc.require(original_slots and all(link == 'DATA' and material.name == cloth_preview.SOURCE_MATERIAL for _, link, material in original_slots), 'Wrong native cape ownership')
    original_data = tuple(cape.data.materials)
    protected = [(ob, index, slot.link, slot.material) for ob in bpy.data.objects if ob.type == 'MESH' and ob != cape
                 for index, slot in enumerate(ob.material_slots)
                 if not slot.material or not (slot.material.get('team_colour') or slot.material.get('lord_team_colour'))]
    mc.require(any(mat and mat.name.startswith('Lord_R33_Purple_') for _, _, _, mat in protected), 'No protected purple slots')
    mc.require(any(mat and mat.name == 'Lord_R34_Gold_Boot_Splints' for _, _, _, mat in protected), 'No protected gold slots')

    def protect():
        for ob, index, link, material in protected:
            slot = ob.material_slots[index]
            mc.require(slot.link == link and slot.material is material, 'Protected material slot changed: ' + ob.name)
        mc.require(tuple(cape.data.materials) == original_data, 'Native cape DATA materials changed')

    def restore_cape():
        for slot, link, material in original_slots:
            if slot.link == 'OBJECT':
                slot.material = material
            slot.link = link
            mc.require(slot.material is material, 'Original cape material failed restoration')
        protect()

    cfg = mc.read_json(mc.REPO / 'art/hoplite/sprites/sprite_config.json')
    rs.setup_render(cfg, 16)
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    devices = []
    for device in prefs.devices:
        device.use = device.type == 'CUDA'
        if device.use:
            devices.append(device.name)
    mc.require(devices and all('3080 Ti' in name for name in devices), 'Expected CUDA GPU unavailable')
    scene.cycles.device = 'GPU'
    lights = rs.setup_lights(cfg, cfg['lighting']['preset'])
    reference_lights = mc.read_json(mc.ROOT / 'media_gpu_v2/review__rear/intent.json')['lights']
    mc.require(lights == reference_lights, 'Production preview lights changed')
    game_team_tint.apply(1)
    restore_cape()
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPTIX'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 0
    scene.render.use_persistent_data = True
    scene.render.film_transparent = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.fps = 60
    scene.render.use_stamp = False
    scene.render.use_stamp_filename = scene.render.use_stamp_frame = scene.render.use_stamp_camera = True
    target = Vector((0, -.04, 1.02))
    settings = {'dimensions': list(mc.STILL_SIZE), 'cycles_samples': 16, 'threads': 2, 'fixed_seed': 0,
                'cycles_device': 'CUDA GPU', 'gpu_devices': devices, 'denoiser': 'OPTIX GPU',
                'persistent_data': True, 'ortho_scale': 2.05, 'target': list(target), 'lights': lights}
    intent = dict(inputs, diagnostic_recipe_sha256=mc.sha(Path(__file__)), frozen_dense_media_sha256=mc.sha(FROZEN / 'FREEZE.json'),
                  production_recipes=mc.recipe_hashes(), dependencies=deps, replay_check=replay, settings=settings,
                  requests=[{'view': v, 'saved_scene_actor_frame': f, 'actual_raw_simulation_frame': inputs['native_review_frames'][0] + f - 240} for v, f in REQUESTS],
                  protected_material_slots=len(protected), native_saves=0, raw_or_native_edits=0, full_bank_renders=0,
                  purpose='Appearance inspection of failed neck/shoulder contact phases; contact remains RED; no acceptance')
    mc.write_new_json(OUT / 'INTENT.json', intent)
    preview, token = cloth_preview.apply([mc.CAPE], player=1)
    files = {}
    try:
        for view, frame in REQUESTS:
            mc.require(time.monotonic() - started < 150, 'Bounded diagnostic time exhausted before next render')
            camera = gk.ensure_camera('R36 ' + view)
            camera.location = target + Vector(mc.VIEWS[view])
            camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
            camera.data.ortho_scale = 2.05
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            protect()
            scene.cycles.samples = 16
            raw_frame = inputs['native_review_frames'][0] + frame - 240
            name = f'{view}_scene{frame}_raw{raw_frame}.png'
            path = OUT / name
            pending = pending_folder / (uuid.uuid4().hex + '_' + name)
            gk.render_png(camera, pending, mc.STILL_SIZE)
            checked = mc.validate_png(pending, inputs['source'], view, frame, mc.STILL_SIZE, 16)
            try:
                checked_pixels = pixel_guard.blender_png(pending, mc.STILL_SIZE)
            except pixel_guard.PixelRefusal as failure:
                mc.write_new_json(pending.with_suffix('.pixel_refused.json'), {'pending': str(pending), 'sha256': mc.sha(pending), 'pixel_guard': failure.record})
                raise
            row = dict(checked, pixel_guard=checked_pixels, view=view, saved_scene_actor_frame=frame,
                       actual_raw_simulation_frame=raw_frame, camera_direction=list(mc.VIEWS[view]),
                       intent_sha256=mc.sha(OUT / 'INTENT.json'), pending=str(pending), native_saves=0)
            mc.write_new_json(OUT / (name + '.json'), row)
            mc.require(not path.exists(), 'Never overwrite diagnostic image')
            pending.rename(path)
            files[name] = row
            print('## R36 actual failed-contact still rendered', name, 'seconds', round(time.monotonic() - started, 2), flush=True)
    finally:
        cleanup = cloth_preview.restore(token)
        restore_cape()
    mc.verify_inputs(inputs)
    receipt = dict(intent, files=files, preview_material=preview, cleanup=cleanup,
                   elapsed_s=time.monotonic() - started, status='THREE ACTUAL DIAGNOSTIC STILLS; PIXEL REVIEW PENDING',
                   limits='Failed native contact candidate remains RED; actual39.502mm seam OPEN. Stills do not prove clearance/naturality/loop/author acceptance.')
    mc.write_new_json(OUT / 'RECEIPT.json', receipt)
    print('## R36 diagnostic-only stills complete', OUT, flush=True)


if __name__ == '__main__':
    main()
