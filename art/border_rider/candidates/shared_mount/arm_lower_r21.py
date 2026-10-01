"""Lower the bow arm slightly and increase inward wrist tilt; source fist fixed."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import wrist_inward_r20 as r20
source=r20.source;base=r20.base;r14=r20.r14
OUT=base.ART/'border_rider/review/arm_lower_r21'
BOW_TILT_DEG=14.;ARM_LOWER_DEG=6.

def carry(stage,f,p):
    m=p.m['hand_l']@f['pose'].m['hand_l'].inverted()@f['bow_m']
    bit=stage.kit['bit'];head=f['hp']['Head']
    return {**f,'pose':p,'bow_m':m,'reins':base.br.rein_path(head@bit[1],head@bit[-1],m.translation,m)}

def frame(stage,f,socket):
    before,_=r20.tilt(stage,f,socket)
    p=before['pose'].clone()
    # Lower the complete chain around the shoulder, preserving its existing
    # elbow bend and forearm/wrist relationship rather than dragging the hand.
    ray=p.head('hand_l')-p.head('upperarm_l')
    axis=ray.normalized().cross(Vector((0,0,-1))).normalized()
    p.rotate('upperarm_l',Quaternion(axis,math.radians(ARM_LOWER_DEG)))
    # Set the final bow lean after lowering; shoulder rotation must not cancel
    # the requested additional tilt. Rotate the hand, not the prop alone.
    intermediate=carry(stage,before,p)
    inward=p.head('spine_03')-p.head('hand_l');inward.z=0;inward.normalize()
    shaft=intermediate['bow_m'].to_3x3().col[2].normalized()
    target=Vector((0,0,1))*math.cos(math.radians(BOW_TILT_DEG))+inward*math.sin(math.radians(BOW_TILT_DEG))
    wrist_turn=shaft.rotation_difference(target.normalized())
    p.rotate('hand_l',wrist_turn)
    after=carry(stage,before,p)
    b=p.basis();old=before['pose'].basis()
    digits=source.digits(p)
    for n in digits+['lowerarm_l']:assert np.allclose(np.array(b[n]),np.array(old[n]),atol=3e-6),n
    for n in p.order:
        if n not in p.subtree('upperarm_l'):assert np.allclose(np.array(p.m[n]),np.array(before['pose'].m[n]),atol=2e-6),n
    rep={'arm_lower_deg':ARM_LOWER_DEG,'wrist_correction_after_lowering_deg':math.degrees(wrist_turn.angle),
         'wrist_down_mm':(before['pose'].head('hand_l').z-p.head('hand_l').z)*1000,
         'elbow_down_mm':(before['pose'].head('lowerarm_l').z-p.head('lowerarm_l').z)*1000,
         'bow_axis_from_vertical_deg':math.degrees(after['bow_m'].to_3x3().col[2].angle(Vector((0,0,1))))}
    return before,after,rep

def main():
    OUT.mkdir(parents=True,exist_ok=True);ref=source.reference_snapshot();stage,frames,frozen=r14.prepare();source.validate_reference(stage,ref)
    receipt=HERE/'wrist_inward_r20_receipt.json';prior=json.loads(receipt.read_text())
    for rel,sha in prior['source_sha256'].items():assert base.sha(base.REPO/rel)==sha,rel
    socket=Matrix(prior['socket_hand_local']);sel=r14.r9.r8.r7.selection();checks=[]
    meshes={o.name:r20.fit.r12.fingerprint(o.data) for o in [stage.kit['bow'],stage.kit['bow_string'],stage.kit['quiver'],stage.kit['tack'],base.warrior._STATE['source'],stage.sc.horse_mesh,bpy.data.objects[base.warrior.ARMS]]}
    for f in frames:
        before,after,rep=frame(stage,f,socket)
        r14.apply(stage,before);oldarm=r14.r9.r8.r7.contacts(sel);oldcontacts=r14.contacts(stage)
        r14.apply(stage,after);arm=r14.r9.r8.r7.contacts(sel);contacts=r14.contacts(stage)
        ids,points=source.source_hand_local(stage);assert ids==ref['ids']
        error=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert error<3e-6,error
        assert rep['wrist_down_mm']>0
        checks.append({'phase':f['p'],**rep,'source_fist_max_error_m':error,'arm_before':oldarm,'arm_after':arm,'contacts_before':oldcontacts,'contacts_after':contacts})
    print('## R21 checked',len(checks),'wrist down mm',checks[0]['wrist_down_mm'],'elbow down mm',checks[0]['elbow_down_mm'],'bow inclination',checks[0]['bow_axis_from_vertical_deg'],flush=True)
    print('## R21 first contact comparison',json.dumps(checks[0]),flush=True)
    base.rs.setup_render(base.CFG,20);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R21_Lower_Bow_Arm')
    before,after,_=frame(stage,frames[0],socket)
    target=(before['pose'].head('upperarm_l')+before['pose'].head('hand_l'))*.5
    for name,f in [('before',before),('after',after)]:
        r14.apply(stage,f)
        for view,d in {'front':(0,1,-.12),'left':(-1,0,-.12),'threequarter':(-1,1,-.18)}.items():
            base.hc.gk.aim_camera(cam,stage.sc.rig.matrix_world@target,Vector(d),1.2)
            base.hc.gk.render_png(cam,OUT/f'{name}_{view}.png',(640,640))
    for name,sha in meshes.items():assert r20.fit.r12.fingerprint(bpy.data.objects[name].data)==sha,name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for path in (Path(__file__),Path(r20.__file__),Path(source.__file__),receipt):frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    result={'operation':'Lower upper-arm chain 6 degrees; correct wrist so final bow leans 14 degrees inward versus R20 8 degrees; carry bow/string/reins; original fist remains fixed.',
            'source_sha256':frozen,'source_reference_sha256':ref['source_sha256'],'protected_meshes':meshes,'checks':checks,
            'author_review':'pending','installed':False,'mount':'R20/R19 socket retained; original fitting remains pending.',
            'coverage':'32 mounted idle source-fist, non-arm preservation and sampled equipment/body contacts; three static Cycles views. Other actions and continuous contacts untested.'}
    (OUT/'proof.json').write_text(json.dumps(result,indent=2));(HERE/'arm_lower_r21_receipt.json').write_text(json.dumps(result,indent=2))
    print('## R21 review complete',flush=True)

if __name__=='__main__':main()
