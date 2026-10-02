"""Bake and validate R46: outward elbow plus a coordinated mounted body jab."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import body_jab_r46 as r
base=r.base;build=r.build;OUT=r.OUT

def blendkeys(a,b,w):
    x=np.array(a['controls'])*(1-w)+np.array(b['controls'])*w
    q=Quaternion(a['body_delta']).slerp(Quaternion(b['body_delta']),w)
    return x,q

def build_action(source,rig,body,arm):
    donor,reference=r.jab.donor_samples()
    # Initial guesses from the inspected low static keys. They are not accepted
    # output poses: all targets are refit, checked and baked on the current body.
    ready_seed=np.array([-32.12,-6.42,-18.87,84.15,-28.30,-25,12.])
    back_seed=np.array([-45,-16.19,-22.53,88.97,-34.22,-25,12.])
    reach_seed=np.array([41.08,16.35,-27.35,12.07,-14.21,-25,12.])
    ready=Vector((-.37,-.40,1.65));back=Vector((-.38,-.28,1.65));reach=Vector((-.38,-.78,1.69))
    body.pose(Quaternion());right,forward=body.frame()
    xready,rep=arm.solve(ready,build.matrices(rig,[arm.parent])[arm.parent],ready_seed,85,right,forward)
    start={'controls':xready.tolist(),'body_delta':list(Quaternion()),'metrics':rep}
    keys=[]
    for i in range(11):
        d=donor[i];delta=(d['chest']@donor[0]['chest'].inverted()).to_quaternion()
        if i<=4:
            w=max(0,min(1,(donor[0]['hand'].y-d['hand'].y)/(donor[0]['hand'].y-donor[4]['hand'].y)))
            target=back.lerp(reach,w);flex=100-70*w;progress=w;anticipate=1-w
            seed=back_seed*(1-w)+reach_seed*w
        else:
            w=max(0,min(1,(d['hand'].y-donor[4]['hand'].y)/(donor[10]['hand'].y-donor[4]['hand'].y)))
            target=reach.lerp(ready,w);flex=30+55*w;progress=1-w;anticipate=0
            seed=reach_seed*(1-w)+ready_seed*w
        q=r.body_delta(delta,progress,anticipate);body.pose(q);right,forward=body.frame()
        if i==10:x,metrics=xready.copy(),rep;q=Quaternion()
        else:x,metrics=arm.solve(target,build.matrices(rig,[arm.parent])[arm.parent],seed,flex,right,forward)
        keys.append({'donor_frame':i,'controls':x.tolist(),'body_delta':list(q),'metrics':metrics})
    action=bpy.data.actions.new(r.ACTION);rig.animation_data_create();rig.animation_data.action=action
    for frame in range(1,r.FRAMES+1):
        if frame<=7:x,q=blendkeys(start,keys[0],r.previous.ease((frame-1)/6))
        elif frame<=17:
            t=4*(frame-7)/10;i=min(3,int(t));x,q=blendkeys(keys[i],keys[i+1],t-i)
        elif frame<=20:x,q=np.array(keys[4]['controls']),Quaternion(keys[4]['body_delta'])
        elif frame<=43:
            t=4+6*(frame-20)/23;i=min(9,int(t));x,q=blendkeys(keys[i],keys[i+1],t-i)
        else:x,q=xready,Quaternion()
        body.pose(q);arm.apply(x)
        for n in source['setup']['controls'].values():rig.pose.bones[n].keyframe_insert('rotation_euler',frame=frame,group=n)
        for n in body.names:
            pb=rig.pose.bones[n]
            for prop in ('location','rotation_quaternion','scale'):pb.keyframe_insert(prop,frame=frame,group=n)
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    bpy.context.scene.render.fps=r.FPS;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=r.FRAMES
    bpy.context.scene.frame_set(1)
    return keys,reference,start

def complaint_checks(source,rig,body,baseline_basis):
    hinge=Vector(source['calibration']['hinge_upper']);records=[]
    bpy.context.scene.frame_set(1)
    chest0=build.matrices(rig,['spine_03'])['spine_03'].to_quaternion()
    for i in range(97):
        bpy.context.scene.frame_set(1+i//2,subframe=.5 if i%2 else 0)
        right,_=body.frame();m=build.matrices(rig,['upperarm_r','lowerarm_r','hand_r','spine_03'])
        s,e=(m[n].translation for n in ('upperarm_r','lowerarm_r'));u=(e-s).normalized()
        h=(m['upperarm_r'].to_3x3()@hinge).normalized();desired=(right-u*right.dot(u)).normalized()
        outward=(e-s).dot(right);angle=math.degrees(h.angle(desired))
        assert outward>=.040,('Inward elbow in chest frame',i,outward)
        assert angle<=30,('Elbow hinge faces inward',i,angle)
        for n in body.names:
            pb=rig.pose.bones[n];old=Matrix(baseline_basis[n]);now=pb.matrix_basis
            assert (now.translation-old.translation).length<4e-6,('Detached spine joint',i,n)
            assert (now.to_scale()-old.to_scale()).length<4e-6,('Spine stretch',i,n)
            local_angle=math.degrees(old.to_quaternion().rotation_difference(now.to_quaternion()).angle)
            assert min(local_angle,360-local_angle)<=20,('Excessive single-spine turn',i,n,local_angle)
        chest=math.degrees(chest0.rotation_difference(m['spine_03'].to_quaternion()).angle)
        chest=min(chest,360-chest)
        records.append({'frame':1+i/2,'elbow_outward_chest_m':outward,'hinge_outward_angle_deg':angle,
                         'chest_delta_deg':chest,'shoulder_forward_m':-s.y,'shoulder':list(s)})
    shoulder=max(x['shoulder_forward_m'] for x in records)-min(x['shoulder_forward_m'] for x in records)
    assert shoulder>.12,('Insufficient body-driven shoulder travel',shoulder)
    assert max(x['chest_delta_deg'] for x in records)>25,('Insufficient chest motion',max(x['chest_delta_deg'] for x in records))
    rejected=json.loads((OUT/'rejected_r45_diagnostic.json').read_text(encoding='utf-8'))
    failures=[x for x in rejected['samples'] if x['elbow_outward_chest_m']<.040 or x['hinge_outward_angle_deg']>30]
    assert len(failures)>70,'New guide failed to distinguish the rejected animation'
    for frame in (1,7,17,33,49):assert any(x['frame']==frame for x in failures),('Rejected key accepted',frame)
    bpy.context.scene.frame_set(1)
    return {'samples':records,'elbow_profile':{'minimum_outward_chest_m':.040,'maximum_hinge_outward_angle_deg':30},
            'minimum_elbow_outward_chest_m':min(x['elbow_outward_chest_m'] for x in records),
            'maximum_hinge_outward_angle_deg':max(x['hinge_outward_angle_deg'] for x in records),
            'body_driven_shoulder_travel_m':shoulder,'maximum_chest_delta_deg':max(x['chest_delta_deg'] for x in records),
            'rejected_r45_failures':len(failures),'rejected_r45_samples':len(rejected['samples']),
            'scope':'Rig/action-specific posed-chest elbow guide, three connected spine joints, and measurable body motion. Art-direction profile, not universal human limits.'}

def render_review():
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R46_BodyJab_Review')
    # Close cameras match R45 for comparison. Full horse is rotated only in camera
    # azimuth, keeping the native sprite-camera inclination while showing the flank.
    game=Matrix.Rotation(math.radians(-45),3,'Z')@Vector(base.hc.GAME_DIR)
    views=[('side',Vector((1,0,-.06)),Vector((-.22,-.5,1.7)),2.3),
           ('threequarter',Vector((1,1,-.12)),Vector((-.15,-.45,1.75)),2.3),
           ('full_horse',game,Vector((0,-.3,1.35)),4.2)]
    for view,d,target,scale in views:
        for frame in range(1,r.FRAMES+1,2):
            bpy.context.scene.frame_set(frame);base.hc.gk.aim_camera(cam,target,d,scale)
            dest=OUT/'frames'/view/f'{frame:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
        print('## R46 rendered',view,flush=True)
    shield=bpy.data.objects['BR_Chi_Rho_Shield_Arm'];original=shield.hide_render
    for view,d in [('front',(0,1,-.08)),('back',(0,-1,-.08)),('side_unobstructed',(1,0,-.06))]:
        shield.hide_render=view=='side_unobstructed'
        for frame in (7,17):
            bpy.context.scene.frame_set(frame);base.hc.gk.aim_camera(cam,Vector((-.22,-.38,1.8)),Vector(d),2.1)
            dest=OUT/'keys'/view/f'{frame:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
    shield.hide_render=original;bpy.context.scene.frame_set(1)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source,rig,body,arm,socket,shield_local,spear_local=r.prepare()
    basis={n:list(map(list,m)) for n,m in body.basis.items()}
    keys,reference,start=build_action(source,rig,body,arm)
    (OUT/'solved_keys_probe.json').write_text(json.dumps({'ready':start,'keys':keys},indent=2),encoding='utf-8')
    checks=r.previous.check_action(source,rig,socket,shield_local,spear_local)
    extra=complaint_checks(source,rig,body,basis)
    dest=OUT/'_work/Border_Rider_Body_Second_Jab_R46.blend';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest))
    old=json.loads((r.previous.OUT/'build_receipt.json').read_text(encoding='utf-8'))
    dependencies={}
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            p=Path(filename).resolve()
            if p.suffix=='.py' and p.is_relative_to(base.REPO) and p.is_file():dependencies[str(p.relative_to(base.REPO))]=base.sha(p)
    receipt={'source_scene':source['candidate_scene'],'source_sha256':source['candidate_sha256'],
            'rejected_comparison_scene':old['candidate_scene'],'rejected_comparison_sha256':old['candidate_sha256'],
            'candidate_scene':str(dest),'candidate_sha256':base.sha(dest),'action':r.ACTION,'frames':[1,r.FRAMES],'fps':r.FPS,
            'reference':reference,'keys':keys,'ready':start,'setup':source['setup'],
            'socket_hand_local':list(map(list,socket)),'spear_hand_local':list(map(list,spear_local)),
            'shield_forearm_local':list(map(list,shield_local)),'spine_source_basis':basis,
            'body_right_local':list(body.right_local),'body_forward_local':list(body.forward_local),
            'checks':checks,'complaint_checks':extra,'loaded_dependency_sha256':dependencies,
            'recipe_sha256':{str(Path(__file__).relative_to(base.REPO)):base.sha(Path(__file__)),
                            str(Path(r.__file__).relative_to(base.REPO)):base.sha(Path(r.__file__))},
            'blender_version':bpy.app.version_string,'author_review':'pending','installed':False,
            'limitations':old['limitations'],'preservation':'R44 original fists, meshes, material content and rigid sockets; horse/seat/legs fixed. R45 remains rejected. First attack unchanged.'}
    (OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R46 saved and checked',len(checks['samples']),'joint/grip/clearance +',len(extra['samples']),'body/elbow samples',flush=True)
    if '--checks-only' not in sys.argv:render_review()

if __name__=='__main__':main()
