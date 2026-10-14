"""Actual-fixture collar profiles with the original forty sewn-edge lengths."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cape_local_fit import collar_and_registration
from seam_fit import edge_hits
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha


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
    source=bpy.data.objects['Hospitaller back cape']
    original=np.array([list(source.matrix_world@v.co) for v in source.data.vertices])
    targets={o.name:fit.evaluated(o) for o in bpy.data.collections['R26 | actual equipped native contacts'].objects}
    trees={name:BVHTree.FromPolygons(*mesh,all_triangles=True) for name,mesh in targets.items()}
    rows=[]
    for radius in (.50,.525,.55,.575,.60,.625,.65,.675):
        goals,registered,registration=collar_and_registration(original,bpy.data.objects['Templar'],radius)
        hits={name:edge_hits(goals,tree) for name,tree in trees.items()}
        near=[]
        negative=[]
        for name,tree in trees.items():
            for index,point in enumerate(goals):
                pos,normal,face,distance=tree.find_nearest(Vector(point))
                if distance<.026:
                    near.append(dict(object=name,point=index,gap=float(distance)))
                if name.endswith('Foot R1 | body') and (Vector(point)-pos).dot(normal)<0:
                    negative.append(dict(point=index,face=face,distance=float(distance)))
        row=dict(radius=radius,registration=registration,actual_edge_crossings={n:h for n,h in hits.items() if h},
                 point_shell_deficits=near,body_negative_normal_diagnostics=negative,
                 original_sewn_edges_preserved=True,
                 clear=not any(hits.values()) and not near and not negative)
        rows.append(row)
        print('R26 COLLAR PROFILE',radius,row['clear'],row['actual_edge_crossings'],len(near),len(negative),flush=True)
        np.savez_compressed(args.out/(f'collar_{radius:.3f}.npz'),goals_world=goals,registered_world=registered,
                            original_world=original)
    dump(args.out/'profiles.json',dict(source_sha256=sha(args.inputs),rows=rows,
         scope='Initial shoulder attachment arc only; no full cloak/physics/appearance acceptance',
         limits='Actual segments/point gap plus conservative normal diagnostics; not a closed-body volume proof'))


if __name__=='__main__':
    main()
