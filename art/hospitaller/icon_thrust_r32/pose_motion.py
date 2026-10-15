"""Use checked native poses and a calibrated elbow arc, not redundant per-frame fitting."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import WristGuard

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
SOURCE=ROOT/'body_c/inspection_precloth.blend'
SOURCE_SHA='0246d8caa566e9d775b00688922d5e774255a2b7c24f49387272d5f5038326e5'
PEAK=ROOT/'body_f/inspection_precloth.blend'
PEAK_SHA='4d2e1b0998f055fe6ce2ff1b39b8d5f86141ef93bca16791811dfdcf3f84f4c6'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--endpoint',type=Path)
    p.add_argument('--low-arc',type=float,default=0.)
    p.add_argument('--elbow-outward',type=float)
    p.add_argument('--under-arc',action='store_true')
    p.add_argument('--windup',type=Path)
    p.add_argument('--aim',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(SOURCE)==SOURCE_SHA and sha(PEAK)==PEAK_SHA
    a.out.mkdir(parents=True,exist_ok=False)
    if a.endpoint:
        selected=json.loads(a.endpoint.read_text())
        assert selected['source_sha256']==SOURCE_SHA
        chosen=selected['choices'][0]
        peak=chosen['pose']
        peak_flex=math.radians(chosen['anatomy']['signed_flex'])
        peak_twist=math.radians(chosen['anatomy']['forearm_twist'])
    else:
        bpy.ops.wm.open_mainfile(filepath=str(PEAK),load_ui=False,use_scripts=False)
        rig=bpy.data.objects['Templar']
        frame(153)
        peak=pose(rig)
        calibration=native.rest_calibration(rig)
        peak_flex=math.radians(native.observation(rig,calibration)['signed_flex'])
        peak_twist=math.radians(native.observation(rig,calibration)['forearm_twist'])
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    hand=rig.pose.bones[P+'RightHand']
    blade_points=fit.evaluated(bpy.data.objects[SWORD[0]])[0]
    guard_points=fit.evaluated(bpy.data.objects[SWORD[1]])[0]
    blade_axis=(sum(blade_points,Vector())/len(blade_points)-sum(guard_points,Vector())/len(guard_points)).normalized()
    hand_blade=fit.world(rig,hand).to_quaternion().inverted()@blade_axis
    hand_rest=(hand.parent.bone.matrix_local.inverted()@hand.bone.matrix_local).to_quaternion()
    upper_length=(fit.position(rig,rig.pose.bones[P+'RightForeArm'])-fit.position(rig,rig.pose.bones[P+'RightArm'])).length
    frame(141)
    windup=pose(rig)
    windup_info=native.observation(rig,guard.calibration)
    if a.windup:
        prepared=json.loads(a.windup.read_text())
        assert prepared['source_sha256']==SOURCE_SHA
        windup=prepared['choices'][0]['pose']
        windup_info=prepared['choices'][0]['anatomy']
    frame(193)
    ready=pose(rig)
    ready_info=native.observation(rig,guard.calibration)
    baseline=[]
    for f in [1.,120.5,*np.arange(121,193.001,.25),241.]:
        frame(float(f))
        baseline.append((float(f),pose(rig)))
    keys,previous,rows={},{},[]
    contact_hand=None
    contact_turn=None
    for f,raw in baseline:
        restore(rig,raw)
        if a.windup and 121<f<=141:
            t=smooth((f-121)/20)
            first,last=ready,windup
            flex0,flex1=math.radians(ready_info['signed_flex']),math.radians(windup_info['signed_flex'])
            twist0,twist1=math.radians(ready_info['forearm_twist']),math.radians(windup_info['forearm_twist'])
        elif 141<f<=153:
            t=((f-141)/12)**1.6
            first,last=windup,peak
            flex0,flex1=math.radians(windup_info['signed_flex']),peak_flex
            twist0,twist1=math.radians(windup_info['forearm_twist']),peak_twist
        elif 153<f<177:
            t=smooth((f-153)/24)
            first,last=peak,windup
            flex0,flex1=peak_flex,math.radians(windup_info['signed_flex'])
            twist0,twist1=peak_twist,math.radians(windup_info['forearm_twist'])
            if contact_turn is not None:
                twist0=contact_turn
        elif 177<=f<193:
            t=smooth((f-177)/16)
            first,last=windup,ready
            flex0,flex1=math.radians(windup_info['signed_flex']),math.radians(ready_info['signed_flex'])
            twist0,twist1=math.radians(windup_info['forearm_twist']),math.radians(ready_info['forearm_twist'])
        else:
            t=None
        if t is not None:
            upper=rig.pose.bones[P+'RightArm']
            lower=rig.pose.bones[P+'RightForeArm']
            hand=rig.pose.bones[P+'RightHand']
            upper.rotation_quaternion=Quaternion(first[upper.name]['rotation']).slerp(Quaternion(last[upper.name]['rotation']),t)
            fit.update()
            if (a.low_arc or a.elbow_outward is not None or a.under_arc) and 0<t<1 and f<177:
                rest=(upper.parent.bone.matrix_local.inverted()@upper.bone.matrix_local).to_quaternion()
                basis=fit.world(rig,upper.parent).to_quaternion()@rest
                direction=fit.world(rig,upper).to_quaternion()@Vector((0,1,0))
                weight=a.low_arc*math.sin(math.pi*t)**2
                desired=direction.lerp(Vector((0,0,-1)),weight).normalized()
                if a.under_arc:
                    start_direction=basis@Quaternion(first[upper.name]['rotation'])@Vector((0,1,0))
                    end_direction=basis@Quaternion(last[upper.name]['rotation'])@Vector((0,1,0))
                    down=Vector((0,0,-1))
                    desired=start_direction.slerp(down,2*t) if t<.5 else down.slerp(end_direction,2*t-1)
                if a.elbow_outward is not None and desired.x < -a.elbow_outward/upper_length:
                    desired.x=-a.elbow_outward/upper_length
                    yz=math.sqrt((1-desired.x**2)/(desired.y**2+desired.z**2))
                    desired.y*=yz
                    desired.z*=yz
                twist=upper.rotation_quaternion.to_swing_twist('Y')[1]
                upper.rotation_quaternion=Vector((0,1,0)).rotation_difference(basis.inverted()@desired)@Quaternion((0,1,0),twist)
                fit.update()
            u=(fit.position(rig,lower)-fit.position(rig,upper)).normalized()
            hinge_local=guard.calibration['upper_rest'].inverted()@guard.calibration['normal']
            hinge=(fit.world(rig,upper).to_3x3()@hinge_local).normalized()
            v=Quaternion(hinge,flex0*(1-t)+flex1*t)@u
            base=(native.frame(hinge,v)@guard.calibration['lower_calibration']).to_quaternion()
            fit.set_rotation(rig,lower,Quaternion(v,twist0*(1-t)+twist1*t)@base)
            first_hand=contact_hand if first is peak and contact_hand is not None else Quaternion(first[hand.name]['rotation'])
            hand.rotation_quaternion=first_hand.slerp(Quaternion(last[hand.name]['rotation']),t)
            fit.update()
            if a.windup:
                hq=fit.world(rig,hand).to_quaternion()
                hand_axis=(hq@Vector((0,1,0))).normalized()
                fore_axis=(fit.world(rig,lower).to_quaternion()@Vector((0,1,0))).normalized()
                bend=fore_axis.angle(hand_axis)
                if bend>math.radians(34.8):
                    bounded=fore_axis.slerp(hand_axis,math.radians(34.8)/bend)
                    fit.set_rotation(rig,hand,hand_axis.rotation_difference(bounded)@hq)
                    fit.update()
            if a.aim and 141<=f<=153:
                hq=fit.world(rig,hand).to_quaternion()
                axis=(fit.world(rig,lower).to_quaternion()@Vector((0,1,0))).normalized()
                hinge_local=guard.calibration['upper_rest'].inverted()@guard.calibration['normal']
                hinge=(fit.world(rig,upper).to_3x3()@hinge_local).normalized()
                lower_base=(native.frame(hinge,axis)@guard.calibration['lower_calibration']).to_quaternion()
                previous_turn=math.radians(rows[-1]['anatomy']['forearm_twist'])
                turn_min=max(math.radians(-69.8),previous_turn-math.radians(3))
                turn_max=min(math.radians(69.8),previous_turn+math.radians(3))
                old=Quaternion(previous[hand.name]) if hand.name in previous else hand.rotation_quaternion.copy()
                old_fore=Quaternion(previous[lower.name])
                lower_rest=(lower.parent.bone.matrix_local.inverted()@lower.bone.matrix_local).to_quaternion()
                lower_parent=fit.world(rig,upper).to_quaternion()@lower_rest
                profile=guard.native_profile()
                choices=[]
                targets=((p,y) for p in (range(20,26) if f==153 else range(20,36)) for y in ((0,) if f==153 else range(-15,16,5)))
                for pitch,yaw in targets:
                    cp,sp=math.cos(math.radians(pitch)),math.sin(math.radians(pitch))
                    goal=Vector((cp*math.sin(math.radians(yaw)),-cp*math.cos(math.radians(yaw)),-sp))
                    if -goal.y<.805:
                        continue
                    aligned=(hq@hand_blade).rotation_difference(goal)@hq
                    for roll in range(-180,180,5):
                        world=Quaternion(goal,math.radians(roll))@aligned
                        if axis.angle(world@Vector((0,1,0)))>math.radians(34.8):
                            continue
                        ideal=world@(hand_rest@old).inverted()
                        wanted=(lower_base.inverted()@ideal).to_swing_twist('Y')[1]
                        for turn in (max(turn_min,min(turn_max,wanted)),previous_turn,turn_min,turn_max):
                            lq=Quaternion(axis,turn)@lower_base
                            raw_fore=lower_parent.inverted()@lq
                            e=raw_fore.to_euler('XYZ')
                            if any(not profile['min_'+n]<=x<=profile['max_'+n] for n,x in zip(('x','y','z'),e)):
                                continue
                            q=(lq@hand_rest).inverted()@world
                            if abs(q.to_swing_twist('Y')[1])>math.radians(74.8):
                                continue
                            delta=min((d:=old.rotation_difference(q).angle),2*math.pi-d)
                            fore_delta=min((d:=old_fore.rotation_difference(raw_fore).angle),2*math.pi-d)
                            if max(delta,fore_delta)>math.radians(7.):
                                continue
                            draft=min((d:=hand.rotation_quaternion.rotation_difference(q).angle),2*math.pi-d)
                            cost=10*(delta**2+fore_delta**2)+.02*draft**2+math.radians(pitch-20)**2+.2*math.radians(yaw)**2
                            choices.append((cost,q,raw_fore,turn))
                assert choices,('No continuous bounded forward hand orientation',f)
                _,hand.rotation_quaternion,lower.rotation_quaternion,selected_turn=min(choices,key=lambda item:item[0])
                fit.update()
                if f==153:
                    contact_hand=hand.rotation_quaternion.copy()
                    contact_turn=selected_turn
        anatomy=guard.check()
        rows.append(dict(frame=f,anatomy=anatomy,chain={n:list(fit.position(rig,rig.pose.bones[P+'Right'+n])) for n in ('Arm','ForeArm','Hand')}))
        for bone in rig.pose.bones:
            q=np.asarray(bone.rotation_quaternion,dtype=np.float64)
            if bone.name in previous and q@previous[bone.name]<0:
                q=-q
            previous[bone.name]=q.copy()
            for path,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+path,value,f)
    for action in bpy.data.actions:
        action.use_fake_user=True
    action=prior.ac.write_keys('Foot R32 | checked pose thrust and recovery',rig,keys)
    scene.frame_start,scene.frame_end,scene.render.fps=121,193,30
    frame(121)
    original=json.loads(SOURCE.with_name('build.json').read_text())
    assert prior.limits(rig)==original['native_limits']
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    dump(a.out/'build.json',dict(original,candidate=str(target),candidate_sha256=sha(target),
        source=str(SOURCE),source_sha256=SOURCE_SHA,action=action.name,ready_pose=pose(rig),samples=rows,
        peak_source_sha256=PEAK_SHA,wrist_animated=True,grasp_mount_unchanged=True,
        endpoint_file=str(a.endpoint) if a.endpoint else None,endpoint_sha256=sha(a.endpoint) if a.endpoint else None,low_arc=a.low_arc,
        elbow_outward=a.elbow_outward,
        under_arc=a.under_arc,
        windup_file=str(a.windup) if a.windup else None,windup_sha256=sha(a.windup) if a.windup else None,
        aim=a.aim,
        author_status='PROPOSED controlled extension and recovery; original physical grasp',
        limitations=['Only RightArm/ForeArm/Hand rotations change; original fingers, gear and native bounds protected.',
            'Explicit checked native pose trajectory, no independent per-frame target fitting.',
            'Body-only source review; actual saved contacts/motion/appearance required.']))
    print('R32 SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
