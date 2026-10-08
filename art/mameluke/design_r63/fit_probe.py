"""Locate actual uppercut crossings; test bounded rigid blade roll at fixed grip."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
src=H/'melee.py';code=src.read_text();marker="cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())"
assert code.count(marker)==1
sys.argv=['blender','--','action=uppercut','mode=fit']
x={'__file__':str(src),'__name__':'r63_actual_grip_fit'};exec(compile(code.split(marker)[0],str(src),'exec'),x)
original=x['sabre_rel'].copy();sabre=x['sabre'];grip=x['grip']
armor=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8']
rows=[];locations=[]
for angle in (0,-5,5,-10,10,-15,15,-20,20):
    x['sabre_rel']=original@Matrix.Translation(grip)@Matrix.Rotation(math.radians(angle),4,'X')@Matrix.Translation(-grip)
    tests=[]
    for f in (39,40,41,42,43,44):
        x['pose'](f);row=x['checks'](f);tests.append(row)
        if angle==0 and row['sabre_surface_intersections']:
            q,t=x['surface'](sabre);aq,at=x['surface'](armor)
            pairs=BVHTree.FromPolygons([Vector(v) for v in q],t,all_triangles=True).overlap(BVHTree.FromPolygons([Vector(v) for v in aq],at,all_triangles=True))
            indices=set(a for a,b in pairs);centers=[sabre.matrix_world.inverted()@Vector(q[list(t[a])].mean(0)) for a in indices]
            locations.append(dict(frame=f,triangle_count=len(indices),sabre_local_centers=[list(v) for v in centers]))
    rows.append(dict(roll_deg=angle,checks=tests))
    print('## R63 fit',angle,[(r['frame'],r['sabre_surface_intersections']) for r in tests if r['sabre_surface_intersections']],flush=True)
(H/'uppercut_grip_fit_probe.json').write_text(json.dumps(dict(baseline_contacts=locations,trials=rows,scope='Exact source poses; original fingers/body/mesh fixed; rigid saber roll around original grip only; no render or saved replacement'),indent=2),encoding='utf-8')
