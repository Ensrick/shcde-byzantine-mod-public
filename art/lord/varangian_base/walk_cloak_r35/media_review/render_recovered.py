"""Four-view complete R35 cloth walk; render-only tint copies, never scene saves."""
import bpy
import sys
import json
from pathlib import Path
from mathutils import Vector

own = Path(__file__).resolve().parent
sys.path.insert(0, str(own))
from media_common import (REPO, ROOT, VIEWS, FRAMES, SIZE, STILL_SIZE, FPS,
                          SECONDS, CAPE, ACTOR_SHA256, sha, read_json)

source = Path(bpy.data.filepath).resolve()
assert source.is_relative_to(ROOT.resolve()), 'Candidate outside declared R35 root'
build_path = source.parent / 'build.json'
build = read_json(build_path)
assert Path(build['candidate']).resolve() == source
assert sha(source) == build['candidate_sha256'], 'Candidate changed after native solve'
assert build['source_sha256'] == ACTOR_SHA256, 'Unapproved actor source'
assert build['native_steps'] == 301 and build['warmup_frames'] == 120
assert build['native_review_frames'] == [120, 240]
assert build['review_frames'] == [240, 360] and build['fps'] == 60
assert build['replay_object'] == CAPE
assert sha(source.parent / 'native_samples.npz') == build['native_samples_sha256']
import numpy as np
raw = np.load(source.parent / 'native_samples.npz')
assert raw['positions'].shape == (301, 1073, 3)
assert np.array_equal(raw['review_positions'], raw['positions'][120:241])

dependencies = read_json(own / 'DEPENDENCIES.json')
for name, expected in dependencies.items():
    assert sha(REPO / name) == expected, ('Render dependency changed', name)
sys.path[:0] = [str(REPO / 'art/tools'), str(REPO / 'art/hoplite/sprites'),
                str(REPO / 'art/lord/varangian_base'), str(own.parent / 'material_review')]
import gear_kit as gk
import render_sprites as rs
import game_team_tint
import cloth_preview

out = Path(sys.argv[-1]).resolve()
view = out.name.rsplit('__', 1)[-1]
assert view in VIEWS and out == ROOT.resolve() / ('review__' + view)
assert not out.exists(), 'Do not overwrite prior review evidence'
out.mkdir(parents=True)
s = bpy.context.scene
cape = bpy.data.objects[CAPE]
assert not cape.hide_render and cape.type == 'MESH'
original_cape_slots = [(slot, slot.link, slot.material) for slot in cape.material_slots]
assert original_cape_slots and all(link == 'DATA' and material.name == cloth_preview.SOURCE_MATERIAL
                                  for _, link, material in original_cape_slots)
original_data_materials = tuple(cape.data.materials)
source_material = original_data_materials[0]

# The standard helper is allowed to recolor only existing team-flagged slots.
# Every unflagged slot, including R33 purple and R34/R38 gold, is held exact.
protected = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob == cape:
        continue
    for index, slot in enumerate(ob.material_slots):
        material = slot.material
        if not material or not (material.get('team_colour') or material.get('lord_team_colour')):
            protected.append((ob, index, slot.link, material))
assert any(material and material.name.startswith('Lord_R33_Purple_') for _, _, _, material in protected)
assert any(material and material.name == 'Lord_R34_Gold_Boot_Splints' for _, _, _, material in protected)

def protect_slots():
    for ob, index, link, material in protected:
        slot = ob.material_slots[index]
        assert slot.link == link and slot.material is material, ('Fixed material slot changed', ob.name, index)
    assert tuple(cape.data.materials) == original_data_materials, 'Native cloak DATA material changed'

def restore_native_cape():
    for slot, link, material in original_cape_slots:
        slot.link = link
        slot.material = material
    assert all(slot.link == 'DATA' and slot.material is source_material for slot in cape.material_slots)
    protect_slots()

cfg = read_json(REPO / 'art/hoplite/sprites/sprite_config.json')
rs.setup_render(cfg, 16)
rs.setup_lights(cfg, cfg['lighting']['preset'])
game_team_tint.apply(1)
restore_native_cape()
red_receipt, red_token = cloth_preview.apply([CAPE], player=1)
protect_slots()
s.cycles.use_denoising = True
s.cycles.use_animated_seed = False
s.cycles.seed = 0
s.render.film_transparent = False
s.render.threads_mode = 'FIXED'
s.render.threads = 2
s.render.fps = 60
camera = gk.ensure_camera('R35 ' + view)
target = Vector((0, -.04, 1.02))
camera.location = target + Vector(VIEWS[view])
camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.ortho_scale = 2.05
images = {}
still_metadata = {}
s.frame_set(240)
bpy.context.view_layer.update()
s.cycles.samples = 64
still = out / (view + '.png')
gk.render_png(camera, still, STILL_SIZE)
images[still.name] = sha(still)
still_metadata[still.name] = {'native_frame': 240, 'dimensions': list(STILL_SIZE), 'samples': 64, 'cape_player': 1}
s.cycles.samples = 16
folder = out / (view + '_walk')
folder.mkdir()
files = {}
for index, frame in enumerate(FRAMES):
    s.frame_set(frame)
    bpy.context.view_layer.update()
    protect_slots()
    p = folder / f'{index:03d}.png'
    gk.render_png(camera, p, SIZE)
    files[p.name] = sha(p)
    if index % 15 == 0:
        print('## R35 complete native cloth walk', view, index, '/60', flush=True)
cloth_preview.restore(red_token)
restore_native_cape()
blue_receipt = None
if view == 'rear':
    blue_receipt, blue_token = cloth_preview.apply([CAPE], player=2)
    protect_slots()
    s.frame_set(240)
    bpy.context.view_layer.update()
    s.cycles.samples = 64
    blue = out / 'rear_blue.png'
    gk.render_png(camera, blue, STILL_SIZE)
    images[blue.name] = sha(blue)
    still_metadata[blue.name] = {'native_frame': 240, 'dimensions': list(STILL_SIZE), 'samples': 64, 'cape_player': 2}
    cloth_preview.restore(blue_token)
    restore_native_cape()

assert sha(source) == build['candidate_sha256'], 'Native source bytes changed during preview'
record = {
    'source': str(source), 'source_sha256': sha(source), 'actor_source_sha256': ACTOR_SHA256,
    'build_receipt': str(build_path), 'build_sha256': sha(build_path),
    'native_samples_sha256': build['native_samples_sha256'], 'view': view,
    'dependencies': dependencies, 'render_recipe_sha256': sha(own / 'render_recovered.py'),
    'common_recipe_sha256': sha(own / 'media_common.py'), 'images': images,
    'still_metadata': still_metadata, 'frames': files, 'frame_numbers': list(FRAMES),
    'dimensions': list(SIZE), 'frame_folder': folder.name, 'native_fps': 60,
    'playback_fps': FPS, 'duration_seconds': SECONDS, 'cycles_samples': 16,
    'fixed_seed': 0, 'camera_direction': list(VIEWS[view]), 'target': list(target),
    'ortho_scale': 2.05, 'cape_object': CAPE, 'cape_preview_red': red_receipt,
    'cape_preview_blue': blue_receipt, 'protected_fixed_material_slots': len(protected),
    'native_saves': 0, 'cloth_simulation_frames': list(range(120, 240, 2)),
    'simulation_to_display_offset': 120, 'loop_seam_unfinished_m': build['review_wrap_gap_m'],
    'scope': 'Complete recovered R35 raw native120..240 cloth cycle mapped to original actor240..360;28.3cm loop seam unfinished, no synthetic closure. Production lighting. Scoped cloak team tint retains wool PBR. Exact actor preservation audited separately. No sprite export, raster retouch, game or desktop.'}
(out / 'render.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
print('## R35 view completed', view, flush=True)
