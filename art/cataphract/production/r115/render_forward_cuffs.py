"""Complete native source-specific cuff preview; untouched motion and materials."""
from pathlib import Path
import bpy, json, sys
H = Path(__file__).resolve().parent; R = H.parents[3]; W = H / '_work/forward_cuffs/review'
W.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R / 'art/cataphract/review/relaxed_idle_r109'), str(R / 'art/hoplite/sprites')]
import native as n
import render_sprites as rs
rec = n.read(H / 'forward_cuff_receipt.json'); check = n.read(H / 'forward_cuff_checks.json')
assert check['complete_half_phase_samples'] == 201 and max(check['maximum_outer_rim_to_original_hand_m'].values()) < .010
path = R / rec['scene']; assert n.sha(path) == rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path)); s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
cfg = n.read(R / 'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
rs.setup_render(cfg, 32); rs.setup_lights(cfg, cfg['lighting']['preset']); s.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
gpu = [d for d in prefs.devices if d.type == 'OPTIX']; assert gpu
for d in prefs.devices: d.use = d == gpu[0]
s.cycles.device = 'GPU'
cam = n.gk.ensure_camera('R115 source-specific cuff full action review')
views = {'whole': ((0, -.2, 1.3), (-.6, 1, -.5), 3.0, (480, 480)),
         'front_arms': ((0, -.3, 1.85), (0, 1, -.12), 1.25, (600, 600)),
         'side_arm': ((0, -.45, 1.80), (1, 0, -.05), 1.5, (600, 600))}
rows = []
for frame in range(0, 101, 2):
    s.frame_set(frame); bpy.context.view_layer.update()
    for name, (center, direction, ortho, size) in views.items():
        n.gk.aim_camera(cam, center, direction, ortho)
        dest = W / name / f'{frame:03d}.png'; dest.parent.mkdir(exist_ok=True); assert not dest.exists()
        n.gk.render_png(cam, dest, size)
        rows.append({'frame': frame, 'view': name, 'path': dest.relative_to(R).as_posix(), 'sha256': n.sha(dest)})
    if frame % 20 == 0: print('## R115 forward cuff native review', frame, '/100', flush=True)
assert n.sha(path) == rec['scene_sha256']
(H / 'forward_cuff_render.json').write_text(json.dumps({'scene_sha256': rec['scene_sha256'], 'rows': rows,
    'source_fps': 40, 'review_fps': 20, 'duration_seconds': 2.5, 'endpoint_frame': 100,
    'scope': 'Complete original motion including recovery in three actual native material/Cycles views. Fitting proposal only; no new author approval or game write.'}, indent=2) + '\n', encoding='utf8')
print('## R115 complete forward cuff fitting review rendered', flush=True)
