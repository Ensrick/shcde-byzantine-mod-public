"""Bounded geometric fixtures; not native cloth or appearance acceptance."""
import argparse
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cape_drape import intersection
from geometry import contacts,separated_gap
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
    dump(args.out/'tests.json',dict(passed=True,tests=records,
         limits='Synthetic geometric fixtures only; actual source input following/native bake/rendered appearance require separate checks'))
    print('R26 GEOMETRY FIXTURES PASS',len(records),flush=True)


if __name__=='__main__':
    main()
