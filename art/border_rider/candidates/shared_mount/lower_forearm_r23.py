"""Clearly open the elbow further, remove reins, retain accepted bow orientation."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import elbow_open_r22 as r22
source=r22.source;base=r22.base;r14=r22.r14;r20=r22.r20
OUT=base.ART/'border_rider/review/lower_forearm_r23'
EXTRA_ELBOW_OPEN_DEG=18.

def frame(stage,f,socket):
    _,before,_=r22.frame(stage,f,socket);p=before['pose'].clone()
    elbow=p.head('lowerarm_l');upper=(elbow-p.head('upperarm_l')).normalized();fore=(p.head('hand_l')-elbow).normalized()
    p.rotate('lowerarm_l',Quaternion(upper.cross(fore).normalized(),math.radians(-EXTRA_ELBOW_OPEN_DEG)),pivot=elbow)
    # Preserve the author's accepted bow lean/roll in actor space, moving the
    # complete source fist to its new location rather than rotating the bow alone.
    hand=before['pose'].m['hand_l'].copy();hand.translation=p.head('hand_l')
    p.set('hand_l',hand)
    out=r22.r21.carry(stage,before,p);out['reins']=[]
    a=r22.joint_metrics(before['pose']);b=r22.joint_metrics(p)
    assert abs(b['elbow_internal_deg']-a['elbow_internal_deg']-EXTRA_ELBOW_OPEN_DEG)<.001
    for k in ('upper_segment_m','forearm_segment_m','upper_tail_elbow_gap_m','lower_tail_wrist_gap_m'):assert abs(a[k]-b[k])<2e-6,k
    for n in p.order:
        if n not in p.subtree('lowerarm_l'):assert np.allclose(np.array(p.m[n]),np.array(before['pose'].m[n]),atol=2e-6),n
    assert np.allclose(np.array(out['bow_m'])[:3,:3],np.array(before['bow_m'])[:3,:3],atol=2e-6)
    return before,out,{'before':a,'after':b,'extra_elbow_open_deg':EXTRA_ELBOW_OPEN_DEG,
                      'hand_drop_from_r22_mm':(before['pose'].head('hand_l').z-p.head('hand_l').z)*1000,
                      'hand_below_elbow_mm':(elbow.z-p.head('hand_l').z)*1000}

def apply(stage,f,no_reins):
    r14.apply(stage,f)
    if no_reins:
        o=stage.kit['reins'];o.hide_render=True;o.hide_viewport=True
        assert len(o.data.vertices)==0 and len(o.data.polygons)==0
    else:
        stage.kit['reins'].hide_render=False;stage.kit['reins'].hide_viewport=False
    bpy.context.view_layer.update()

def main():
    OUT.mkdir(parents=True,exist_ok=True);ref=source.reference_snapshot();stage,frames,frozen=r14.prepare();source.validate_reference(stage,ref)
    receipt=HERE/'elbow_open_r22_receipt.json';prior=json.loads(receipt.read_text())
    for rel,sha in prior['source_sha256'].items():assert base.sha(base.REPO/rel)==sha,rel
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    sel=r14.r9.r8.r7.selection();checks=[]
    meshes={o.name:r20.fit.r12.fingerprint(o.data) for o in [stage.kit['bow'],stage.kit['bow_string'],stage.kit['quiver'],stage.kit['tack'],stage.sc.horse_mesh,base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS]]}
    for f in frames:
        before,after,rep=frame(stage,f,socket)
        apply(stage,before,False);oldcontacts=r14.contacts(stage)
        apply(stage,after,True);contacts=r14.contacts(stage);arm=r14.r9.r8.r7.contacts(sel)
        ids,pts=source.source_hand_local(stage);assert ids==ref['ids']
        err=float(np.max(np.abs(pts-np.array(ref['hand_local_coordinates']))));assert err<3e-6,err
        assert rep['hand_drop_from_r22_mm']>50 and rep['hand_below_elbow_mm']>10,rep
        checks.append({'phase':f['p'],'joint_check':rep,'source_fist_error_m':err,'contacts_before':oldcontacts,'contacts_after':contacts,'arm_body':arm,'reins_vertices':len(stage.kit['reins'].data.vertices)})
    print('## R23 elbow/hand',json.dumps(checks[0]),flush=True)
    base.rs.setup_render(base.CFG,20);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R23_Visible_Elbow_Opening')
    before,after,_=frame(stage,frames[0],socket);focus=(before['pose'].head('upperarm_l')+before['pose'].head('hand_l'))*.5
    for label,f in [('before',before),('after',after)]:
        apply(stage,f,label=='after')
        for view,d in {'front':(0,1,-.12),'left':(-1,0,-.12),'threequarter':(-1,1,-.18)}.items():
            base.hc.gk.aim_camera(cam,stage.sc.rig.matrix_world@focus,Vector(d),1.2)
            base.hc.gk.render_png(cam,OUT/f'{label}_{view}.png',(640,640))
    for name,sha in meshes.items():assert r20.fit.r12.fingerprint(bpy.data.objects[name].data)==sha,name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for path in (Path(__file__),Path(r22.__file__),receipt):frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    result={'operation':'Open elbow another 18 degrees beyond R22; remove reins; preserve exact accepted bow and hand orientation in actor space.',
            'source_sha256':frozen,'reference_sha256':ref['source_sha256'],'protected_meshes':meshes,'checks':checks,
            'author_review':'pending','installed':False,'coverage':'32 idle joint/shape and sampled contact checks; three real Cycles static comparisons. Other actions untested; source bow-mount fitting remains pending.'}
    (OUT/'proof.json').write_text(json.dumps(result,indent=2));(HERE/'lower_forearm_r23_receipt.json').write_text(json.dumps(result,indent=2))
    print('## R23 review finished',flush=True)

if __name__=='__main__':main()
