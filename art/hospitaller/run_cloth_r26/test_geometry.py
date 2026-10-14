"""Bounded geometric fixtures; not native cloth or appearance acceptance."""
import argparse
import sys
from pathlib import Path

import numpy as np
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cape_drape import intersection
from geometry import components,contacts,separated_gap,self_clearance,segment_gap
from feedback import fit,surface_defects
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    records=[]
    a=np.array([[0.,0.],[1.,0.],[0.,1.]])
    b=np.array([[.8,.8],[1.,.8],[.8,1.]])
    assert np.all(a.max(0)>=b.min(0)) and np.all(b.max(0)>=a.min(0))
    assert not intersection(a,b)
    records.append(dict(test='Projected AABB false positive',old_bbox='RED selects disjoint surfaces',exact_overlap='GREEN empty'))
    for subject,clip in ((a,a),(a,a[::-1]),(a[::-1],a)):
        result=intersection(subject,clip)
        assert len(result)==3 and np.allclose(np.sort(np.array(result),axis=0),np.sort(a,axis=0))
    records.append(dict(test='Triangle overlap orientations',result='PASS'))
    points=[Vector(p) for p in ((0,0,0),(1,0,0),(0,1,0))]
    nearby=[p+Vector((0,0,.005)) for p in points]
    far=[p+Vector((0,0,.010)) for p in points]
    faces=[(0,1,2)]
    close=contacts(points,faces,set(),nearby,faces)
    clear=contacts(points,faces,set(),far,faces)
    assert close['free_crossings']==0 and len(close['shell_deficits'])==1 and not close['clear']
    assert clear['clear'] and abs(separated_gap(points,nearby)-.005)<1e-6
    exempt=contacts(points,faces,{0,1,2},nearby,faces)
    partial=contacts(points,faces,{0,1},nearby,faces)
    assert exempt['clear'] and not partial['clear']
    records.append(dict(test='Complete shell scan and actual fully-hard exemption',result='PASS'))
    crossing=[Vector(p) for p in ((.25,.25,-1),(.25,.25,1),(.5,.25,0))]
    hit=contacts(points,faces,set(),crossing,faces)
    assert hit['free_crossings']>0 and not hit['clear']
    records.append(dict(test='Actual crossed faces are not clearance',result='PASS'))
    doubled=points+nearby
    disjoint=[(0,1,2),(3,4,5)]
    assert not self_clearance(doubled,disjoint,set(),.006)['clear']
    assert self_clearance(doubled,disjoint,set(),.004)['clear']
    assert self_clearance(doubled,disjoint,set(range(6)),.006)['clear']
    assert not self_clearance(doubled,disjoint,{0,1,2},.006)['clear']
    assert self_clearance(points,[(0,1,2),(0,2,1)],set(),.006)['clear']
    records.append(dict(test='Self radius, shared vertex and both-hard-only exclusion',result='PASS'))
    assert abs(segment_gap(Vector((.1,.1,.005)),Vector((.5,.1,.005)),points)-.005)<1e-6
    assert segment_gap(Vector((.1,.1,-.1)),Vector((.1,.1,.1)),points)<1e-6
    assert abs(segment_gap(Vector((-.5,-.5,0)),Vector((-.5,.5,0)),points)-.5)<1e-6
    records.append(dict(test='Complete segment/triangle proximity, crossing and endpoint distance',result='PASS'))
    interior=[Vector(p) for p in ((.3,.3,.005),(.4,.3,.005),(.3,.4,.005))]
    assert all(segment_gap(points[a],points[b],interior)>.006 for a,b in ((0,1),(1,2),(2,0)))
    assert not contacts(points,faces,set(),interior,faces)['clear']
    records.append(dict(test='Interior target defeats vertex/edge-only goal clearance',result='PASS'))
    mesh=bpy.data.meshes.new('R26 test closed cube')
    mesh.from_pydata([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                     (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],[],
                    [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    target=bpy.data.objects.new('R26 test closed gear',mesh)
    bpy.context.scene.collection.objects.link(target)
    bpy.context.view_layer.update()
    inner=[Vector((.1,.1,.1)),Vector((.2,.1,.1)),Vector((.1,.2,.1))]
    covered=surface_defects(inner,faces,[target])
    assert covered['contained_vertices'][target.name]==3
    cached=surface_defects(inner,faces,[target],parts={target.name:components(*fit.evaluated(target))})
    assert cached==covered,'Per-phase components must preserve exact containment semantics'
    outer=[p+Vector((3,0,0)) for p in inner]
    assert surface_defects(outer,faces,[target])['contained_vertices'][target.name]==0
    collapsed=surface_defects([Vector((0,0,0))]*3,faces,[])
    assert collapsed['zero_edges']==3 and collapsed['degenerate_triangles']==1
    records.append(dict(test='Closed-gear containment and invalid carrier surface',result='PASS'))
    dump(args.out/'tests.json',dict(passed=True,tests=records,
         limits='Synthetic geometric fixtures only; actual source input following/native bake/rendered appearance require separate checks'))
    print('R26 GEOMETRY FIXTURES PASS',len(records),flush=True)


if __name__=='__main__':
    main()
