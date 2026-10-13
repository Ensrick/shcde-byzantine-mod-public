"""Rerender one failed black frame from exact native data; no raster repair/save."""
from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN / 'media_gpu_v2'))
import media_common as mc
import render as original
import cloth_preview

inputs = mc.candidate_inputs(Path(bpy.data.filepath))
mc.check_executables(blender=True)
mc.check_dependencies()
cape, replay = original.replay_check(inputs)
folder = mc.ROOT / 'repair_frame354_v2'
folder.mkdir(exist_ok=False)
intent = mc.read_json(mc.ROOT / 'media_gpu_v2/review__rear/intent.json')
source_image = mc.ROOT / 'media_gpu_v2/review__rear/rear_walk/057.png'
source_receipt = mc.ROOT / 'media_gpu_v2/review__rear/render.json'
assert mc.sha(source_image) == '6ebb15a8261cfa2cab0ed6141401d47689772c9a21278d65add2fa6ae13c2a2e'
sys.path[:0] = [str(mc.REPO / 'art/tools'), str(mc.REPO / 'art/hoplite/sprites'),
               str(mc.REPO / 'art/lord/varangian_base')]
import gear_kit as gk
import render_sprites as rs
import game_team_tint

cfg = mc.read_json(mc.REPO / 'art/hoplite/sprites/sprite_config.json')
scene = bpy.context.scene
rs.setup_render(cfg, intent['cycles_samples'])
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'CUDA'
prefs.get_devices()
devices = []
for device in prefs.devices:
    device.use = device.type == 'CUDA'
    if device.use:
        devices.append(device.name)
assert devices == intent['gpu_devices']
scene.cycles.device = 'GPU'
lights = rs.setup_lights(cfg, cfg['lighting']['preset'])
assert lights == intent['lights']
original_slots = [(slot, slot.link, slot.material) for slot in cape.material_slots]
game_team_tint.apply(1)
for slot, link, material in original_slots:
    if slot.link == 'OBJECT':
        slot.material = material
    slot.link = link
    assert slot.material is material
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
camera = gk.ensure_camera('R36 rear')
target = Vector(intent['target'])
camera.location = target + Vector(intent['camera_direction'])
camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.ortho_scale = intent['ortho_scale']
scene.frame_set(354)
bpy.context.view_layer.update()
preview, token = cloth_preview.apply([mc.CAPE], player=1)
image_path = folder / '057.png'
try:
    gk.render_png(camera, image_path, mc.SIZE)
    image_receipt = mc.validate_png(image_path, inputs['source'], 'rear', 354, mc.SIZE, 8)
finally:
    cleanup = cloth_preview.restore(token)
mc.verify_inputs(inputs)
receipt = dict(inputs, original_manifest_sha256=mc.sha(source_receipt),
               rejected_image_sha256=mc.sha(source_image), repaired_image=str(image_path),
               image=image_receipt, renderer_sha256=mc.sha(Path(__file__)),
               inherited_render_intent_sha256=mc.sha(mc.ROOT / 'media_gpu_v2/review__rear/intent.json'),
               original_recipes=mc.recipe_hashes(), native_replay_check=replay,
               frame=354, video_index=57, preview_material=preview, cleanup=cleanup,
               native_saves=0, raster_edits=0, pixel_review='PENDING')
mc.write_new_json(folder / 'receipt.json', receipt)
print('## R36 fresh native354 frame rendered', image_receipt['sha256'], flush=True)
