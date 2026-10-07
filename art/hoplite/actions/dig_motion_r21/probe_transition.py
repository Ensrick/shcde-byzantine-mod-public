"""Bounded local body/tool diagnostic; no scene/report is saved.

Run on p14.blend: -P probe_transition.py -- [--time .6 | --latest]
Tests current build_cycle functions and published arm bounds/clearance unchanged.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import build_cycle as b


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--time', type=float, default=.6)
    parser.add_argument('--latest', action='store_true')
    options = parser.parse_args(args)
    report_path = H / 'out' / 'failed_report.json'
    report = json.loads(report_path.read_text()) if report_path.exists() else []
    t = report[-1]['t'] if options.latest and report else options.time
    previous = next((row for row in reversed(report)
                     if 'arms' in row and row['t'] < t - 1e-7), None)
    # Only use temporal history at one native frame interval; a distant stored
    # pose is not a legitimate previous frame and would create a fake step fail.
    if previous and t - previous['t'] > 1 / b.P['fps'] + 1e-5:
        previous = None
    p0 = b.sample(t)
    fields = ('lean', 'drop', 'forward', 'yaw', 'turn', 'shoulder_l',
              'shoulder_drop_l', 'shoulder_drop_r')
    scales = {'lean': 4.0, 'drop': .04, 'forward': .04, 'yaw': 4.0,
              'turn': 4.0, 'shoulder_l': 8.0, 'shoulder_drop_l': 6.0,
              'shoulder_drop_r': 4.0}
    offsets = [{}]
    for field in fields:
        for sign in (-1, 1):
            offsets.append({field: scales[field] * sign})
    # Coupled pelvis shifts and left girdle accommodation, still within the
    # requested local box. Avoid an exponential arbitrary parameter grid.
    for drop, forward, clav in itertools.product((-1, 0, 1), (-1, 0, 1), (-1, 1)):
        offsets.append({'drop': drop * .04, 'forward': forward * .04,
                        'shoulder_l': clav * 8.0})
    for lean, yaw, turn in itertools.product((-1, 1), (-1, 1), (-1, 1)):
        offsets.append({'lean': lean * 4.0, 'yaw': yaw * 4.0, 'turn': turn * 4.0})
    feasible, failures = [], {}
    for index, offset in enumerate(offsets):
        p = dict(p0)
        for field, amount in offset.items():
            p[field] += amount
        cost = sum((amount / scales[field]) ** 2 for field, amount in offset.items())
        try:
            knees = b.body(p, legs=True)
            T = b.tool_transform(p)
            b.shovel.matrix_world = T
            b.solver.clearance = b.clearance_factory()
            arms = {}
            for side in 'lr':
                Mh = T @ b.G[side]
                current = b.W @ b.pb['upperarm_' + side].matrix
                guide = current @ b.base_up[side].inverted() @ b.base_E[side]
                prev = previous.get('arms', {}).get(side) if previous else None
                E, row = b.solver.solve(side, Mh, guide, previous=prev)
                b.solver.apply(side, Mh, E)
                arms[side] = row
            found = {'index': index, 'time': t, 'cost': cost, 'offset': offset,
                     'params': {field: p[field] for field in fields}, 'knees': knees,
                     'elbows': {side: row['elbow'] for side, row in arms.items()},
                     'anatomy': {side: {name: row[name] for name in
                        ('supination', 'extension', 'deviation_radial', 'elbow_flexion', 'clearance_m')}
                                for side, row in arms.items()}}
            feasible.append(found)
            print('FEASIBLE', json.dumps(found), flush=True)
            if index == 0:
                break
        except Exception as error:
            text = str(error)
            failures[text] = failures.get(text, 0) + 1
    feasible.sort(key=lambda row: row['cost'])
    print('LOCAL_PROBE', json.dumps({'time': t, 'history_time': previous['t'] if previous else None,
                                    'trials': index + 1, 'feasible_count': len(feasible),
                                    'best': feasible[:3], 'failures': failures}), flush=True)


if __name__ == '__main__':
    main()
