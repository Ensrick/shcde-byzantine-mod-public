"""Conservative bounds tests plus actual native hard-target audit equivalence."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import dump,sha
from geometry import bounds_disjoint
from sewn_contact_trial import audit
from test_dense_clock import fixture


def stripped(report):
    result={key:value for key,value in report.items() if key not in ('actual_bound_rejections','boundary')}
    for row in result['rows']:
        for item in row['fixtures'].values():
            item.pop('disjoint_actual_bounds',None)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--legacy-audit',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    points=np.array([[-.25,-.4,0.],[.25,.4,0.]])
    count=0
    for axis in range(3):
        for sign in (-1,1):
            other=points.copy()
            other[:,axis]+=sign*3.
            assert bounds_disjoint(points,other,.02)
            count+=1
    assert not bounds_disjoint(points,points)
    assert not bounds_disjoint([[0.,0.,0.]],[[.02,0.,0.]],.02)
    assert not bounds_disjoint([[0.,0.,0.]],[[.020005,0.,0.]],.02)
    assert bounds_disjoint([[0.,0.,0.]],[[.021,0.,0.]],.02)
    count+=4
    for left,right,margin in (([],points,0.),([[float('nan'),0.,0.]],points,0.),
        (points,[[0.,float('inf'),0.]],0.),(points,points,-.1),(points,points,float('nan')),
        ([[0.,0.]],points,0.)):
        try:
            bounds_disjoint(left,right,margin)
        except AssertionError:
            pass
        else:
            raise AssertionError('Invalid broad-phase input accepted')
        count+=1
    spec=importlib.util.spec_from_file_location('original_hard_target_audit',args.legacy_audit)
    legacy=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    for moving in (False,True):
        obj,_,target=fixture(moving)
        for mod in obj.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
        phases=np.arange(1.,5.001,.5)
        stem='crossing' if moving else 'clear'
        old=args.out/(stem+'_legacy.json')
        new=args.out/(stem+'_bounds.json')
        bad0,hard0=legacy.audit(obj,[target],old,phases=phases)
        bad1,hard1=audit(obj,[target],new,phases=phases)
        assert bad0==bad1 and hard0==hard1 and len(hard1)==4
        assert bool(bad1)==moving
        old_report=json.loads(old.read_text())
        new_report=json.loads(new.read_text())
        assert stripped(old_report)==stripped(new_report)
        assert new_report['actual_bound_rejections']==(8 if moving else 9)
        count+=1
    dump(args.out/'tests.json',dict(status='PASS',tests=count,legacy_audit_sha256=sha(args.legacy_audit),
        geometry_sha256=sha(HERE/'geometry.py'),audit_sha256=sha(HERE/'sewn_contact_trial.py'),
        synthetic_nine_phase_grid_equivalent=True,
        boundary='Sixteen bound guards and two actual five-frame synthetic native input audits; '
                 'nine phases each with identical original results. Production cloth/appearance separate.'))
    print('R26 BOUNDS REGRESSION PASS',count,flush=True)


if __name__=='__main__':
    main()
