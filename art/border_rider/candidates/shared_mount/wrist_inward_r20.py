"""Slight inward wrist tilt with the restored source fist kept rigid."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import source_fist_r19 as source
base=source.base;r14=source.r14;fit=source.fit;audit=source.audit
OUT=base.ART/'border_rider/review/wrist_inward_r20'
TILT_DEG=8.

def tilt(stage,f,socket=None):
    before=source.frame(stage,f,socket);p=before['pose'].clone()
    # Character left bow leans toward torso: -X. World -Y is the hinge
    # for this small sideward tilt; never roll or deform individual fingers.
    inward=before['pose'].head('spine_03')-before['pose'].head('hand_l');inward.z=0;inward.normalize()
    shaft=before['bow_m'].to_3x3().col[2].normalized()
    axis=shaft.cross(inward).normalized()
    q=Quaternion(axis,math.radians(TILT_DEG));p.rotate('hand_l',q)
    delta=p.m['hand_l']@before['pose'].m['hand_l'].inverted()
    m=delta@before['bow_m'];bit=stage.kit['bit'];head=f['hp']['Head']
    out={**before,'pose':p,'bow_m':m,'reins':base.br.rein_path(head@bit[1],head@bit[-1],m.translation,m)}
    return out,{'tilt_deg':TILT_DEG,'inward_direction_actor':list(inward),'wrist_delta_mm':(p.head('hand_l')-before['pose'].head('hand_l')).length*1000}

def cup_seed(f):
    p=f['pose'];inv=p.m['hand_l'].inverted()
    row=(inv.to_3x3()@(p.head('index_01_l')-p.head('pinky_01_l'))).normalized()
    e1=row.cross(Vector((0,1,0))).normalized();e2=row.cross(e1).normalized()
    circles=[];along=[]
    for d in ('index','middle','ring','pinky'):
        pts=[inv@p.head(f'{d}_{i:02d}_l') for i in (1,2,3)]+[inv@p.tail(f'{d}_03_l')]
        xy=np.array([[v.dot(e1),v.dot(e2)] for v in pts]);A=np.column_stack((xy*2,np.ones(4)))
        center=np.linalg.lstsq(A,(xy*xy).sum(axis=1),rcond=None)[0][:2]
        circles.append(center);along.append(pts[0].dot(row))
    c=np.median(circles,axis=0);seed=e1*float(c[0])+e2*float(c[1])+row*float(np.mean(along))
    return seed,row

def main():
    OUT.mkdir(parents=True,exist_ok=True);ref=source.reference_snapshot();stage,frames,frozen=r14.prepare();source.validate_reference(stage,ref)
    f=source.frame(stage,frames[0]);seed,row=cup_seed(f)
    old=f['pose'].m['hand_l'].inverted()@f['bow_m']
    print('## R20 cup calibration seed',list(seed),'old center',list(old.translation),'axis',list(row),'oldaxis',list(old.to_3x3().col[2]),flush=True)
    r14.apply(stage,f);_,world=audit.hand_vertices(stage);inv=(stage.sc.rig.matrix_world@f['pose'].m['hand_l']).inverted()
    local={d:np.array([tuple(inv@v) for v in vs]) for d,vs in world.items()}
    axis=np.array(old.to_3x3().col[2].normalized());rows=[]
    for dx in np.arange(-.020,.0201,.004):
     for dy in np.arange(-.020,.0201,.004):
      for dz in np.arange(-.020,.0201,.004):
        center=np.array(seed)+np.array((dx,dy,dz));depth=0;deep=0;miss=0;contact={}
        for d,pts in local.items():
            q=pts-center;h=q@axis;keep=np.abs(h)<.050;q=q[keep];h=h[keep]
            pen=.0155-np.linalg.norm(q-np.outer(h,axis),axis=1)
            n=int(np.sum(pen>.002));touch=int(np.sum(np.abs(pen)<.003));dep=max(float(pen.max()),0) if len(pen) else 0
            deep+=n;depth=max(depth,dep);miss+=int(touch<2) if d!='thumb' else 0
            contact[d]={'deep_vertices':n,'contact_vertices':touch,'depth_mm':dep*1000}
        rows.append({'center':center.tolist(),'deep':deep,'depth_mm':depth*1000,'missing':miss,'contact':contact,'score':deep*10+depth*10000+miss*100+np.linalg.norm(center-np.array(seed))*20})
    rows.sort(key=lambda r:r['score']);selected=None
    for rec in rows[:40]:
        socket=old.copy();socket.translation=Vector(rec['center'])
        changed,rep=tilt(stage,frames[0],socket);r14.apply(stage,changed);contacts=r14.contacts(stage)
        bad={k:v for k,v in contacts.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs' and v}
        rec['outside_contacts']=bad
        if not bad and not rec['deep'] and not rec['missing']:selected=rec;break
    # A failed bow-fit is explicit; still provide the requested wrist comparison
    # without reintroducing the rejected finger wrap or claiming mount approval.
    # A failed fitting search must not silently replace the requested baseline.
    # Retain the R19 mount for this wrist-only review when no fit passes.
    socket=old.copy()
    if selected:socket.translation=Vector(selected['center'])
    checks=[]
    for f in frames:
        changed,rep=tilt(stage,f,socket);r14.apply(stage,changed)
        ids,pts=source.source_hand_local(stage);assert ids==ref['ids']
        err=float(np.max(np.abs(pts-np.array(ref['hand_local_coordinates']))));assert err<3e-6,err
        before=source.frame(stage,f,socket)['pose']
        for n in before.order:
            if n not in before.subtree('hand_l'):assert np.allclose(np.array(before.m[n]),np.array(changed['pose'].m[n]),atol=2e-6),n
        checks.append({'phase':f['p'],'source_fist_max_error_m':err,**rep})
    base.rs.setup_render(base.CFG,24);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R20_Inward_Wrist')
    for name,f in [('before',source.frame(stage,frames[0],socket)),('after',tilt(stage,frames[0],socket)[0])]:
        r14.apply(stage,f)
        for view,d in {'front':(0,1,-.12),'left':(-1,0,-.12),'threequarter':(-1,1,-.18)}.items():
            target=(f['pose'].head('upperarm_l')+f['pose'].head('hand_l'))*.5
            base.hc.gk.aim_camera(cam,stage.sc.rig.matrix_world@target,Vector(d),1.15)
            base.hc.gk.render_png(cam,OUT/f'{name}_{view}.png',(720,720))
        target=stage.sc.rig.matrix_world@f['bow_m'].translation
        base.hc.gk.aim_camera(cam,target,Vector((-1,1,-.18)),.34);base.hc.gk.render_png(cam,OUT/f'{name}_grip.png',(720,720))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for path in (Path(__file__),Path(source.__file__)):frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    result={'operation':'8 degree inward wrist tilt, bow follows hand rigidly; restored fingers retained.',
            'source_sha256':frozen,'source_reference_sha256':ref['source_sha256'],'checks':checks,'cup_seed':list(seed),'socket_hand_local':[list(r) for r in socket],
            'bow_fit_status':'sampled fit found' if selected else 'R19 mount retained; translation probe rejected; original mount refitting remains pending',
            'selected_fit':selected,'fit_candidates':rows[:5],'author_review':'pending','installed':False,
            'coverage':'32 idle pose shape/preservation samples and static Cycles views; other actions not checked.'}
    (OUT/'proof.json').write_text(json.dumps(result,indent=2));(HERE/'wrist_inward_r20_receipt.json').write_text(json.dumps(result,indent=2))
    print('## R20 wrist correction completed',result['bow_fit_status'],len(checks),flush=True)

if __name__=='__main__':main()
