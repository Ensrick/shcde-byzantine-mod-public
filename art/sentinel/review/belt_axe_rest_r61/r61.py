"""Sentinel R61: the belt axe's head rests on the belt.

Author, 2026-10-06, on R60: "There is now a large gap between the top of the axe and where it
should be resting on the belt". R59 dropped the axe 12 cm, below the belt band (the cuirass's
lowest strap, z ~1.02-1.05 standing), and the frog that would hold it there is not modelled.
Here the axe sits 4 cm below R58 (still lower than the first C, as asked on R58) with its head
over the belt band, and 2 cm in toward the body (the most before the quiver strap and armour
edge: belt_rest_scan.json). The R60 skirt lean stays.

Same commands as R60 (r60.py), outputs here:
  abduct_scan, curve, anchor, check, render, celebrate
  blender -b -t 2 --python-exit-code 1 --python r61.py -- <command>
"""
import importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r61_r60', HERE.parent / 'belt_axe_angle_r60/r60.py')
r60 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r60)
r59 = r60.r59
DROP = 0.04
SHIFT = 0.02
MEDIA = Path('D:/CodexArtReviews/sentinel_belt_axe_rest_r61')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)

r59.DROP = DROP                 # R59's lowered holder and frog height use this
r60.SHIFT = SHIFT               # R60's placed holder: in toward the body, fixed in the anchor frame
r60.BASE_TILT = 0.0
_read = r60.read


def read(name):
    # The lean's outward sign is about the axe's own belt axis: unchanged by drop and shift.
    if name == 'tilt_scan.json':
        return _read(name) if (HERE / name).is_file() else json.loads((HERE.parent / 'belt_axe_angle_r60' / name).read_text())
    return json.loads((HERE / name).read_text())


r60.read = read
# The lean turns about the axe near its top (R60's pivot height on the haft, 0.45 m axe-local, above
# the eye): at R61's height a pivot lower in the head tipped the head's top into the quiver strap
# whenever a stepping leg pushed the haft out (belt_rest_scan / check notes in README).
LEAN_PIVOT_Z = 0.45
r60.frog_z = lambda: LEAN_PIVOT_Z
r60.HERE, r60.OUT, r60.MEDIA = HERE, OUT, MEDIA

if __name__ == '__main__':
    cmd = sys.argv[sys.argv.index('--') + 1]
    if cmd == 'anchor':
        r60.use_r60()
        sen = r60.belt.setup()
        sen.tt.rotation_euler.z = 0
        holder, fit = r60.holder_for(sen)
        me = r60.bpy.data.objects['Byzantine_Quilted_Cuirass'].data
        r60.write('anchor_r61.json', {'fit': r60.r58.FIT, 'drop_m': DROP, 'shift_m': SHIFT, 'anchor_triangle': holder.tri,
                                      'rel': holder.rel, 'loop_z': r60.frog_z(),
                                      'anchor_rest_object_space': [list(me.vertices[i].co) for i in holder.tri],
                                      'cuirass_vertex_count': len(me.vertices), 'axe_scale': r60.belt.axe_scale.SCALE})
        print('R61 ANCHOR', holder.tri, flush=True)
    else:
        r60.run(cmd)
