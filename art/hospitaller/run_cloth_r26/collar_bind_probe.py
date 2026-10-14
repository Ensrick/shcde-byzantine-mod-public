"""Bounded rest-space collar fitting screen, never a native output correction."""
import argparse
import heapq
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import dump,fit,frame,self_pairs,sha
from geometry import contacts


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--include-shell-neighbours',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert not args.out.exists()
    assert sha(args.source)=='d2f1a74479c4164f8a35df33d6f7cad14d2f213d99a5ab5e0e723efe29cfe9e9'
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    source=bpy.data.objects['R26 | native mantle']
    obj=source.copy()
    obj.data=source.data.copy()
    obj.name='R26 | collar bind probe only'
    bpy.context.scene.collection.objects.link(obj)
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    hard={v.index for v in obj.data.vertices if any(g.group==group and g.weight>=.999 for g in v.groups)}
    original=np.array([list(v.co) for v in obj.data.vertices],dtype=np.float32)
    world=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices])
    edges=np.array([tuple(e.vertices) for e in obj.data.edges])
    rest=np.linalg.norm(world[edges[:,1]]-world[edges[:,0]],axis=1)
    faces=[tuple(p.vertices) for p in obj.data.polygons]
    hard_faces=[face for face in faces if set(face)<=hard]
    seeds=[26,27,57,456,457,459,460,1115,1116]
    assert set(seeds)<=hard and len(hard)==150 and hard_faces
    if args.include_shell_neighbours:
        frame(161)
        goals=fit.evaluated(obj)
        helmet=fit.evaluated(bpy.data.objects['R26 | actual contact Helmet'])
        near=contacts(goals[0],hard_faces,set(range(len(world)))-hard,*helmet,margin=.009)
        tree=BVHTree.FromPolygons(*helmet,all_triangles=True)
        selected=set(seeds)
        selected.update(i for i in hard if tree.find_nearest(goals[0][i])[3]<.009+1e-5)
        for contact in near['shell_deficits']:
            selected.update(contact['cloth_ids'])
        seeds=sorted(selected)
        assert set(seeds)<=hard
        frame(1)
    adjacent=[[] for _ in world]
    for (a,b),length in zip(edges,rest):
        adjacent[a].append((b,length))
        adjacent[b].append((a,length))
    distance=np.full(len(world),np.inf)
    queue=[]
    for index in seeds:
        distance[index]=0.
        heapq.heappush(queue,(0.,index))
    while queue:
        value,index=heapq.heappop(queue)
        if value!=distance[index]:
            continue
        for other,length in adjacent[index]:
            if value+length<distance[other]:
                distance[other]=value+length
                heapq.heappush(queue,(value+length,other))
    t=np.clip(distance/.20,0.,1.)
    mask=1.-t*t*(3.-2.*t)
    inverse=np.array(obj.matrix_world.to_3x3().inverted())
    fixtures=[bpy.data.objects['R26 | actual contact Helmet'],bpy.data.objects['R26 | actual contact Foot R1 | body']]
    frame(161)
    targets={o.name:fit.evaluated(o) for o in fixtures}
    trees={name:BVHTree.FromPolygons(*mesh,all_triangles=True) for name,mesh in targets.items()}
    directions=[(0,1,0),(0,-1,0),(0,0,-1),(0,1,-1),(0,-1,-1),(-1,0,0),(1,0,0)]
    if args.include_shell_neighbours:
        directions.extend((x,y,z) for x in (-1,1) for y in (-1,0,1) for z in (-1,0,1)
                          if (x,y,z) not in directions)
    rows=[]
    candidates=[]
    for vector in [(0.,0.,0.),*[tuple(np.array(v,dtype=float)/np.linalg.norm(v)*amount)
                     for amount in (.005,.010,.015,.020,.025) for v in directions]]:
        delta=mask[:,None]*(inverse@np.array(vector))[None,:]
        coords=original+delta
        obj.data.vertices.foreach_set('co',coords.astype(np.float32).ravel())
        obj.data.update()
        fit.update()
        actual=fit.evaluated(obj)
        checks={name:contacts(actual[0],hard_faces,set(range(len(world)))-hard,*mesh,margin=.009)
                for name,mesh in targets.items()}
        gaps={name:min(tree.find_nearest(actual[0][i])[3] for i in hard) for name,tree in trees.items()}
        shifted=world+mask[:,None]*np.array(vector)
        ratio=np.linalg.norm(shifted[edges[:,1]]-shifted[edges[:,0]],axis=1)/rest
        row=dict(initial_world_delta=list(vector),maximum_initial_shift=float(np.linalg.norm(delta@np.array(source.matrix_world.to_3x3()).T,axis=1).max()),
                 rest_edge_range=[float(ratio.min()),float(ratio.max())],hard_vertex_gap=gaps,
                 hard_faces={name:dict(crossings=r['free_crossings'],shell=len(r['shell_deficits'])) for name,r in checks.items()},
                 self_pairs=len(self_pairs(*actual)))
        row['clear']=bool(all(r['clear'] for r in checks.values()) and min(gaps.values())>=.009-1e-5 and not row['self_pairs'] and .80<=ratio.min() and ratio.max()<=1.20)
        rows.append(row)
        if row['clear']:
            candidates.append(row)
        print('R26 COLLAR BIND SCREEN',row,flush=True)
    obj.data.vertices.foreach_set('co',original.ravel())
    obj.data.update()
    assert np.array_equal(original,np.array([list(v.co) for v in source.data.vertices],dtype=np.float32))
    dump(args.out/'screen.json',dict(source_sha256=sha(args.source),seeds=seeds,falloff_geodesic=.20,
         maximum_initial_allowance=.025,rows=rows,candidates=candidates,
         boundary='Single known failed pose161 only; candidates require all fixtures/all phases/native/appearance checks. No bake or scene saved.'))
    np.savez_compressed(args.out/'mask.npz',mask=mask,original=original,edges=edges,rest_lengths=rest)


if __name__=='__main__':
    main()
