"""Separate free/graded/hard mantle contacts and inspect the actual moving goals."""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit,frame,sha,dump

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--frames',type=int,nargs='+',default=[121,140,148])
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
for obj in bpy.context.scene.objects:
    if obj.type=='MESH' and (not obj.hide_render or obj.name=='R24 | source-tracked actual closed body'):
        obj.hide_viewport=False
        obj.hide_set(False)
native=bpy.data.objects['R23 | native mantle']
display=bpy.data.objects['R23 | frozen native mantle']
body=bpy.data.objects['Foot R1 | body']
physical=bpy.data.objects['R24 | source-tracked actual closed body']
group=native.vertex_groups['R21 | sewn collar and both front ends'].index
weights={v.index:next((g.weight for g in v.groups if g.group==group),0.) for v in native.data.vertices}
n=len(weights)
rows=[]
for phase in a.frames:
    frame(phase)
    shell=fit.evaluated(display)
    skin=fit.evaluated(body)
    pairs=fit.crossings(*shell,*skin)
    faces={i for i,_ in pairs}
    verts=sorted({v%n for face in faces for v in shell[1][face]})
    tree=BVHTree.FromPolygons(*fit.evaluated(physical),all_triangles=True)
    points=[]
    for vertex in verts:
        goal=native.matrix_world@native.data.vertices[vertex].co
        point=shell[0][vertex]
        near,normal,_,_=tree.find_nearest(goal)
        points.append(dict(vertex=vertex,weight=weights[vertex],goal=list(goal),actual=list(point),
            goal_nearest_signed=(goal-near).dot(normal),distance_from_goal=(point-goal).length))
    counts=dict(body_pairs=len(pairs),contact_vertices=len(verts),
        free=sum(weights[v]==0 for v in verts),graded=sum(0<weights[v]<.99 for v in verts),
        hard=sum(weights[v]>=.99 for v in verts),
        entirely_free_triangles=sum(all(weights[v%n]==0 for v in shell[1][face]) for face in faces),
        any_graded_triangles=sum(any(0<weights[v%n]<.99 for v in shell[1][face]) for face in faces),
        entirely_hard_triangles=sum(all(weights[v%n]>=.99 for v in shell[1][face]) for face in faces))
    rows.append(dict(frame=phase,counts=counts,points=points))
    print('R24 PIN CONTACT',phase,counts,flush=True)
dump(a.out,dict(source_sha256=sha(a.source),all_weights=dict(free=sum(w==0 for w in weights.values()),
    graded=sum(0<w<.99 for w in weights.values()),hard=sum(w>=.99 for w in weights.values())),
    rows=rows,limits='Contacted body regions include torso and collar. Native object-space rest positions transformed by current attachment are goal diagnostics, not proof of solver-internal force.'))
