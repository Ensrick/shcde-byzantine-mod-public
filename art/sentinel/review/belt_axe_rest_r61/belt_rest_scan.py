"""R61 evidence: how far can the axe move toward the belt? (standing, buckle z 0.949-0.999,
cuirass from z 1.017). R58's axe at C, lowered by `drop` along its haft and moved `shift_cm`
toward the body: gap from the haft just under the head to the tunic, head and neck heights,
hard contacts (cuirass, quiver strap, arms) and skirt contacts.

  blender -b -t 2 --python-exit-code 1 --python belt_rest_scan.py
"""
import importlib.util, json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r60m', HERE.parent / 'belt_axe_angle_r60/r60.py')
r60 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r60)
from mathutils import Vector, Matrix
belt, r58, r59 = r60.belt, r60.r58, r60.r59
sen = belt.setup()
sen.tt.rotation_euler.z = 0
objs = belt.targets(sen)
holder, fit = r58.holder_for(sen)
loc = [v.co.copy() for v in sen.axe.data.vertices]
shaft = [c for c in loc if c.z < 0.30]
cx = sum(c.x for c in shaft) / len(shaft)
cy = sum(c.y for c in shaft) / len(shaft)
rad = sum(math.hypot(c.x - cx, c.y - cy) for c in shaft) / len(shaft)
neck = [Vector((cx, cy, z)) for z in (0.26, 0.29, 0.32, 0.345)]   # haft axis just under the head (75% axe)
head = [c for c in loc if c.z >= 0.3525]
out = []
for action in ('Sentinel_Alert_Idle_R39', 'Sentinel_Alert_Idle_R38'):
    belt.play(sen, action, 0.0)
    w58, _ = holder.world()
    trees = belt.sample_trees(sen, objs)
    body = trees['Male_Peasant_Body']
    inward = r60.inward_dir(sen, w58)
    for drop in (0.02, 0.035, 0.05, 0.065, 0.08):
        for cm in range(0, 8):
            w = Matrix.Translation(inward * (cm / 100)) @ r59.lowered(w58, drop)
            tree, world = belt.axe_tree(sen, w)
            hard = {k: len(tree.overlap(t)) for k, t in trees.items() if belt.is_hard(k) and tree.overlap(t)}
            gap = min(body.find_nearest(w @ c, 0.5)[3] for c in neck) - rad
            hz = [(w @ c).z for c in head]
            nz = [(w @ c).z for c in neck]
            out.append({'action': action, 'drop': drop, 'shift_cm': cm, 'neck_gap_to_tunic_m': round(gap, 4),
                        'head_z': [round(min(hz), 3), round(max(hz), 3)], 'neck_z': [round(min(nz), 3), round(max(nz), 3)],
                        'hard': hard, 'skirt': len(tree.overlap(body))})
            print('R61 REST', action[-3:], drop, cm, out[-1]['neck_gap_to_tunic_m'], hard, out[-1]['skirt'], flush=True)
(HERE / 'belt_rest_scan.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8', newline='\n')
