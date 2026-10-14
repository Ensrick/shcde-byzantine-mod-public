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
from geometry import ComponentTree,boundary_distance,components,contacts,inside,legacy_inside,separated_gap,self_clearance,segment_gap,winding_number
from feedback import fit,sha,surface_defects
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--shield-fixture',type=Path)
    parser.add_argument('--edge-fixtures',type=Path)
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
    cube_points,cube_faces=fit.evaluated(target)
    for triangles in (cube_faces,[face[::-1] for face in cube_faces]):
        closed,tree,_=components(cube_points,triangles)[0]
        assert closed and tree.oriented and inside(tree,inner[0])
        assert not inside(tree,outer[0])
    records.append(dict(test='Float64 winding inside/outside and reversed orientation',result='PASS'))
    try:
        inside(tree,Vector((1.,0.,0.)))
    except AssertionError as exc:
        assert 'boundary' in str(exc)
    else:
        raise AssertionError('On-surface uncertainty must fail closed')
    records.append(dict(test='Closed-surface boundary stays uncertain',result='PASS'))
    for x in (1.-5e-7,1.+5e-7):
        try:
            inside(tree,Vector((x,0.,0.)))
        except AssertionError as exc:
            assert 'boundary' in str(exc)
        else:
            raise AssertionError('Both sides inside the boundary guard must fail closed')
    records.append(dict(test='Near-boundary inside and outside remain uncertain',result='PASS'))
    assert inside(tree,Vector((1.-5e-6,0.,0.)))
    assert not inside(tree,Vector((1.+5e-6,0.,0.)))
    records.append(dict(test='Beyond boundary guard preserves inside and outside',result='PASS'))
    # Isolate the nonunit failure branch with two coincident oriented shells;
    # this intentionally bypasses component construction, not production QA.
    doubled_tree=ComponentTree(tree.tree,np.concatenate((tree.triangles,tree.triangles)),True)
    assert abs(abs(winding_number(doubled_tree.triangles,inner[0]))-2.)<1e-8
    try:
        inside(doubled_tree,inner[0])
    except AssertionError as exc:
        assert 'Nonunit' in str(exc)
    else:
        raise AssertionError('Nonunit winding must not become inside or outside')
    records.append(dict(test='Nonunit classifier injection fails closed',result='PASS'))
    changed=[cube_faces[0][::-1],*cube_faces[1:]]
    closed,invalid,_=components(cube_points,changed)[0]
    assert closed and not invalid.oriented
    try:
        inside(invalid,inner[0])
    except AssertionError as exc:
        assert 'orientation' in str(exc)
    else:
        raise AssertionError('Inconsistent closed winding must fail closed')
    records.append(dict(test='Invalid closed orientation cannot become outside',result='PASS'))
    if args.shield_fixture:
        assert sha(args.shield_fixture)=='493f255280b10a1f816a520fa2ea1a0245890569cd736d944323f138cca139c1'
        source=np.load(args.shield_fixture)
        vertices=[Vector(p) for p in source['board_world']]
        triangles=[tuple(int(i) for i in face) for face in source['triangles']]
        point=Vector(source['point'])
        closed,board,_=components(vertices,triangles)[0]
        assert closed and board.oriented
        try:
            legacy_inside(board.tree,point)
        except AssertionError as exc:
            assert 'Ambiguous' in str(exc)
        else:
            raise AssertionError('Actual failed two-ray classifier must reproduce RED')
        winding=winding_number(board.triangles,point)
        assert abs(winding)<1e-8 and not inside(board,point)
        assert board.find_nearest(point)[3]>.2489
        records.append(dict(test='Actual P20 grazing duplicate-ray regression',old_classifier='RED ambiguous',
            corrected_classifier='GREEN outside',fixture_sha256=sha(args.shield_fixture),winding=winding))
    if args.edge_fixtures:
        expected={'rotated_threshold.npz':'d453827b9cff9ce2850a5c5f5def7407510a4fe42a864e0e208b82b2d68198ff',
            'one_vertex_nested_plus.npz':'9e6b8be113e34b9de936def59b0b9fbb38e2c91e1c195109e2b93a0313302ac8',
            'one_vertex_nested_minus.npz':'80db3b4ededd428b28eee909fcbe24281ec401d97910762a05f229382e8ef31d'}
        for name,digest in expected.items():
            path=args.edge_fixtures/name
            assert sha(path)==digest
            saved=np.load(path)
            points=[Vector(p) for p in saved['vertices']]
            triangles=[tuple(int(i) for i in face) for face in saved['triangles']]
            query=Vector(saved['query'])
            closed,actual,_=components(points,triangles)[0]
            assert closed and actual.oriented
            if name=='rotated_threshold.npz':
                assert actual.manifold
                assert actual.find_nearest(query)[3]>1e-6
                assert boundary_distance(actual.triangles,query)<1e-6
                assert abs(abs(winding_number(actual.triangles,query))-1.)<1e-5
                reason='boundary'
            else:
                assert not actual.manifold
                reason='nonmanifold'
            try:
                inside(actual,query)
            except AssertionError as exc:
                assert reason in str(exc),str(exc)
            else:
                raise AssertionError('Known uncertain component must fail closed: '+name)
            records.append(dict(test=name,result='PASS uncertain',fixture_sha256=digest))
    dump(args.out/'tests.json',dict(passed=True,tests=records,
         limits='Synthetic geometric fixtures only; actual source input following/native bake/rendered appearance require separate checks'))
    print('R26 GEOMETRY FIXTURES PASS',len(records),flush=True)


if __name__=='__main__':
    main()
