"""Expand the existing human arm cycle and lift the physically attached shield."""
import argparse
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard

NAMES = [P+s+p for s in ('Left','Right') for p in ('Shoulder','Arm')]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--gain', type=float, default=3)
    p.add_argument('--shield-lift', type=float, default=-30)
    p.add_argument('--probe', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert 1 < a.gain <= 4 and -35 <= a.shield_lift <= -5
    r = json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==r['candidate_sha256']
    a.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    rig = bpy.data.objects['Templar']
    frame(121)
    guard = Guard(rig)
    refs = {n:rig.pose.bones[n].rotation_quaternion.copy() for n in NAMES}

    def change(degrees):
        for name in NAMES:
            bone = rig.pose.bones[name]
            delta = refs[name].inverted() @ bone.rotation_quaternion
            if delta.w < 0:
                delta.negate()
            bone.rotation_quaternion = refs[name] @ Quaternion(delta.axis, delta.angle*a.gain)
        fit.update()
        upper = rig.pose.bones[P+'LeftArm']
        fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(degrees)) @
                         fit.world(rig,upper).to_quaternion())
        return guard.check()

    rows=[]
    if a.probe:
        for degrees in (-10,-20,-30):
            for f in range(121,162,4):
                frame(f)
                baseline = fit.evaluated(bpy.data.objects['R9 board | templar_heater'])[0]
                base_z = sum(v.z for v in baseline)/len(baseline)
                anatomy=change(degrees)
                shield=fit.evaluated(bpy.data.objects['R9 board | templar_heater'])
                body=fit.evaluated(bpy.data.objects['Foot R1 | body'])
                helmet=fit.evaluated(bpy.data.objects['Helmet'])
                blade=fit.evaluated(bpy.data.objects[SWORD[0]])
                torso=prior.regions.selection(bpy.data.objects['Foot R1 | body'],['Spine'],.55)
                arm=prior.regions.selection(bpy.data.objects['Foot R1 | body'],['LeftForeArm'],.55)
                rows.append(dict(degrees=degrees,frame=f,anatomy=anatomy,
                    shield_body=len(fit.crossings(*shield,*body)),
                    shield_helmet=len(fit.crossings(*shield,*helmet)),
                    left_forearm_torso=len(fit.crossings(*arm[:2],*torso[:2])),
                    shield_height_gain=sum(v.z for v in shield[0])/len(shield[0])-base_z,
                    blade_min_z=min(v.z for v in blade[0])))
        dump(a.out/'probe.json',dict(source_sha256=sha(a.source),gain=a.gain,rows=rows))
        print('RAISED WALK PROBED',len(rows),flush=True)
        return
    old=rig.animation_data.action
    old.use_fake_user=True
    keys,previous={},{}
    for f in range(1,r['end']+1):
        frame(f)
        anatomy=change(a.shield_lift)
        for name in NAMES:
            q=rig.pose.bones[name].rotation_quaternion.copy()
            if name in previous:
                q.make_compatible(previous[name])
            previous[name]=q.copy()
            put(keys,f'pose.bones["{name}"].rotation_quaternion',q,f)
        rows.append(dict(frame=f,anatomy=anatomy))
    action=old.copy()
    action.name='Foot R19 | raised shield and human arm swing'
    prior.ac.play(rig,action)
    prior.ac.replace_keys(action,keys)
    frame(121)
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    new=copy.deepcopy(r)
    new.update(candidate=str(target),candidate_sha256=sha(target),action=action.name,
        arm_correction=dict(source=str(a.source),source_sha256=sha(a.source),gain=a.gain,
            original_donor_layer=.08, effective_layer=.08*a.gain,shield_lift=a.shield_lift,
            world_axis=[1,0,0],changed_bones=NAMES,samples=rows,
            protected='Copied action; original gait/core, forearms/wrists/fingers and physical prop sockets unchanged.'))
    dump(a.out/'build.json',new)
    print('RAISED WALK SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
