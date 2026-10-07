"""Native close arm-chain evidence across R119, shield hidden only for diagnostics.

Open the hash-checked R119 round-shield scene; no pose or saved scene edits.
The pre-cape scene intentionally exposes the shoulder/elbow/wrist/hand chain.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import middle_low_stab_r119 as motion


def main():
    out = motion.OUT
    receipt = json.loads((out / '_work/Border_Rider_Middle_Low_Stab_R119_Round_Shield.json').read_text())
    assert motion.base.sha(Path(bpy.data.filepath)) == receipt['candidate_sha256']
    root = bpy.data.objects['BR_Sentinel_Shield_chi_rho']
    hidden = []
    for obj in root.children_recursive:
        obj.hide_render = True
        hidden.append(obj.name)
    assert hidden, 'Missing diagnostic shield selection'
    base = motion.base
    base.rs.setup_render(base.CFG, 12)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    bpy.context.scene.cycles.device = 'GPU'
    camera = base.hc.gk.ensure_camera('BR_R119_Close_Arm_Proof')
    views = {'side': (1, 0, -.06), 'front': (0, 1, -.08), 'quarter': (1, 1, -.12)}
    frames = {}
    for frame in (1, 5, 7, 10, 13, 17, 20, 25, 30, 35, 43, 49):
        bpy.context.scene.frame_set(frame)
        for view, direction in views.items():
            base.hc.gk.aim_camera(camera, Vector((-.20, -.35, 1.75)), Vector(direction), 2.1)
            path = out / '_work/arm_proof' / view / f'{frame:02d}.png'
            path.parent.mkdir(parents=True, exist_ok=True)
            base.hc.gk.render_png(camera, path, (560, 560))
            frames[f'{view}/{frame:02d}.png'] = base.sha(path)
    (out / 'arm_proof_receipt.json').write_text(json.dumps({
        'candidate_sha256': receipt['candidate_sha256'],
        'render_root': 'art/border_rider/review/middle_low_stab_r119/_work/arm_proof',
        'frames': frames, 'hidden_only_for_diagnostic': hidden,
        'cape': 'Absent in pre-cape scene for anatomy visibility; complete equipped review is separate',
        'unchanged_pose': True, 'scene_saved': False, 'installed': False,
    }, indent=2), encoding='utf-8')
    print('## R119 close arm proof', len(frames), 'native images', flush=True)


if __name__ == '__main__':
    main()
