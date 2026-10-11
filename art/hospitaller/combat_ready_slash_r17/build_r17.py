"""Source-informed connected sword/shield guard and complete cut/recovery."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_r17 import *

START, GUARD, ATTACK, RECOVER, END, FPS = 121, 161, 221, 281, 301, 30
ACTION = 'Foot R17 | enter alert guard, cut and recover'
AUTHORED = {P+n for n in MAP if n not in ('RightHand', 'LeftHand', 'LeftForeArm')}


class Guard(native.RestGuard):
    def __init__(self, rig):
        super().__init__(rig)
        self.fixed = {n:v for n,v in self.fixed.items() if n not in AUTHORED}
        hand = rig.pose.bones[P+'RightHand']
        self.fixed[hand.name] = (tuple(hand.rotation_quaternion),tuple(hand.location),tuple(hand.scale))
        self.origin = rig.pose.bones[P+'Hips'].location.copy()

    def check(self):
        # Only pelvis translation is allowed for the source-derived weight shift.
        # Arm joints still have exact original local offsets and unit scale.
        hips = self.rig.pose.bones[P+'Hips']
        assert (hips.location-self.origin).length < 1.25, 'Unbounded pelvis travel'
        self.locations[P+'Hips'] = tuple(hips.location)
        return super().check()


def observed(donor):
    return {n: fit.world(donor, donor.pose.bones[n]).copy() for n in MAP.values()}


def donor_samples(scene):
    assert sha(DONOR) == DONOR_SHA
    old_objects, old_actions = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(DONOR))
    imported = set(bpy.data.objects)-old_objects
    donor = next(o for o in imported if o.type == 'ARMATURE')
    actions = {n:next(a for a in set(bpy.data.actions)-old_actions
        if a.name == n or a.name.startswith(n+'.')) for n in ('Sword_Idle','Sword_Attack')}
    result = {}
    for name, action in actions.items():
        prior.ac.play(donor, action)
        frames = [i/2 for i in range(round(action.frame_range[1]*2)+1)]
        rows = []
        for f in frames:
            frame(f)
            rows.append(observed(donor))
        result[name] = rows
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in set(bpy.data.actions)-old_actions:
        if not action.users:
            bpy.data.actions.remove(action)
    return result


def sample(rows, t):
    x = max(0,min(len(rows)-1,t*2))
    a, b = rows[math.floor(x)], rows[math.ceil(x)]
    u = x%1
    return {n: Matrix.LocRotScale(a[n].translation.lerp(b[n].translation,u),
        a[n].to_quaternion().slerp(b[n].to_quaternion(),u),None) for n in a}


def delta(reference, current, amount):
    q = current.to_quaternion()@reference.to_quaternion().inverted()
    if q.w < 0:
        q.negate()
    return Quaternion().slerp(q, amount)


def arm_frame(row):
    parent=row['clavicle_r'].to_quaternion().inverted()
    u=(parent@(row['lowerarm_r'].translation-row['upperarm_r'].translation)).normalized()
    v=(parent@(row['hand_r'].translation-row['lowerarm_r'].translation)).normalized()
    return native.frame(u.cross(v).normalized(),u)


def arm_angles(reference_frame,row,previous=None):
    parent=row['clavicle_r'].to_quaternion().inverted()
    direction=(parent@(row['lowerarm_r'].translation-row['upperarm_r'].translation)).normalized()
    x,y,z=reference_frame.inverted()@direction
    flexion=math.atan2(z,y)
    if previous is not None:
        flexion=previous+math.atan2(math.sin(flexion-previous),math.cos(flexion-previous))
    return flexion,-math.atan2(x,math.hypot(y,z))


def motion_progress(rows):
    reference=arm_frame(rows[0])
    previous_flexion=None
    cumulative=[0.0]
    previous=None
    for row in rows:
        theta,phi=arm_angles(reference,row,previous_flexion)
        previous_flexion=theta
        arm=Quaternion(Vector((1,0,0)),theta)@Quaternion(Vector((0,0,1)),phi)
        if previous is not None:
            before,before_arm=previous
            angles=[math.degrees(arm.rotation_difference(before_arm).angle)]
            for name in ('pelvis','spine_01','spine_02','spine_03','clavicle_r','clavicle_l','foot_r','foot_l'):
                a=math.degrees(row[name].to_quaternion().rotation_difference(before[name].to_quaternion()).angle)
                angles.append(min(a,360-a))
            angles.append(math.degrees(abs(flex(row)-flex(before))))
            # Keep a time floor; allocate more samples to the actual fast drive
            # instead of weakening the native half-frame motion bound.
            cumulative.append(cumulative[-1]+max(angles)+1.0)
        previous=row,arm
    values=np.array(cumulative)
    values/=values[-1]
    return values


def motion_frame(progress,phase):
    return float(np.interp(phase,progress,np.arange(len(progress))/2))


def flex(row):
    upper = row['lowerarm_r'].translation-row['upperarm_r'].translation
    fore = row['hand_r'].translation-row['lowerarm_r'].translation
    return upper.angle(fore)


def leg_pose(rig, side, target, guide, foot_q):
    upper, lower, foot = [rig.pose.bones[P+side+n] for n in ('UpLeg','Leg','Foot')]
    a, b, c = [fit.position(rig,bone) for bone in (upper,lower,foot)]
    u, v = b-a, c-b
    normal = u.cross(v).normalized()
    assert normal.length>.99
    cu = native.frame(normal,u.normalized()).inverted()@fit.world(rig,upper).to_3x3()
    cv = native.frame(normal,v.normalized()).inverted()@fit.world(rig,lower).to_3x3()
    knee = fit.elbow_circle(a,target,u.length,v.length,guide)
    up, lo = (knee-a).normalized(), (target-knee).normalized()
    hinge = up.cross(lo).normalized()
    fit.set_rotation(rig,upper,(native.frame(hinge,up)@cu).to_quaternion())
    fit.set_rotation(rig,lower,(native.frame(hinge,lo)@cv).to_quaternion())
    fit.set_rotation(rig,foot,foot_q)
    error = (fit.position(rig,foot)-target).length
    connection = max((upper.tail-lower.head).length,(lower.tail-foot.head).length)
    assert error<2e-5 and connection<2e-5, (error,connection)
    return dict(error=error,connection=connection)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--amplitude', type=float, default=.65)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    scene, rig = open_source()
    original = pose(rig)
    original_limits = prior.limits(rig)
    cache = ROOT/'protected_source.json'
    if cache.exists():
        cached = json.loads(cache.read_text())
        assert cached['source_sha256'] == sha(SOURCE)
        original_assets = cached['snapshot']
    else:
        original_assets = compact_assets()
        dump(cache,dict(source_sha256=sha(SOURCE),snapshot=original_assets))
    limitations = ['Sampled native guard is not clinical ROM; actual contacts and pixels checked separately.']
    original_actions = original_assets['actions']
    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    guard = Guard(rig)
    guard.check()
    gear = list(dict.fromkeys(SWORD+json.loads(scene['r9_shields'])['templar_heater']['objects']+
        ['R6 shield | templar_heater | Handle','R6 shield | templar_heater | Strap']))
    for n in gear:
        bpy.data.objects[n].hide_viewport = False
        bpy.data.objects[n].hide_set(False)
    fit.update()
    mounts = {n:dict(bone='RightHand' if n in SWORD else 'LeftHand', matrix=fit.world(rig,
        rig.pose.bones[P+('RightHand' if n in SWORD else 'LeftHand')]).inverted()@bpy.data.objects[n].matrix_world)
        for n in gear}
    bases = {n:bpy.data.objects[n].matrix_basis.copy() for n in gear}
    sockets = {}
    for n in gear:
        constraints = bpy.data.objects[n].constraints
        assert len(constraints)==1 and constraints[0].type=='CHILD_OF', n
        c = constraints[0]
        assert c.target==rig and c.subtarget==P+mounts[n]['bone'] and c.influence==1
        sockets[n] = dict(name=c.name,bone=c.subtarget,
            inverse=[list(row) for row in c.inverse_matrix],basis=[list(row) for row in bases[n]])
        bpy.data.objects[n].animation_data_clear()
    donors = donor_samples(scene)
    restore(rig, original)
    planted = {s:dict(ankle=fit.position(rig,rig.pose.bones[P+s+'Foot']).copy(),
        q=fit.world(rig,rig.pose.bones[P+s+'Foot']).to_quaternion()) for s in ('Right','Left')}
    # Fold the native elbow, not the wrist. The approved fist/sword socket remains.
    upper, fore = [rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm')]
    fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(-10))@fit.world(rig,upper).to_quaternion())
    fore.rotation_quaternion = Quaternion(original[fore.name]['rotation'])@Quaternion(Vector((0,0,-1)),math.radians(72))
    left=rig.pose.bones[P+'LeftArm']
    fit.set_rotation(rig,left,Quaternion(Vector((0,1,0)),math.radians(-8))@fit.world(rig,left).to_quaternion())
    rig.pose.bones[P+'Hips'].location += pelvis_local_shift(rig,(0,0,-.28))
    fit.update()
    for side in ('Right','Left'):
        foot = rig.pose.bones[P+side+'Foot']
        ankle = planted[side]['ankle']
        leg_pose(rig,side,ankle,fit.position(rig,rig.pose.bones[P+side+'Leg'])+Vector((0,-.4,0)),
            planted[side]['q'])
    ready = pose(rig)
    ready_world = {n:fit.world(rig,rig.pose.bones[P+n]).copy() for n in MAP}
    ready_metric = guard.check()
    reference = donors['Sword_Attack'][0]
    reference_flex = flex(reference)
    reference_arm=arm_frame(reference)
    progress=motion_progress(donors['Sword_Attack'])
    ready_parent=ready_world['RightShoulder'].to_quaternion()
    ready_arm_local=ready_parent.inverted()@ready_world['RightArm'].to_quaternion()
    hinge_local=guard.calibration['upper_rest'].inverted()@guard.calibration['normal']
    ready_hinge=(ready_arm_local@hinge_local).normalized()
    ready_direction=(ready_parent.inverted()@(ready_world['RightForeArm'].translation-
        ready_world['RightArm'].translation)).normalized()
    ready_abduction_axis=ready_hinge.cross(ready_direction).normalized()
    keys, prop_keys, samples = {}, {n:{} for n in gear}, []
    previous_q = {}
    previous_flexion=None
    for f in range(1,END+1):
        restore(rig, original)
        if f > START:
            entry = smooth((f-START)/(GUARD-START))
            for n in AUTHORED:
                rig.pose.bones[n].rotation_quaternion = Quaternion(original[n]['rotation']).slerp(Quaternion(ready[n]['rotation']),entry)
            rig.pose.bones[P+'Hips'].location = Vector(original[P+'Hips']['location']).lerp(Vector(ready[P+'Hips']['location']),entry)
            fit.update()
        if GUARD <= f <= ATTACK:
            idle_phase = (f-GUARD)/(ATTACK-GUARD)
            donor = sample(donors['Sword_Idle'],idle_phase*50)
            weight = .12*math.sin(math.pi*idle_phase)**2
            for name in ('Hips','Spine','Spine1','Spine2','Neck','Head','RightShoulder','LeftShoulder'):
                fit.set_rotation(rig,rig.pose.bones[P+name],delta(donors['Sword_Idle'][0][MAP[name]],
                    donor[MAP[name]],weight)@ready_world[name].to_quaternion())
        elif ATTACK < f < RECOVER:
            source_frame = motion_frame(progress,(f-ATTACK)/(RECOVER-ATTACK))
            donor = sample(donors['Sword_Attack'],source_frame)
            # Fade the slight authored endpoint mismatch to the exact shared guard.
            fade = 1-smooth((source_frame-36)/10)
            weight = args.amplitude*fade
            for name in ('Hips','Spine','Spine1','Spine2','Neck','Head','RightShoulder','LeftShoulder'):
                fit.set_rotation(rig,rig.pose.bones[P+name],delta(reference[MAP[name]],donor[MAP[name]],weight)@
                    ready_world[name].to_quaternion())
            # Map source humeral direction in the collar frame, not the source
            # bone's engine-specific axial quaternion. The native anatomical
            # hinge and original fist remain coupled to the moving upper arm.
            upper = rig.pose.bones[P+'RightArm']
            flexion,abduction=arm_angles(reference_arm,donor,previous_flexion)
            previous_flexion=flexion
            arm_local=(Quaternion(ready_hinge,flexion*weight)@
                Quaternion(ready_abduction_axis,abduction*weight)@ready_arm_local)
            fit.set_rotation(rig,upper,fit.world(rig,rig.pose.bones[P+'RightShoulder']).to_quaternion()@arm_local)
            fit.update()
            # Native elbow hinge only; preserve the full original wrist and finger pose.
            rig.pose.bones[P+'RightForeArm'].rotation_quaternion = (Quaternion(ready[P+'RightForeArm']['rotation'])@
                Quaternion(Vector((0,0,-1)), (flex(donor)-reference_flex)*weight))
            hips = rig.pose.bones[P+'Hips']
            shift = (donor['pelvis'].translation-reference['pelvis'].translation)*(2.5*weight)
            hips.location = Vector(ready[hips.name]['location'])+pelvis_local_shift(rig,shift)
            fit.update()
            targets={}
            for side, suffix in (('Right','r'),('Left','l')):
                target = ready_world[side+'Foot'].translation+(donor['foot_'+suffix].translation-
                    reference['foot_'+suffix].translation)*(2.5*weight)
                target.z = ready_world[side+'Foot'].translation.z+max(0,target.z-ready_world[side+'Foot'].translation.z)
                source_turn = delta(reference['foot_'+suffix],donor['foot_'+suffix],weight)
                _,yaw=source_turn.to_swing_twist('Z')
                foot_q = Quaternion(Vector((0,0,1)),yaw)@planted[side]['q']
                guide = ready_world[side+'Leg'].translation+shift+Vector((0,-.4,0))
                targets[side]=(target,guide,foot_q)
            # Minimal shared pelvis support correction for different proportions.
            # It changes the target, not leg lengths or any joint limit.
            lower_by=0
            for side,(target,guide,foot_q) in targets.items():
                up=rig.pose.bones[P+side+'UpLeg']
                leg=rig.pose.bones[P+side+'Leg']
                head=fit.position(rig,up)
                reach=.97*((up.tail-up.head).length+(leg.tail-leg.head).length)
                horizontal=(head.x-target.x)**2+(head.y-target.y)**2
                assert horizontal<reach*reach, 'Source step exceeds horizontal reach'
                lower_by=max(lower_by,head.z-target.z-math.sqrt(reach*reach-horizontal))
            hips.location += pelvis_local_shift(rig,(0,0,-lower_by))
            fit.update()
            for side,(target,guide,foot_q) in targets.items():
                try:
                    leg_pose(rig,side,target,guide,foot_q)
                except Exception as error:
                    dump(args.out/'rejected_leg.json',dict(frame=f,side=side,target=list(target),guide=list(guide),pose=pose(rig),error=str(error)))
                    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'rejected_leg.blend'),compress=True)
                    raise
        if f>START and not ATTACK<f<RECOVER:
            fit.update()
            for side in ('Right','Left'):
                leg_pose(rig,side,planted[side]['ankle'],
                    fit.position(rig,rig.pose.bones[P+side+'Leg']),planted[side]['q'])
        fit.update()
        try:
            measured = guard.check()
        except Exception as error:
            dump(args.out/'rejected_pose.json',dict(frame=f,error=str(error),pose=pose(rig)))
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'rejected_pose.blend'),compress=True)
            raise
        for name, record in mounts.items():
            obj = bpy.data.objects[name]
            # CHILD_OF already evaluates the hand socket; world motion here
            # would apply that displacement a second time.
            obj.matrix_basis = bases[name]
            q = obj.matrix_basis.to_quaternion()
            obj.rotation_mode = 'QUATERNION'
            obj.rotation_quaternion = q
            for path, values in [('location',obj.location),('rotation_quaternion',q),('scale',obj.scale)]:
                put(prop_keys[name],path,values,f)
        fit.update()
        for name,record in mounts.items():
            actual = fit.world(rig,rig.pose.bones[P+record['bone']]).inverted()@bpy.data.objects[name].matrix_world
            assert np.max(np.abs(np.array(actual)-np.array(record['matrix'])))<2e-5, (f,name)
        for bone in rig.pose.bones:
            q = bone.rotation_quaternion.copy()
            if bone.name in AUTHORED and bone.name in previous_q:
                q.make_compatible(previous_q[bone.name])
            previous_q[bone.name] = q.copy()
            for path, values in [('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)]:
                put(keys,f'pose.bones["{bone.name}"].'+path,values,f)
        samples.append(dict(frame=f,anatomy=measured,blade_hand=list(fit.position(rig,rig.pose.bones[P+'RightHand']))))
        if f%60 == 0:
            print('R17 CONNECTED BODY KEYED',f,flush=True)
    prior.ac.write_keys(ACTION,rig,keys)
    for name, bank in prop_keys.items():
        prior.ac.write_keys('Foot R17 | calibrated grip follow | '+name,bpy.data.objects[name],bank)
    scene.frame_start,scene.frame_end,scene.render.fps = START, END, FPS
    scene.frame_set(START)
    assert prior.limits(rig) == original_limits
    after = compact_assets()
    assert all(after[k].get(n)==value for k,bank in original_assets.items() for n,value in bank.items())
    after_actions = after['actions']
    assert all(after_actions.get(n)==h for n,h in original_actions.items())
    target = args.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    report = dict(source=str(SOURCE),source_sha256=SOURCE_SHA,candidate=str(target),candidate_sha256=sha(target),
        action=ACTION,start=START,end=END,fps=FPS,duration=(END-START)/FPS,
        phases=dict(entry=[START,GUARD],idle=[GUARD,ATTACK],attack=[ATTACK,RECOVER],settle=[RECOVER,END]),
        source_pose=original,ready_pose=ready,ready_anatomy=ready_metric,native_limits=original_limits,
        source_asset_hashes=original_assets,source_action_hashes=original_actions,
        protected_counts={k:len(v) for k,v in original_assets.items()},authored_bones=sorted(AUTHORED),
        mounts={n:dict(bone=r['bone'],matrix=[list(row) for row in r['matrix']]) for n,r in mounts.items()},
        socket_constraints=sockets,prop_motion='Constant rest basis; original CHILD_OF follows the actual hand once.',
        donor=dict(path=str(DONOR),sha256=DONOR_SHA,actions=['Sword_Idle','Sword_Attack'],
            source_fps=30,attack_source_range=[0,46],target_attack_seconds=2,
            source_time_map=[dict(source_frame=i/2,phase=float(p)) for i,p in enumerate(progress)],
            amplitude=args.amplitude,limitations='Unshielded original donor; left supported arm retains approved local grip; no game timing claim.'),
        samples=samples,limitations=limitations,author_status='PROPOSED body; cloth/render/reopen pending')
    dump(args.out/'build.json',report)
    print('COMPLETE R17 BODY SAVED',sha(target),flush=True)


if __name__ == '__main__':
    main()
