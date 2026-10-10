"""Fit the initial free mantle against actual body and proposed thicker helmet.

Retain the original3cm bound,120 exact anchors and complete lower cape.
"""
from pathlib import Path
base=Path(__file__).with_name('fit_initial_shell_search_v4.py')
code=base.read_text();assert code.count('rest_fit_v3/rest_fit.npz')==1
code=code.replace('rest_fit_v3/rest_fit.npz','rest_fit_v4/rest_fit.npz')
marker='mesh=source.data.copy();probe=bpy.data.objects.new'
assert code.count(marker)==1
code=code.replace(marker,"bodies.append(('R14 thin helmet guard',gk.world_bvh(bpy.data.objects['R14 thin helmet guard'])))\n"+marker)
code=code.replace('versus all displayed body/gear','versus all displayed body/gear and the retained thicker helmet proxy')
exec(compile(code,str(base),'exec'),globals())
