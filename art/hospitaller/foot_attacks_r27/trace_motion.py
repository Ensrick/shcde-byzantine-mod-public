"""Locate actual saved joint-speed failures without changing the candidate."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import *


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    record = json.loads(args.source.with_name('build.json').read_text())
    assert sha(args.source) == record['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    rig = bpy.data.objects['Templar']
    previous, rows = None, []
    for phase in np.arange(record['start'], record['end'] + .001, .5):
        frame(float(phase))
        current = pose(rig)
        if previous is not None:
            changes = {}
            for name, values in current.items():
                angle = math.degrees(Quaternion(values['rotation']).rotation_difference(Quaternion(previous[name]['rotation'])).angle)
                changes[name] = min(angle, 360 - angle)
            rows.append(dict(frame=float(phase), worst_bone=max(changes, key=changes.get), maximum_degrees=max(changes.values()),
                             degrees=changes))
        previous = current
    dump(args.out, dict(candidate_sha256=sha(args.source), status='DIAGNOSTIC', rows=rows,
                       failures=[row for row in rows if row['maximum_degrees'] >= 15], geometry_checked=False))
    print('R27 SAVED MOTION SPEED FAILURES', [(row['frame'], row['worst_bone'], row['maximum_degrees'])
                                           for row in rows if row['maximum_degrees'] >= 15], flush=True)


if __name__ == '__main__':
    main()
