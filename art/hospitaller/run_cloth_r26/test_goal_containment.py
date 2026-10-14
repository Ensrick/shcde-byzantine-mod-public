"""Production goal checker regression: a seam can be inside without crossing."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import dump,sha


def fixture(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.frame_end=2
    mesh=bpy.data.meshes.new('Two positive vertices; no goal faces')
    mesh.from_pydata([(-.2,0.,0.),(.2,0.,0.)],[(0,1)],[])
    obj=bpy.data.objects.new('Actual positive seam',mesh)
    scene.collection.objects.link(obj)
    group=obj.vertex_groups.new(name='Hard seam')
    group.add([0,1],1.,'REPLACE')
    cloth=obj.modifiers.new('Native Cloth input','CLOTH')
    cloth.settings.vertex_group_mass=group.name
    cloth.collision_settings.distance_min=.02
    points=[(-1.,-1.,-1.),(1.,-1.,-1.),(1.,1.,-1.),(-1.,1.,-1.),
            (-1.,-1.,1.),(1.,-1.,1.),(1.,1.,1.),(-1.,1.,1.)]
    faces=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
           (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    if kind=='outside':
        obj.location.x=3.
    elif kind=='open':
        faces=faces[:2]
    elif kind=='ambiguous':
        faces[0]=faces[0][::-1]
    target_mesh=bpy.data.meshes.new('Actual box triangles')
    target_mesh.from_pydata(points,[],faces)
    target=bpy.data.objects.new('Actual '+kind+' box',target_mesh)
    scene.collection.objects.link(target)
    target.modifiers.new('Actual Collision','COLLISION')
    target.collision.thickness_outer=.003
    return obj,target


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--checker',type=Path,default=HERE/'feedback.py')
    parser.add_argument('--expect-blind-spot',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    spec=importlib.util.spec_from_file_location('goal_checker_under_test',args.checker)
    checker=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    rows=[]
    for kind in ('inside','outside','open','ambiguous'):
        obj,target=fixture(kind)
        path=args.out/(kind+'.json')
        rejected=False
        try:
            checker.check_goals(obj,target,kind,path,phases=np.arange(1.,2.001,.5))
        except AssertionError:
            rejected=True
        report=json.loads(path.read_text())
        assert report['positive_vertices']==report['hard_vertices']==2
        assert report['positive_edges']==1 and report['positive_triangles']==0
        assert report['minimum_vertex_gap']>report['required_vertex_gap']
        assert report['vertex_deficits']==report['edge_crossings']==report['edge_shell_deficits']==0
        expected_rejection=not args.expect_blind_spot and kind in ('inside','ambiguous')
        assert rejected==expected_rejection,(kind,rejected,expected_rejection)
        if not args.expect_blind_spot:
            assert report['closed_goal_containment_checked']
            assert report['contained_positive_vertices']==(6 if kind=='inside' else 0)
            assert report['ambiguous_positive_vertices']==(6 if kind=='ambiguous' else 0)
            assert report['conflicting_positive_ids']==([0,1] if expected_rejection else [])
        rows.append(dict(kind=kind,rejected=rejected,report_sha256=sha(path)))
    dump(args.out/'tests.json',dict(status='BLIND SPOT REPRODUCED' if args.expect_blind_spot else 'PASS',
        checker=str(args.checker),checker_sha256=sha(args.checker),tests=rows,
        boundary='Actual production checker with four static synthetic inputs and three phases each; '
                 'not production cloth output or appearance acceptance.'))
    print('R26 GOAL CONTAINMENT', 'BASELINE RED' if args.expect_blind_spot else 'REGRESSION PASS',flush=True)


if __name__=='__main__':
    main()
