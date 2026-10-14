"""Same-camera original/corrected arms, with shield-hidden diagnostic only."""
from pathlib import Path
import bpy, sys, json
H = Path(__file__).resolve().parent; R = H.parents[3]; W = H / '_work/forward_cuffs/comparison'
W.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R / 'art/cataphract/review/relaxed_idle_r109'), str(R / 'art/hoplite/sprites')]
import native as n
import render_sprites as rs
rec = n.read(H / 'forward_cuff_receipt.json'); rows = []
for stage, path, digest in [('before', rec['source'], rec['source_sha256']), ('after', rec['scene'], rec['scene_sha256'])]:
    assert n.sha(R / path) == digest
    bpy.ops.wm.open_mainfile(filepath=str(R / path)); s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
    cfg = n.read(R / 'art/cataphract/review/sprite_pilot_r96/sprite_config.json'); rs.setup_render(cfg, 64); rs.setup_lights(cfg, cfg['lighting']['preset'])
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    gpu = [d for d in prefs.devices if d.type == 'OPTIX']; assert gpu
    for d in prefs.devices: d.use = d == gpu[0]
    s.cycles.device = 'GPU'; cam = n.gk.ensure_camera('R115 same-camera cuff comparison')
    for ob in s.objects:
        if ob.name.startswith('R100_Shield_00_Part_'): ob.hide_render = True
    for view, direction in [('front', (0, 1, -.10)), ('quarter', (-.6, 1, -.12)), ('side', (1, 0, -.05))]:
        n.gk.aim_camera(cam, (0, -.35, 1.80), direction, 1.20)
        target = W / f'{stage}_{view}.png'; assert not target.exists(); n.gk.render_png(cam, target, (720, 720))
        rows.append({'stage': stage, 'view': view, 'path': target.relative_to(R).as_posix(), 'sha256': n.sha(target), 'shield_hidden_for_diagnostic_only': True})
    assert n.sha(R / path) == digest
(H / 'forward_cuff_comparison.json').write_text(json.dumps({'rows': rows, 'scope': 'Static source and candidate with identical frame/cameras/lights; shield hidden only to expose arms. No source save.'}, indent=2) + '\n', encoding='utf8')
print('## R115 matched original/corrected arm diagnostics complete', flush=True)
