"""Read-only, phase-matched reproducer for candidate C's matrix assertion."""
import json
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import SOURCE,HASH,SWORD,sha
from shields import select

ROOT = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-arm-tuck-r10-20261009')
CANDIDATE = ROOT/'candidate_c/rest_arm_tuck_r10.blend'
FRAMES = (1,60.5,135,269.5,270)


def matrices(frame):
    bpy.context.scene.frame_set(int(frame),subframe=frame%1)
    return {o.name:np.array(o.matrix_world).copy() for o in bpy.data.objects if o.type == 'MESH'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate',type=Path,default=CANDIDATE)
    parser.add_argument('--out',type=Path,default=ROOT/'candidate_c/matrix_diagnosis.json')
    parser.add_argument('--cycle-shields',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    assert sha(SOURCE) == HASH
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    before = {}
    for frame in FRAMES:
        before[frame] = matrices(frame)
        if args.cycle_shields:
            for choice in json.loads(bpy.context.scene['r9_shields']):
                select(bpy.context.scene,choice)
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate),load_ui=False,use_scripts=False)
    result = {'source_sha256':HASH,'candidate_sha256':sha(args.candidate),'phases':[]}
    for frame in FRAMES:
        after = matrices(frame)
        old_failure = {n:float(np.max(np.abs(after[n]-m))) for n,m in before[270].items()
                       if n not in SWORD and np.max(np.abs(after[n]-m)) >= 1e-5}
        correct = {n:float(np.max(np.abs(after[n]-m))) for n,m in before[frame].items()
                   if n not in SWORD and np.max(np.abs(after[n]-m)) >= 1e-5}
        result['phases'].append(dict(frame=frame,wrong_phase_differences=old_failure,
                                    phase_matched_differences=correct))
        if args.cycle_shields:
            for choice in json.loads(bpy.context.scene['r9_shields']):
                select(bpy.context.scene,choice)
    path = args.out
    assert not path.exists()
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    main()
