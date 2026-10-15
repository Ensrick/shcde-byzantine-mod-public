"""Saved-source body preservation plus actual native guard rejection fixtures."""
import argparse
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import WristGuard


def sample(path,mapping=None):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    rows=[]
    for f in np.arange(121,193.001,.5):
        source=float(f) if not mapping else float(np.interp(f,[r['frame'] for r in mapping],[r['source'] for r in mapping]))
        frame(source)
        rows.append((float(f),pose(rig)))
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    build=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==build['candidate_sha256'] and sha(Path(build['source']))==build['source_sha256']
    old=sample(Path(build['source']),build.get('timewarp'))
    actual=sample(a.source)
    changed={P+'Right'+n for n in ('Arm','ForeArm','Hand')}
    maximum=0.
    for (f,before),(g,after) in zip(old,actual):
        assert f==g
        for name,raw in before.items():
            if name not in changed:
                q,r=np.array(raw['rotation']),np.array(after[name]['rotation'])
                if q@r<0:
                    r=-r
                maximum=max(maximum,float(np.abs(q-r).max()))
            for field in ('location','scale'):
                maximum=max(maximum,float(np.abs(np.array(raw[field])-after[name][field]).max()))
    assert maximum<2e-6,maximum
    frame(121)
    rig=bpy.data.objects['Templar']
    guard=WristGuard(rig)
    guard.check()
    saved=pose(rig)
    outcomes=[]
    finger=next(b for b in rig.pose.bones if 'RightHandIndex1' in b.name)
    finger.rotation_quaternion=finger.rotation_quaternion@Quaternion((1,0,0),math.radians(10))
    fit.update()
    try:
        guard.check()
    except Exception as error:
        outcomes.append(dict(fixture='changed original finger',rejected=True,reason=str(error)))
    else:
        raise AssertionError('Changed finger was accepted')
    restore(rig,saved)
    rig.pose.bones[P+'RightHand'].rotation_quaternion=Quaternion((1,0,0),math.radians(110))
    fit.update()
    try:
        guard.check()
    except Exception as error:
        assert 'wrist' in str(error)
        outcomes.append(dict(fixture='excess wrist bend',rejected=True,reason=str(error)))
    else:
        raise AssertionError('Excess wrist bend accepted')
    restore(rig,saved)
    constraint=rig.pose.bones[P+'RightForeArm'].constraints[native.CONSTRAINT_NAME]
    constraint.mute=True
    try:
        guard.check()
    except Exception as error:
        outcomes.append(dict(fixture='disabled native hinge limit',rejected=True,reason=str(error)))
    else:
        raise AssertionError('Disabled hinge limit accepted')
    constraint.mute=False
    restore(rig,saved)
    guard.check()
    assert prior.limits(rig)==build['native_limits']
    result=dict(candidate_sha256=build['candidate_sha256'],source_sha256=build['source_sha256'],
        status='PASS protected body/fingers and scoped guard rejection',samples=len(actual),
        maximum_protected_raw_control_difference=maximum,allowed_rotation_changes=sorted(changed),timewarp=build.get('timewarp'),
        native_bounds=guard.limits,negative_native_fixtures=outcomes,
        scope='Actual saved controls and disposable native-guard mutations; no file save, contact or animation-quality claim.')
    dump(a.out,result)
    print(result['status'],len(actual),maximum,flush=True)


if __name__=='__main__':
    main()
