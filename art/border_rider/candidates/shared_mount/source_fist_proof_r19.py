"""Lock source fist through idle; optional separate bow-mount feasibility probe."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import source_fist_r19 as restore
base=restore.base;r14=restore.r14;audit=restore.audit;fit=restore.fit;OUT=restore.OUT

def calibrate(stage,f):
    source=restore.frame(stage,f);r14.apply(stage,source)
    hand=source['pose'].m['hand_l'];old=hand.inverted()@source['bow_m']
    definition=base.ART/'shared_humanoid/candidates/uniform_scale/attachment_frames_uniform.json'
    seed=Vector(json.loads(definition.read_text())['body_sockets']['right_palm_shaft_grip']['translation_m']);seed.x=-seed.x
    _,world=audit.hand_vertices(stage)
    inv=(stage.sc.rig.matrix_world@hand).inverted()
    local={d:np.array([tuple(inv@p) for p in ps]) for d,ps in world.items()}
    axis=np.array(old.to_3x3().col[2].normalized());rows=[]
    for dx in np.arange(-.016,.0161,.004):
     for dy in np.arange(-.008,.0081,.004):
      for dz in np.arange(-.016,.0161,.004):
        center=np.array(seed)+np.array((dx,dy,dz));deep=0;depth=0;missing=0;grip={}
        for d,points in local.items():
            q=points-center;along=q@axis;q=q[np.abs(along)<=.045];along=along[np.abs(along)<=.045]
            radial=np.linalg.norm(q-np.outer(along,axis),axis=1);penetration=.0155-radial
            deepest=max(float(np.max(penetration)),0.) if len(radial) else 0.
            contact=int(np.sum(np.abs(penetration)<=.003));count=int(np.sum(penetration>.002))
            grip[d]={'contact_vertices':contact,'deep_vertices':count,'depth_mm':deepest*1000}
            depth=max(depth,deepest);deep+=count
            if d!='thumb':missing+=int(contact<2)
        score=deep*10+depth*10000+missing*100+float(np.linalg.norm(center-np.array(seed)))*20
        rows.append({'score':score,'center':center.tolist(),'depth_mm':depth*1000,'deep_vertices':deep,'missing_regions':missing,'grip':grip})
    rows.sort(key=lambda r:r['score'])
    for row in rows[:30]:
        socket=old.copy();socket.translation=Vector(row['center'])
        candidate=restore.frame(stage,f,socket);r14.apply(stage,candidate)
        contacts=r14.contacts(stage)
        bad={k:v for k,v in contacts.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs' and v}
        row['non_grip_contacts']=bad
        if not bad and row['deep_vertices']==0 and row['missing_regions']==0:
            return socket,{'method':'Original standing socket center mirrored as seed; bounded prop-only translation; preserve upright bow roll/axis.',
                           'socket_definition_sha256':base.sha(definition),'selected':row,'socket_hand_local':[list(r) for r in socket],'top_candidates':rows[:5]}
    (OUT/'fit_failure.json').write_text(json.dumps(rows[:30],indent=2))
    raise RuntimeError('Source fist restored; no safe bow mount found in bounded search')

def main():
    OUT.mkdir(parents=True,exist_ok=True);ref=restore.reference_snapshot()
    stage,frames,frozen=r14.prepare();restore.validate_reference(stage,ref)
    protected={o.name:fit.r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh,bpy.data.objects[base.warrior.ARMS]]}
    fit_bow='--fit-bow' in sys.argv
    socket,mount=calibrate(stage,frames[0]) if fit_bow else (None,{'status':'Old B3 socket invalid with restored fist; bow refitting deferred. Bounded translation-only probe rejected; see fit_failure.json.'})
    rows=[]
    for f in frames:
        new=restore.frame(stage,f,socket);r14.apply(stage,new)
        ids,points=restore.source_hand_local(stage);assert ids==ref['ids']
        delta=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert delta<3e-6,delta
        basis=new['pose'].basis(restore.digits(new['pose']))
        error=max(float(np.max(np.abs(np.array(m)-np.eye(4)))) for m in basis.values());assert error<3e-6
        row={'phase':f['p'],'source_fist_core_vertices':len(ids),'source_fist_max_coordinate_delta_m':delta,'digit_local_matrix_max_error':error}
        if fit_bow:
            _,points=audit.hand_vertices(stage);grip=audit.intrusion(stage,points,new['bow_m']);contacts=r14.contacts(stage)
            assert all(v==0 for k,v in contacts.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs'),contacts
            assert all(v['deep_penetration_vertices']==0 for v in grip.values()),grip
            row.update(grip=grip,contacts=contacts)
        rows.append(row)
    for name,sha in protected.items():assert fit.r12.fingerprint(bpy.data.objects[name].data)==sha,name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for path in (Path(__file__),Path(restore.__file__),Path(fit.__file__)):
        frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    receipt={'reference_scene_sha256':ref['source_sha256'],'source_sha256':frozen,'protected_meshes':protected,
             'restoration':'Neutral local channels on all 20 left digit/leaf bones recover baked standing source fist. Arm and wrist retained. Bow remount unapproved/deferred.',
             'mount':mount,'checks':rows,'author_review':'pending','installed':False,
             'coverage':'32 mounted idle fist-shape samples; real Cycles isolated static views in diagnosis. No valid bow mount, shooting, attacks, gait or continuous collision verification; fixed digit helper reusable only on this validated rig.'}
    (OUT/'proof.json').write_text(json.dumps(receipt,indent=2))
    (HERE/'source_fist_r19_receipt.json').write_text(json.dumps(receipt,indent=2))
    print('## R19 source fist locked over all idle poses',len(rows),'max reference delta',max(r['source_fist_max_coordinate_delta_m'] for r in rows),'mount',json.dumps(mount.get('selected',mount)),flush=True)

if __name__=='__main__':main()
