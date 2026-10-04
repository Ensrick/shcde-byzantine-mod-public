"""Connected mounted directional audition over the approved R67 cycle.

Horse, seat and legs stay fixed. Turn the connected spine chain, then refit
both complete arms to the carried bow/palm targets. No detached upper mesh
rotation and no finger edits. Limits here are local controls, not clinical ROM.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_elbow_r67 as source
c=source.c;base=source.base
OUT=HERE.parents[1]/'review/shoot_directions_r68'
AIMS=[('forward',0),('forward_right',-45),('right',-90),('rear_right',-135),('rear',-180),('rear_left',135),('left',90),('forward_left',45)]

def weight(phase):
    if phase<=12:return 0.
    if phase<18:return source.old.smooth((phase-12)/6)
    if phase<=22:return 1.
    if phase<26:return 1-source.old.smooth((phase-22)/4)
    return 0.

def turn(s,frame,degrees):
    original=frame['pose'];p=original.clone();yaw=degrees*weight(frame['p'])
    torso=max(-120,min(120,yaw))
    for n,fraction in [('spine_01',.30),('spine_02',.35),('spine_03',.35)]:
        p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(torso*fraction)))
    carry=p.m['spine_03']@original.m['spine_03'].inverted()
    centre=(p.head('upperarm_l')+p.head('upperarm_r'))/2
    extra=Matrix.Translation(centre)@Matrix.Rotation(math.radians(yaw-torso),4,'Z')@Matrix.Translation(-centre)
    weapon=extra@carry
    lift={13:.065,14:.035,24:.035,25:.035}.get(frame['p'],0) if degrees else 0
    weapon=Matrix.Translation(Vector((0,0,lift)))@weapon
    # One common translation preserves bow, string, arrow and both palm
    # relationships. Never silently clamp the wrist and leave its weapon behind.
    correction=Vector()
    for _ in range(8):
        changed=False
        for side in 'lr':
            target=(weapon@original.m['hand_'+side]).translation+correction
            delta=target-p.head('upperarm_'+side)
            reach=p.length['upperarm_'+side]+p.length['lowerarm_'+side]-.012
            if delta.length>reach:
                correction-=delta.normalized()*(delta.length-reach);changed=True
        if not changed:break
    assert correction.length<.18,'Directional bow block moved too far'
    weapon=Matrix.Translation(correction)@weapon
    targets={side:weapon@original.m['hand_'+side] for side in 'lr'}
    for side in 'lr':
        pole=weapon@original.head('lowerarm_'+side)-p.head('upperarm_'+side)
        if side=='l':
            p=c.fit.fit_arm(p,targets[side],pole,s['left_cal']);c.roll_outward(s,p)
        else:p=source.old.fit_target(s,p,targets[side],pole)
    # The right fist follows the same real palm after the rear turn/release;
    # relax the wrist rigidly, refitting the whole arm, never its fingers.
    palm=targets['r']@s['stage'].sc.grip['r']['socket'].translation
    for _ in range(4):
        fore=(p.head('hand_r')-p.head('lowerarm_r')).normalized();axis=source.old.physical(p);bend=axis.angle(fore)
        if bend<=math.radians(30):break
        q=Quaternion().slerp(axis.rotation_difference(fore),1-math.radians(28)/bend)
        rotation=q.to_matrix()@p.m['hand_r'].to_3x3()
        targets['r']=Matrix.Translation(palm-rotation@s['stage'].sc.grip['r']['socket'].translation)@rotation.to_4x4()
        p=source.old.fit_target(s,p,targets['r'],p.head('lowerarm_r')-p.head('upperarm_r'))
    f={**frame,'pose':p,'bow_m':weapon@frame['bow_m'],'nock':weapon@frame['nock'],
       'arrow':weapon@frame['arrow'] if frame.get('arrow') is not None else None,
       'spear':carry@frame['spear']}
    f['strap']=base.br.strap_path(p,s['stage'].kit['anchors'],f['spear'])
    report=dict(aim_degrees=degrees,turn_weight=weight(frame['p']),torso_turn_deg=torso,common_weapon_translation_m=list(correction),bow_lift_m=lift,
        right_palm_error_m=((p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation)-palm).length,
        arm_target_error_m={side:(p.head('hand_'+side)-targets[side].translation).length for side in 'lr'},
        lower_body_error=max(float(np.abs(np.array(p.m[n])-np.array(original.m[n])).max()) for n in p.order if n not in p.subtree('spine_01')),
        wrist_bend_deg={'l':math.degrees(c.fit.physical_hand(p).col[1].angle((p.head('hand_l')-p.head('lowerarm_l')).normalized())),
                        'r':math.degrees(source.old.physical(p).angle((p.head('hand_r')-p.head('lowerarm_r')).normalized()))},
        limb_length_error_m=max(abs((p.head(b)-p.head(a)).length-p.length[a]) for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')]))
    return f,report

def apply(s,f,degrees):
    f,r=turn(s,f,degrees);c.fit.apply_frame(s,f);r['bow']=s['flex'].apply(f);bpy.context.view_layer.update()
    r['elbow_contacts']=source.contacts(s,f['pose']);r['shield_contacts']=c.old.contacts(s)
    ids,pts=c.old.prior.source.source_hand_local(s['stage'])
    r['original_fist_error_m']=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max())
    assert ids==s['reference']['ids'] and r['original_fist_error_m']<5e-6
    assert r['lower_body_error']<3e-6 and r['limb_length_error_m']<3e-6
    assert r['right_palm_error_m']<3e-6
    return f,r

def main():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_probe').mkdir(exist_ok=True)
    s=source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R68_Connected_Aims')
    base.hc.gk.aim_camera(cam,Vector((0,-.25,1.75)),Vector((-1,1,-.18)),2.65)
    report=[]
    for i in (7,19,27):
        f,_=source.apply(s,i,rows)
        for name,degrees in AIMS:
            try:
                new,r=apply(s,f,degrees);r.update(phase=i+1,aim=name)
                path=OUT/'_probe'/f'{name}_{i+1:02d}.png';base.hc.gk.render_png(cam,path,(512,512))
                r['image']=str(path.relative_to(OUT))
            except Exception as exc:r=dict(phase=i+1,aim=name,error=str(exc))
            report.append(r);print('## R68 probe',i+1,name,r.get('arm_target_error_m'),r.get('shield_contacts'),flush=True)
    (OUT/'probe.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
