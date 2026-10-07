"""Read actual native tool pitch at one specified pose; never save the scene."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--frame', type=int, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath).resolve()
    K = json.loads((REPO / 'art/hoplite/actions/dig_r20/out/key/p14_key.json').read_text())
    original = Matrix(K['shovel']).to_3x3().normalized().col[2]
    baseline_pitch = math.degrees(math.asin(abs(original.z)))
    bpy.context.scene.frame_set(args.frame)
    bpy.context.view_layer.update()
    T = bpy.data.objects['B3_Shovel'].matrix_world
    axis = T.to_3x3().normalized().col[2]
    pitch = math.degrees(math.asin(abs(axis.z)))
    row = {
        'scene': str(source.relative_to(REPO)), 'scene_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'frame': args.frame, 'actual_shaft_pitch_deg': pitch, 'source_shaft_pitch_deg': baseline_pitch,
        'actual_blade_tip_m': list(T @ Vector((0, 0, 1.3))),
        'no_steepening_from_working_stance': pitch <= baseline_pitch + .001,
        'scope': 'One native saved pose/frame. Angle regression only; does not approve anatomy, pixels, motion or installation.',
        'scene_saved': False,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(row, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('R27_SHAFT_REGRESSION', json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
