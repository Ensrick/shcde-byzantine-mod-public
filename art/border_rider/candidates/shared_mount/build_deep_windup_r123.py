"""R123: bake the underhand downward stab over the R46 source (see medium_stab_r120.py).

Same procedure as build_straight_jab_r47/r117: per-frame R46 spine restore,
body overlay (shoulder turn and lean), bounded native arm solve along a straight
stroke on the shaft line, linear keys. Checks keep the R47 elbow-outward,
hinge, no-sideways-sweep and protected-bone guards, with the spear held at
within 3 deg of level, the stroke straight within 7.5 cm (tip 8.5 cm), and at most
11 deg of overlay per spine joint.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import straight_jab_r47 as r47
import deep_windup_r123 as r
base=r.base;build=r.build;OUT=r.OUT

def target(frame):return r.target(frame)

def actual_checks(old,source,rig,body,baseline):
    original_source=[Vector(row['grip']) for row in baseline]
    samples=[];socket=Matrix(old['socket_hand_local']);spear=bpy.data.objects['BR_Spear']
    hinge=Vector(source['calibration']['hinge_upper'])
    for i in range(121):
        f=1+i/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f))
        m=build.matrices(rig,['hand_r','upperarm_r','lowerarm_r'])
        p=(rig.matrix_world@m['hand_r']@socket).translation;d=spear.matrix_world.to_3x3().col[2].normalized()
        pitch=math.degrees(math.asin(d.z));yaw=math.degrees(math.atan2(d.x,-d.y))
        assert -3<pitch<3,('Spear not near level for medium target',f,pitch)
        if f>=17:assert abs(yaw)<3,('Spear not aligned during delivery',f,yaw)
        right,_=body.frame();s,e=(m[n].translation for n in ('upperarm_r','lowerarm_r'));u=(e-s).normalized()
        h=(m['upperarm_r'].to_3x3()@hinge).normalized();desired=(right-u*right.dot(u)).normalized()
        outward=(e-s).dot(right);angle=math.degrees(h.angle(desired))
        assert outward>=.040,('Inward elbow',f,outward)
        assert angle<=30,('Wrong elbow hinge orientation',f,angle)
        samples.append({'frame':f,'grip':list(p),'shaft':list(d),'pitch_deg':pitch,'yaw_deg':yaw,
                        'elbow_outward_chest_m':outward,'hinge_outward_angle_deg':angle})
    back=Vector(samples[20]['grip']);reach=Vector(samples[56]['grip']);oldback=original_source[10];oldreach=original_source[28]
    stroke=back.y-reach.y;oldstroke=oldback.y-oldreach.y
    # Measure actual reach and descent rather than assuming requested targets are reached.
    drop=back.z-reach.z;assert abs(drop)<.10,('Medium stroke is not near level',drop)
    assert reach.z>1.55,('Medium grip too low for level shaft',reach.z)
    assert stroke>.55,('Medium thrust too short',stroke)
    def line_distance(p,a,b):
        ab=b-a;t=max(0,min(1,(p-a).dot(ab)/ab.length_squared))
        return (p-(a+ab*t)).length
    stroke_samples=[x for x in samples if 17<=x['frame']<=29]
    back_line=Vector(samples[32]['grip'])
    grip_dev=max(line_distance(Vector(x['grip']),back_line,reach) for x in stroke_samples)
    tip0=back_line+Vector(samples[32]['shaft'])*1.4;tip1=reach+Vector(samples[56]['shaft'])*1.4
    tip_dev=max(line_distance(Vector(x['grip'])+Vector(x['shaft'])*1.4,tip0,tip1) for x in stroke_samples)
    # R47 limits were 6/7 cm. The requested shoulder turn bows the hand path
    # mid-stroke (trials: 7.1 cm with +18 cm recoil, 6.7 cm with +10 cm), so
    # R117 allows 7.5/8.5 cm and leaves the look to the author's review.
    assert grip_dev<.075,('Curved hand thrust path',grip_dev)
    assert tip_dev<.085,('Curved spear thrust path',tip_dev)
    # Compare all unaffected local bones against the actual source action, not
    # against a rest pose. Fingers remain included in this nonempty inventory.
    allowed=set(source['setup']['controls'].values())|set(body.names)
    maximum=0.;count=0;spine_overlay=0.
    for row in baseline:
        bpy.context.scene.frame_set(row['frame'])
        for name,values in row['protected_bones'].items():
            assert name not in allowed
            error=float(np.max(np.abs(np.array(rig.pose.bones[name].matrix_basis)-np.array(values))))
            assert error<4e-6,('Changed protected bone',row['frame'],name,error)
            maximum=max(maximum,error);count+=1
        for name,values in row['spine_basis'].items():
            original=Matrix(values);current=rig.pose.bones[name].matrix_basis
            assert (current.translation-original.translation).length<4e-6,('Spine joint detached',row['frame'],name)
            assert (current.to_scale()-original.to_scale()).length<4e-6,('Spine stretched',row['frame'],name)
            angle=math.degrees(original.to_quaternion().rotation_difference(current.to_quaternion()).angle)
            angle=min(angle,360-angle);assert angle<11,('Excessive spine overlay',row['frame'],name,angle)
            spine_overlay=max(spine_overlay,angle)
    assert count>1000,'Empty protected pose inventory'
    bpy.context.scene.frame_set(1)
    return {'samples':samples,'pullback_added_m':back.y-oldback.y,'stab_drop_m':drop,'forward_stroke_m':stroke,
        'r46_forward_stroke_m':oldstroke,'stroke_increase_percent':100*(stroke/oldstroke-1),
        'maximum_grip_line_deviation_m':grip_dev,'maximum_tip_line_deviation_m':tip_dev,
        'minimum_pitch_deg':min(x['pitch_deg'] for x in samples),'maximum_pitch_deg':max(x['pitch_deg'] for x in samples),
        'maximum_abs_yaw_deg':max(abs(x['yaw_deg']) for x in samples),
        'protected_bone_frame_comparisons':count,'maximum_protected_bone_error':maximum,
        'maximum_single_spine_overlay_deg':spine_overlay,
        'scope':'121 evaluated half-frame samples, original palm socket and shaft endpoint. Not a continuous-collision proof or visual approval.'}

def render_review():
    # Reuse the exact R46 cameras/lighting, directing only its output destination.
    oldout=r.previous.OUT
    try:r.previous.OUT=OUT;r.previous.render_review()
    finally:r.previous.OUT=oldout

def main():
    r.use_direction();OUT.mkdir(parents=True,exist_ok=True);old,source,rig,body,arm=r.receipt()
    original=rig.animation_data.action;allowed=set(source['setup']['controls'].values())|set(body.names)
    baseline=[]
    for frame in range(1,r.FRAMES+1):
        phase=r.body_source_phase(frame)
        bpy.context.scene.frame_set(int(phase),subframe=phase-int(phase))
        hand=build.matrices(rig,['hand_r'])['hand_r'];sock=rig.matrix_world@hand@Matrix(old['socket_hand_local'])
        baseline.append({'frame':frame,'grip':list(sock.translation),
            'controls':r.controls_vector(rig,source['setup']).tolist(),
            'spine_basis':{n:list(map(list,rig.pose.bones[n].matrix_basis)) for n in body.names},
            'protected_bones':{pb.name:list(map(list,pb.matrix_basis)) for pb in rig.pose.bones if pb.name not in allowed}})
    action=original.copy();action.name=r.ACTION;rig.animation_data.action=action;rows=[]
    for row in baseline:
        frame=row['frame'];bpy.context.scene.frame_set(frame)
        # Restore the immutable source body explicitly; a previous fitted frame
        # can never become the next baseline.
        for n,values in row['spine_basis'].items():rig.pose.bones[n].matrix_basis=Matrix(values)
        bpy.context.view_layer.update();r.body_overlay(rig,body,frame)
        right,forward=body.frame();parent=build.matrices(rig,[arm.parent])[arm.parent]
        seed=np.array(rows[-1]['controls']) if rows else np.array(row['controls'])
        if frame>=55 and rows:x=np.array(rows[0]['controls']);rep={'closing_hold':True}
        else:
            r47.DIRECTION=r.direction(frame)
            x,rep=arm.solve(target(frame),parent,seed,row['controls'][3],right,forward);rep['torso_yaw_deg']=r.curve(frame,r.TURN_OUT_DEG,r.TURN_IN_DEG);rep['torso_lean_deg']=r.curve(frame,r.LEAN_BACK_DEG,r.LEAN_IN_DEG)
        arm.apply(x)
        for n in source['setup']['controls'].values():rig.pose.bones[n].keyframe_insert('rotation_euler',frame=frame,group=n)
        for n in body.names:
            pb=rig.pose.bones[n]
            for prop in ('location','rotation_quaternion','scale'):pb.keyframe_insert(prop,frame=frame,group=n)
        rows.append({'frame':frame,'controls':x.tolist(),'metrics':rep})
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    bpy.context.scene.render.fps=r.FPS;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=r.FRAMES
    bpy.context.scene.frame_set(1)
    scratch=OUT/'_work';scratch.mkdir(parents=True,exist_ok=True)
    (scratch/'fit_diagnostic.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    if '--fit-only' in sys.argv:
        poses=[]
        for frame in range(1,r.FRAMES+1):
            bpy.context.scene.frame_set(frame);poses.append(build.matrices(rig,['upperarm_r','lowerarm_r','hand_r']))
        changes=[]
        for f,(a,b) in enumerate(zip(poses,poses[1:]),1):
            for n in a:
                angle=math.degrees(a[n].to_quaternion().rotation_difference(b[n].to_quaternion()).angle)
                changes.append({'frame':f,'bone':n,'speed_deg_s':min(angle,360-angle)*r.FPS})
        print('## R123 fit motion',json.dumps(sorted(changes,key=lambda x:-x['speed_deg_s'])[:5]),flush=True)
        return
    r.r.previous.FRAMES=r.FRAMES
    checks=r.r.previous.check_action(source,rig,Matrix(old['socket_hand_local']),Matrix(old['shield_forearm_local']),Matrix(old['spear_hand_local']))
    extra=actual_checks(old,source,rig,body,baseline)
    dest=OUT/'_work/Border_Rider_Deep_Windup_R123.blend';dest.parent.mkdir(parents=True,exist_ok=True)
    assert not dest.exists(), 'Immutable candidate exists'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    result={'source_scene':old['candidate_scene'],'source_sha256':old['candidate_sha256'],
        'candidate_scene':str(dest),'candidate_sha256':base.sha(dest),'action':r.ACTION,'frames':[1,r.FRAMES],'fps':r.FPS,
        'reference':old['reference'],'setup':source['setup'],'socket_hand_local':old['socket_hand_local'],
        'spear_hand_local':old['spear_hand_local'],'shield_forearm_local':old['shield_forearm_local'],
        'body_right_local':old['body_right_local'],'body_forward_local':old['body_forward_local'],
        'baseline_samples':baseline,'solved_frames':rows,'checks':checks,'direction_checks':extra,
        'recipe_sha256':{str(Path(__file__).relative_to(base.REPO)):base.sha(Path(__file__)),
                          str(Path(r.__file__).relative_to(base.REPO)):base.sha(Path(r.__file__))},
        'blender_version':bpy.app.version_string,'author_review':'pending','installed':False,
        'limitations':old['limitations'],'body_overlay':'R46 full-body donor action, plus a lean of '+str(r.LEAN_BACK_DEG)+' deg (wind-up) to +'+str(r.LEAN_IN_DEG)+' deg (stab) and a shoulder turn of '+str(r.TURN_OUT_DEG)+' to +'+str(r.TURN_IN_DEG)+' deg, distributed 30/35/35% across the three connected spine joints.',
        'author_direction':'All spear attacks need deeper pullback, right hand behind waist, shoulder rotation; first medium R123 candidate, 2026-10-07'}
    (OUT/'build_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R123 baked/checks',json.dumps({k:v for k,v in extra.items() if k!='samples'}),flush=True)
    if '--checks-only' not in sys.argv:render_review()

if __name__=='__main__':main()
