"""Open elbow instead of lowering the shoulder; stronger inward wrist/bow lean."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import arm_lower_r21 as r21
r20=r21.r20;source=r21.source;base=r21.base;r14=r21.r14
OUT=base.ART/'border_rider/review/elbow_open_r22'
ELBOW_OPEN_DEG=12.;BOW_TILT_DEG=24.

def joint_metrics(p):
    shoulder=p.head('upperarm_l');elbow=p.head('lowerarm_l');wrist=p.head('hand_l')
    upper=elbow-shoulder;fore=wrist-elbow
    hand=p.head('middle_01_l')-wrist
    return {'shoulder':list(shoulder),'elbow':list(elbow),'wrist':list(wrist),
            'upper_segment_m':upper.length,'forearm_segment_m':fore.length,
            'elbow_internal_deg':180-math.degrees(upper.angle(fore)),
            'metacarpal_forearm_deg':math.degrees(hand.angle(fore)),
            'upper_tail_elbow_gap_m':(p.tail('upperarm_l')-elbow).length,
            'lower_tail_wrist_gap_m':(p.tail('lowerarm_l')-wrist).length,
            'bone_axis_lengths':{n:list(np.linalg.svd(np.array(p.m[n])[:3,:3],compute_uv=False)) for n in ('upperarm_l','lowerarm_l','hand_l')}}

def frame(stage,f,socket):
    before,_=r20.tilt(stage,f,socket);p=before['pose'].clone()
    shoulder=p.head('upperarm_l');elbow=p.head('lowerarm_l');wrist=p.head('hand_l')
    upper=(elbow-shoulder).normalized();fore=(wrist-elbow).normalized()
    hinge=upper.cross(fore).normalized()
    p.rotate('lowerarm_l',Quaternion(hinge,math.radians(-ELBOW_OPEN_DEG)),pivot=elbow)
    carried=r21.carry(stage,before,p)
    inward=p.head('spine_03')-p.head('hand_l');inward.z=0;inward.normalize()
    shaft=carried['bow_m'].to_3x3().col[2].normalized()
    target=Vector((0,0,1))*math.cos(math.radians(BOW_TILT_DEG))+inward*math.sin(math.radians(BOW_TILT_DEG))
    turn=shaft.rotation_difference(target);p.rotate('hand_l',turn)
    after=r21.carry(stage,before,p)
    a=joint_metrics(before['pose']);b=joint_metrics(p)
    assert abs(b['elbow_internal_deg']-a['elbow_internal_deg']-ELBOW_OPEN_DEG)<.001,(a,b)
    for key in ('upper_segment_m','forearm_segment_m','upper_tail_elbow_gap_m','lower_tail_wrist_gap_m'):
        assert abs(a[key]-b[key])<2e-6,(key,a[key],b[key])
    for n in ('upperarm_l','lowerarm_l','hand_l'):
        assert np.allclose(a['bone_axis_lengths'][n],b['bone_axis_lengths'][n],atol=3e-6),n
    for n in p.order:
        if n not in p.subtree('lowerarm_l'):assert np.allclose(np.array(before['pose'].m[n]),np.array(p.m[n]),atol=2e-6),n
    for n in source.digits(p):assert np.allclose(np.array(p.basis([n])[n]),np.eye(4),atol=3e-6),n
    assert b['metacarpal_forearm_deg']<45,b
    return before,after,{'before':a,'after':b,'wrist_down_mm':(wrist.z-p.head('hand_l').z)*1000,
                         'bow_inward_deg':math.degrees(after['bow_m'].to_3x3().col[2].angle(Vector((0,0,1)))),
                         'wrist_correction_deg':math.degrees(turn.angle)}

def main():
    OUT.mkdir(parents=True,exist_ok=True);ref=source.reference_snapshot();stage,frames,frozen=r14.prepare();source.validate_reference(stage,ref)
    receipt=HERE/'wrist_inward_r20_receipt.json';prior=json.loads(receipt.read_text())
    for rel,sha in prior['source_sha256'].items():assert base.sha(base.REPO/rel)==sha,rel
    socket=Matrix(prior['socket_hand_local']);sel=r14.r9.r8.r7.selection()
    protected={o.name:r20.fit.r12.fingerprint(o.data) for o in [stage.kit['bow'],stage.kit['bow_string'],stage.kit['quiver'],stage.kit['tack'],stage.sc.horse_mesh,base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS]]}
    checks=[]
    for f in frames:
        before,after,rep=frame(stage,f,socket)
        r14.apply(stage,before);oldcontacts=r14.contacts(stage);oldarm=r14.r9.r8.r7.contacts(sel)
        r14.apply(stage,after);contacts=r14.contacts(stage);arm=r14.r9.r8.r7.contacts(sel)
        ids,points=source.source_hand_local(stage);assert ids==ref['ids']
        err=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert err<3e-6,err
        assert rep['wrist_down_mm']>0,rep
        checks.append({'phase':f['p'],'joint_check':rep,'source_fist_error_m':err,'contacts_before':oldcontacts,'contacts_after':contacts,'arm_before':oldarm,'arm_after':arm})
    print('## R22 first actual elbow/joint checks',json.dumps(checks[0]),flush=True)
    base.rs.setup_render(base.CFG,20);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R22_Actual_Elbow_Hinge')
    # Match the rejected R21 pose directly, rather than hiding that regression
    # with a different comparison baseline or camera target.
    _,rejected,_=r21.frame(stage,frames[0],socket)
    _,after,_=frame(stage,frames[0],socket)
    focus=(rejected['pose'].head('upperarm_l')+rejected['pose'].head('hand_l'))*.5
    for label,f in [('before',rejected),('after',after)]:
        r14.apply(stage,f)
        for view,d in {'front':(0,1,-.12),'left':(-1,0,-.12),'threequarter':(-1,1,-.18)}.items():
            base.hc.gk.aim_camera(cam,stage.sc.rig.matrix_world@focus,Vector(d),1.2)
            base.hc.gk.render_png(cam,OUT/f'{label}_{view}.png',(640,640))
    for name,sha in protected.items():assert r20.fit.r12.fingerprint(bpy.data.objects[name].data)==sha,name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for path in (Path(__file__),Path(r21.__file__),Path(r20.__file__),Path(source.__file__),receipt):frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    result={'operation':'Reset R21 shoulder change to R20; open internal elbow angle by 12 degrees at fixed elbow; wrist carries bow into 24 degree inward lean; source fist unchanged.',
            'source_sha256':frozen,'reference_sha256':ref['source_sha256'],'protected_meshes':protected,'checks':checks,
            'status':'Author-review candidate, no install; old bow-mount fit still pending.',
            'coverage':'32 idle joint lengths/connection gaps/scale and source fist checks; sampled equipment/body contacts, three actual static Cycles views. Skin cuff/joint visual quality requires review; no shooting/gait clearance claim.'}
    (OUT/'proof.json').write_text(json.dumps(result,indent=2));(HERE/'elbow_open_r22_receipt.json').write_text(json.dumps(result,indent=2))
    print('## R22 review finished',len(checks),flush=True)

if __name__=='__main__':main()
