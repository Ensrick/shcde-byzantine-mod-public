"""Distinguish raw native cloth crossings from its rendered inward thickness."""
import sys
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit,frame,sha,dump

source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
mantle=bpy.data.objects['R23 | frozen native mantle']
body=bpy.data.objects['Foot R1 | body']
physical=bpy.data.objects['R24 | source-tracked actual closed body']
for obj in (mantle,body,physical):
    obj.hide_viewport=False
    obj.hide_set(False)
solid=next(m for m in mantle.modifiers if m.type=='SOLIDIFY')
rows=[]
for phase in (121,140,148):
    frame(phase)
    skin=fit.evaluated(body)
    solid.show_viewport=True
    bpy.context.view_layer.update()
    shell=fit.evaluated(mantle)
    shell_pairs=fit.crossings(*shell,*skin)
    solid.show_viewport=False
    bpy.context.view_layer.update()
    raw=fit.evaluated(mantle)
    raw_pairs=fit.crossings(*raw,*skin)
    tree=BVHTree.FromPolygons(*fit.evaluated(physical),all_triangles=True)
    inside=[]
    for i,point in enumerate(raw[0]):
        near,normal,_,_=tree.find_nearest(point)
        signed=(point-near).dot(normal)
        if signed < -.005:
            inside.append(dict(vertex=i,signed=signed,point=list(point)))
    row=dict(frame=phase,shell_body_pairs=len(shell_pairs),raw_body_pairs=len(raw_pairs),
        raw_negative_nearest=len(inside),vertices=inside)
    rows.append(row)
    print('R24 LAYER',phase,len(shell_pairs),len(raw_pairs),len(inside),flush=True)
dump(out,dict(source_sha256=sha(source),rows=rows,
    limitation='Raw-versus-solidify surface test and conservative nearest-sign locations; no global containment guarantee'))
