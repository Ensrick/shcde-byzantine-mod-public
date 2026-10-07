"""R117: bake the R47 jab with a deeper recoil and a shoulder turn over the R46 source.

Same procedure as build_straight_jab_r47.py (per-frame R46 spine restore, body
overlay, bounded native arm solve along the straight spear line, linear keys),
with straight_jab_r117 targets and overlay. Its own checks: the R47 spear-line,
elbow and protected-bone checks unchanged; the per-joint spine overlay limit
is 11 deg (R47: 4.5) because the turn is the requested change; recoil must be
at least 10 cm deeper than R47's.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import straight_jab_r47 as r47
import straight_jab_r117 as r
base=r.base;build=r.build;OUT=r.OUT

def target(frame):
    ease=r.r.previous.ease
    if frame<=7:return r.READY.lerp(r.BACK,ease((frame-1)/6))
    if frame<=17:return r.BACK.lerp(r.REACH,ease((frame-7)/10))
    if frame<=20:return r.REACH.copy()
    if frame<=43:return r.REACH.lerp(r.READY,ease((frame-20)/23))
    return r.READY.copy()

def actual_checks(old,source,rig,body,baseline):
    original_source=[Vector(row['grip']) for row in baseline]
    samples=[];socket=Matrix(old['socket_hand_local']);spear=bpy.data.objects['BR_Spear']
    hinge=Vector(source['calibration']['hinge_upper'])
    for i in range(97):
        f=1+i/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f))
        m=build.matrices(rig,['hand_r','upperarm_r','lowerarm_r'])
        p=(rig.matrix_world@m['hand_r']@socket).translation;d=spear.matrix_world.to_3x3().col[2].normalized()
        pitch=math.degrees(math.asin(d.z));yaw=math.degrees(math.atan2(d.x,-d.y))
        assert -12<pitch<-4,('Spear no longer aims slightly down',f,pitch)
        assert abs(yaw)<3,('Spear sweeps sideways',f,yaw)
        right,_=body.frame();s,e=(m[n].translation for n in ('upperarm_r','lowerarm_r'));u=(e-s).normalized()
        h=(m['upperarm_r'].to_3x3()@hinge).normalized();desired=(right-u*right.dot(u)).normalized()
        outward=(e-s).dot(right);angle=math.degrees(h.angle(desired))
        assert outward>=.040,('Inward elbow',f,outward)
        assert angle<=30,('Wrong elbow hinge orientation',f,angle)
        samples.append({'frame':f,'grip':list(p),'shaft':list(d),'pitch_deg':pitch,'yaw_deg':yaw,
                        'elbow_outward_chest_m':outward,'hinge_outward_angle_deg':angle})
    back=Vector(samples[12]['grip']);reach=Vector(samples[32]['grip']);oldback=original_source[6];oldreach=original_source[16]
    stroke=back.y-reach.y;oldstroke=oldback.y-oldreach.y
    r47back=json.loads((r47.OUT/'build_receipt.json').read_text(encoding='utf-8'))['direction_checks']['samples'][12]['grip']
    assert back.y-r47back[1]>.10,('Recoil not meaningfully deeper than R47',back.y-r47back[1])
    assert stroke>oldstroke*1.05,('Thrust not longer',stroke,oldstroke)
    def line_distance(p,a,b):
        ab=b-a;t=max(0,min(1,(p-a).dot(ab)/ab.length_squared))
        return (p-(a+ab*t)).length
    stroke_samples=[x for x in samples if 7<=x['frame']<=17]
    grip_dev=max(line_distance(Vector(x['grip']),back,reach) for x in stroke_samples)
    tip0=back+Vector(samples[12]['shaft'])*1.4;tip1=reach+Vector(samples[32]['shaft'])*1.4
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
    return {'samples':samples,'pullback_added_m':back.y-oldback.y,'pullback_added_vs_r47_m':back.y-r47back[1],'forward_stroke_m':stroke,
        'r46_forward_stroke_m':oldstroke,'stroke_increase_percent':100*(stroke/oldstroke-1),
        'maximum_grip_line_deviation_m':grip_dev,'maximum_tip_line_deviation_m':tip_dev,
        'minimum_pitch_deg':min(x['pitch_deg'] for x in samples),'maximum_pitch_deg':max(x['pitch_deg'] for x in samples),
        'maximum_abs_yaw_deg':max(abs(x['yaw_deg']) for x in samples),
        'protected_bone_frame_comparisons':count,'maximum_protected_bone_error':maximum,
        'maximum_single_spine_overlay_deg':spine_overlay,
        'scope':'97 evaluated half-frame samples, original palm socket and shaft endpoint. Not a continuous-collision proof or visual approval.'}

def render_review():
    # Reuse the exact R46 cameras/lighting, directing only its output destination.
    oldout=r.previous.OUT
    try:r.previous.OUT=OUT;r.previous.render_review()
    finally:r.previous.OUT=oldout

def main():
    OUT.mkdir(parents=True,exist_ok=True);old,source,rig,body,arm=r.receipt()
    original=rig.animation_data.action;allowed=set(source['setup']['controls'].values())|set(body.names)
    baseline=[]
    for frame in range(1,r.FRAMES+1):
        bpy.context.scene.frame_set(frame)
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
        bpy.context.view_layer.update();r.pullback_body(rig,body,frame)
        right,forward=body.frame();parent=build.matrices(rig,[arm.parent])[arm.parent]
        seed=np.array(row['controls'])
        if frame>=43 and rows:x=np.array(rows[0]['controls']);rep={'closing_hold':True}
        else:x,rep=arm.solve(target(frame),parent,seed,row['controls'][3],right,forward);rep['torso_yaw_deg']=r.yaw(frame)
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
        print('## R117 fit motion',json.dumps(sorted(changes,key=lambda x:-x['speed_deg_s'])[:5]),flush=True)
        return
    checks=r.r.previous.check_action(source,rig,Matrix(old['socket_hand_local']),Matrix(old['shield_forearm_local']),Matrix(old['spear_hand_local']))
    extra=actual_checks(old,source,rig,body,baseline)
    dest=OUT/'_work/Border_Rider_Low_Jab_Shoulder_Turn_R117.blend';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest))
    result={'source_scene':old['candidate_scene'],'source_sha256':old['candidate_sha256'],
        'candidate_scene':str(dest),'candidate_sha256':base.sha(dest),'action':r.ACTION,'frames':[1,r.FRAMES],'fps':r.FPS,
        'reference':old['reference'],'setup':source['setup'],'socket_hand_local':old['socket_hand_local'],
        'spear_hand_local':old['spear_hand_local'],'shield_forearm_local':old['shield_forearm_local'],
        'body_right_local':old['body_right_local'],'body_forward_local':old['body_forward_local'],
        'baseline_samples':baseline,'solved_frames':rows,'checks':checks,'direction_checks':extra,
        'recipe_sha256':{str(Path(__file__).relative_to(base.REPO)):base.sha(Path(__file__)),
                          str(Path(r.__file__).relative_to(base.REPO)):base.sha(Path(r.__file__))},
        'blender_version':bpy.app.version_string,'author_review':'pending','installed':False,
        'limitations':old['limitations'],'body_overlay':'R46 full-body donor action, plus the R47 -12/+4 degree pitch anticipation and a shoulder turn of '+str(r.TURN_OUT_DEG)+' deg (wind-up, out) to +'+str(r.TURN_IN_DEG)+' deg (strike, in), both distributed 30/35/35% across the three connected spine joints.',
        'author_direction':'He needs to recoil the weapon back more and turn his shoulders out and in to make the strike more convincing (2026-10-06)'}
    (OUT/'build_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R117 baked/checks',json.dumps({k:v for k,v in extra.items() if k!='samples'}),flush=True)
    if '--checks-only' not in sys.argv:render_review()

if __name__=='__main__':main()
