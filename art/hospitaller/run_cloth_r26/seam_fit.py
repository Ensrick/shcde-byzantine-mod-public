"""Pre-physics sewn-collar fit with actual point/segment checks and fixed guards."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha


def edge_hits(points,tree):
    result=[]
    for index in range(len(points)-1):
        a,b=Vector(points[index]),Vector(points[index+1])
        direction=b-a
        hit,normal,face,distance=tree.ray_cast(a,direction.normalized(),direction.length)
        if hit is not None and 1e-5<distance<direction.length-1e-5:
            result.append(index)
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--inputs',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.inputs),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    source=bpy.data.objects['R21 | native cloak']
    original=np.array([list(source.matrix_world@v.co) for v in source.data.vertices[:41]])
    skin=fit.evaluated(bpy.data.objects['Foot R1 | body'])
    tree=BVHTree.FromPolygons(*skin,all_triangles=True)
    points=original.copy()
    history=[]
    for iteration in range(81):
        hits=edge_hits(points,tree)
        corrections=np.zeros_like(points)
        for index,point in enumerate(points):
            pos,normal,face,distance=tree.find_nearest(Vector(point))
            signed=(Vector(point)-pos).dot(normal)
            if signed<.026 and distance<.20:
                corrections[index]=np.array(normal)*min(.026-signed,.015)
        for index in hits:
            centre=Vector((points[index]+points[index+1])/2.)
            pos,normal,face,distance=tree.find_nearest(centre)
            signed=min((Vector(points[i])-pos).dot(normal) for i in (index,index+1))
            delta=np.array(normal)*min(max(.026-signed,.001),.015)
            for i in (index,index+1):
                if np.linalg.norm(delta)>np.linalg.norm(corrections[i]):
                    corrections[i]=delta
        maximum=float(np.linalg.norm(points-original,axis=1).max())
        row=dict(iteration=iteration,edge_crossings=hits,maximum_world_shift=maximum,
                 points_needing_normal_clearance=int((np.linalg.norm(corrections,axis=1)>1e-7).sum()))
        history.append(row)
        dump(args.out/'seam.json',dict(input_sha256=sha(args.inputs),history=history,
             initial_fit_only=True,postprojection=False,maximum_shift_guard=.12,
             limits='Actual segment crossings; signed nearest-normal clearance is not body-volume proof on open components'))
        print('R26 SEAM FIT',row,flush=True)
        assert maximum<=.12,'Sewn-collar correction exceeds unchanged .12 fitting guard'
        if not hits and not row['points_needing_normal_clearance']:
            break
        points+=corrections
    np.savez_compressed(args.out/'seam.npz',before_world=original,after_world=points)
    assert not history[-1]['edge_crossings'] and not history[-1]['points_needing_normal_clearance'], 'Collar fit did not converge'


if __name__=='__main__':
    main()
