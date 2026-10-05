"""Size check: the approved R51 chop with the smaller axe (axe_scale.py), key poses only.

  blender -b -t 2 --python-exit-code 1 --python chop_small.py
Writes small_chop_<view>_<key>.png to D:/CodexArtReviews/sentinel_belt_axe_r52/out.
"""
import importlib.util
from pathlib import Path
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r52_chop_r51', HERE.parent / 'axe_chop_r51/r51.py')
r51 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r51)
sp = importlib.util.spec_from_file_location('r52_chop_scale', HERE / 'axe_scale.py')
axe_scale = importlib.util.module_from_spec(sp)
sp.loader.exec_module(axe_scale)
OUT = Path('D:/CodexArtReviews/sentinel_belt_axe_r52/out')

sen = r51.setup()
sen.rig.animation_data.action = None
axe_scale.apply(sen.axe)
rows = [{k: Matrix(v) for k, v in b.items()} for b in r51.read('fitted.json')['basis']['swing']]
r51.root.OUT = OUT
for j in (0, 20, 30):
    p = r51.pose(sen, rows[j])
    f = r51.r.frame(sen, p, 'swing', j)
    f['phase'] = j
    for view, angle in (('right', 90), ('quarter', 45)):
        r51.root.render(sen, f, 'small_chop_' + view, angle)
    print('R52 SMALL CHOP', j, flush=True)
