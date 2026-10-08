"""Read a saved static right-arm extension and bend direction; never save."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    W = rig.matrix_world
    S, E, H = [(W @ rig.pose.bones[n].matrix).translation for n in ('upperarm_r', 'lowerarm_r', 'hand_r')]
    flex = 180 - math.degrees((S-E).angle(H-E))
    u = (H-S).normalized()
    projected = S + u * (E-S).dot(u)
    pole = E-projected
    down = Vector((0, 0, -1))
    down -= u * down.dot(u)
    down_alignment = pole.normalized().dot(down.normalized()) if down.length > 1e-6 and pole.length > 1e-6 else None
    source = Path(bpy.data.filepath).resolve()
    row = {
        'scene': source.relative_to(REPO).as_posix(),
        'scene_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'right_elbow_flexion_deg': flex, 'right_shoulder_to_wrist_m': (H-S).length,
        'elbow_pole_world_m': list(pole), 'bend_direction_toward_projected_down': down_alignment,
        'near_soft_lockout': 8-.001 <= flex <= 25+.001,
        'pose_target_max_flexion_deg':25,
        'elbow_bend_points_down': down_alignment is not None and down_alignment >= 0,
        'scope': 'ONE saved static pose. Flexion0 means straight. Pole is elbow displacement perpendicular to shoulder-wrist line, compared with projected gravity. This does not establish skin orientation, natural pixels, motion or author approval.',
        'scene_saved': False,
    }
    row['requested_geometry_passed'] = row['near_soft_lockout'] and row['elbow_bend_points_down']
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(row, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('R29_LOCKOUT_REGRESSION', json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
