"""Low-memory profile of archived Q start geometry, not a new scene/physics pass."""
import argparse
import cProfile
import json
import pstats
import sys
import time
from pathlib import Path

import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import dump,sha
from geometry import bounds_disjoint,contacts,segment_gap


def check(points,edges,faces,hard,target,margin):
    tree=BVHTree.FromPolygons(*target,all_triangles=True)
    triangles=np.array([[list(target[0][i]) for i in face] for face in target[1]])
    low,high=triangles.min(1),triangles.max(1)
    close=[i for i in hard if tree.find_nearest(points[i])[3]<margin-1e-5]
    bad_edges=[]
    for a,b in edges:
        segment=np.array([list(points[a]),list(points[b])])
        selected=np.flatnonzero(np.all(high>=segment.min(0)-margin,axis=1)&np.all(low<=segment.max(0)+margin,axis=1))
        if any(segment_gap(points[a],points[b],[target[0][i] for i in target[1][other]])<margin-1e-5 for other in selected):
            bad_edges.append([a,b])
    checked=contacts(points,faces,set(range(len(points)))-hard,*target,margin=margin)
    ids=set(close)|set(checked['contained_free_vertices'])
    ids.update(i for edge in bad_edges for i in edge)
    for item in checked['shell_deficits']:
        ids.update(item['cloth_ids'])
    return dict(margin=margin,vertex_deficits=len(close),edge_deficits=len(bad_edges),
        face_crossings=checked['free_crossings'],face_deficits=len(checked['shell_deficits']),
        contained_vertices=len(checked['contained_free_vertices']),implicated_ids=sorted(ids))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    inventory=json.loads((args.root/'current_cloth_settings/inventory.json').read_text())
    matrix=Matrix(inventory['objects']['R26 | native mantle']['matrix'])
    bank=np.load(args.root/'response_q/mantle_0_native.npz')['local']
    points=[matrix@Vector(v) for v in bank[0]]
    recipe=json.loads((args.root/'sewing_p/prepare.json').read_text())
    hard=set(recipe['sewing_contact_trial']['retained_hard_ids'])
    topology=np.load(args.root/'reviewer/mantle_rest_topology_v1/actual_rest.npz')
    edges=[tuple(map(int,e)) for e in topology['mesh_edges'] if set(e)<=hard]
    faces=[tuple(map(int,f)) for f in topology['triangles'] if set(f)<=hard]
    assert len(hard)==123 and len(edges)==239 and len(faces)==118
    archive=args.root/'reviewer/actual_component_links_q_v1/phase_001.npz'
    data=np.load(archive)
    profiler=cProfile.Profile()
    rows=[]
    for index in range(17):
        coords=data[f'fixture_{index:02d}_vertices']
        target=([Vector(p) for p in coords],[tuple(map(int,f)) for f in data[f'fixture_{index:02d}_triangles']])
        margin=.009
        separated=bounds_disjoint([points[i] for i in sorted(hard)],target[0],margin)
        started=time.perf_counter()
        profiler.enable()
        result=check(points,edges,faces,hard,target,margin)
        profiler.disable()
        elapsed=time.perf_counter()-started
        if separated:
            assert not any(result[key] for key in ('vertex_deficits','edge_deficits','face_crossings',
                'face_deficits','contained_vertices','implicated_ids'))
        rows.append(dict(fixture=index,seconds=elapsed,disjoint_expanded_actual_aabb=separated,
                         triangles=len(target[1]),result=result))
    profiler.dump_stats(str(args.out/'contacts.prof'))
    stats=pstats.Stats(profiler)
    entries=sorted(stats.stats.items(),key=lambda item:item[1][3],reverse=True)[:20]
    dump(args.out/'profile.json',dict(status='PROFILE ONLY',fixture_sha256=sha(archive),rows=rows,
        total_seconds=sum(row['seconds'] for row in rows),
        disjoint_seconds=sum(row['seconds'] for row in rows if row['disjoint_expanded_actual_aabb']),
        top=[dict(file=k[0],line=k[1],function=k[2],calls=v[1],own_seconds=v[2],cumulative_seconds=v[3]) for k,v in entries],
        boundary='Archived Q phase1 geometry plus actual P123 hard topology. No current T3 '
                 'pose-equality, full clock, physics or appearance proof; no scene opened.'))
    print('R26 ARCHIVED CONTACT PROFILE',sum(row['seconds'] for row in rows),
          sum(row['seconds'] for row in rows if row['disjoint_expanded_actual_aabb']),flush=True)


if __name__=='__main__':
    main()
