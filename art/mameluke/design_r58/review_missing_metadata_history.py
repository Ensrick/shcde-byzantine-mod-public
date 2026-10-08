"""Whole-pose cache replay and bounded lance-mount fitting; no new body motion."""
from pathlib import Path
import sys,json,math,time,hashlib
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r57'))
import scene
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
O=Path('D:/CodexArt/shcde-mameluke-design/design_r58');O.mkdir(parents=True,exist_ok=True)
OLD=Path('D:/CodexArt/shcde-mameluke-design/design_r57')
meta=json.loads((OLD/'bow_motion_basis.json').read_text())
zf=np.load(OLD/'bow_motion_basis.npz');cache={k:zf[k] for k in zf.files};zf.close()
old_receipt=json.loads((H.parent/'design_r57/rejected_carry_receipt.json').read_text())
rows={(r['aim'],r['index']):r for r in old_receipt['checks'] if r['mode']=='stationary'}
x=scene.build(receipt_path=H/'setup_receipt.json');g=x['g'];m=x['m'];s=x['s'];g['OUT']=O
rig=m['rig'];lance=m['by_name']['Mameluke_Arabic_Lance_R42'];shield=m['by_name']['Mameluke_Seljuk_Eagle_Shield_R28']

def upper(aim,i):
    name=x['bank'].AIMS[aim][0];key='stationary_'+name
    if i==120:i=0
    assert i%3==0
    basis={n:Matrix(v) for n,v in zip(meta[key]['bones'],cache[key+'_rider_basis'][i//3])}
    p=x['bank'].base.br.Pose(rig).fk(basis)
    bm=Matrix(cache[key+'_bow_matrix'][i//3]);a=cache[key+'_arrow_matrix'][i//3]
    am=None if np.isnan(a).any() else Matrix(a)
    nock=p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation
    return dict(pose=p,bow_m=bm,nock=nock,arrow=am,spear=m['stand']['spear'],p=rows[(name,i)]['donor']['source_phase'],time_s=i/30)

def pose(aim,i,mode):
    override=upper(aim,i) if i%3==0 else None
    return x['pose'](aim,i/30,mode,upper_override=override)

def contacts():
    bt=g['mesh_tree'](lance)
    objects=[s['flex'].obj,s['flex'].string]
    if not s['arrow'].hide_render:objects.append(s['arrow'])
    return {o.name:len(bt.overlap(g['mesh_tree'](o))) for o in objects}

# Prove the fast path against the original full solver before adjusting gear.
replay=[]
for mode in ('stationary','riding'):
    for aim in range(8):
        i=48 if aim==4 else 54
        _,_,native,_,_,_=x['pose'](aim,i/30,mode)
        before={n:g['surface'](m['by_name'][n])[0] for n in ('Cataphract_Varangian_Gloved_Hands_R2','Mameluke_Dark_Metal_Lamellar_R8')}
        _,_,cached,_,_,_=pose(aim,i,mode)
        err=x['bank'].matrix_error(native['pose'].m,cached['pose'].m)
        weapon_err=float(np.max(np.abs(np.array(native['bow_m'])-np.array(cached['bow_m']))))
        nock_err=(native['nock']-cached['nock']).length
        mesh_err=max(float(np.max(np.abs(g['surface'](m['by_name'][n])[0]-q))) for n,q in before.items())
        replay.append(dict(mode=mode,aim=x['bank'].AIMS[aim][0],index=i,pose_error=err,bow_matrix_error=weapon_err,nock_error_m=nock_err,mesh_error_m=mesh_err))
        print('## R58 replay',mode,aim,'errors',err,weapon_err,nock_err,mesh_err,flush=True)
        assert max(err,weapon_err,nock_err,mesh_err)<2e-5,'Whole-pose replay differs from original'
red=[]
for i in (48,75):
    pose(4,i,'stationary');red.append(dict(index=i,contacts=contacts()))
assert all(any(r['contacts'].values()) for r in red),'Failed carry was not reproduced'
(H/'replay_and_red.json').write_text(json.dumps(dict(replay=replay,red=red),indent=2))
print('## R58 original contacts reproduced',red,flush=True)

pose(0,0,'stationary')
S=rig.matrix_world@rig.pose.bones['spine_03'].matrix
L=S.inverted()@lance.matrix_world
qp,tp=g['surface'](lance);local_q=np.array([S.inverted()@Vector(v) for v in qp])
qs,ts=g['surface'](shield);local_shield=np.array([S.inverted()@Vector(v) for v in qs])
shield_tree=BVHTree.FromPolygons([Vector(v) for v in local_shield],ts,all_triangles=True)
# Union of the actually evaluated bow/string surfaces, in the spine frame.
union_q=[];union_t=[];total=0
for aim in range(8):
    for i in range(0,120,3):
        pose(aim,i,'stationary')
        inv=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()
        objects=[s['flex'].obj,s['flex'].string]
        if not s['arrow'].hide_render:objects.append(s['arrow'])
        for ob in objects:
            q,tr=g['surface'](ob)
            union_q.extend(inv@Vector(v) for v in q)
            union_t.extend(tuple(j+total for j in f) for f in tr);total+=len(q)
    print('## R58 gathered complete bow surface',x['bank'].AIMS[aim][0],flush=True)
tree=BVHTree.FromPolygons(union_q,union_t,all_triangles=True)
pose(0,0,'stationary')
S=rig.matrix_world@rig.pose.bones['spine_03'].matrix
up=S.to_3x3().col[1].normalized();back=Vector((0,1,0));back=(back-up*back.dot(up)).normalized()
back_local=(S.inverted().to_3x3()@back).normalized()
axis=L.to_3x3().col[2].normalized();pivot=L.translation-axis*L.translation.dot(axis)
candidates=[]
# Candidate space is explicitly bounded: <=12 cm outward, <=10 cm sideways,
# <=20 degree rigid yaw at the attachment. No scale, length or bone changes.
for push in (0,.02,.04,.06,.08,.10,.12):
    for side in (0,-.02,.02,-.04,.04,-.06,.06,-.08,.08,-.10,.10):
        for yaw in (0,-5,5,-10,10,-15,15,-20,20):
            delta=Matrix.Translation(back_local*push+Vector((side,0,0)))@Matrix.Translation(pivot)@Matrix.Rotation(math.radians(yaw),4,'Y')@Matrix.Translation(-pivot)
            q=[delta@Vector(v) for v in local_q]
            lt=BVHTree.FromPolygons(q,tp,all_triangles=True)
            bow_hits=len(tree.overlap(lt));shield_hits=len(shield_tree.overlap(lt))
            if not bow_hits and not shield_hits:
                score=push*push+side*side+(.0015*abs(yaw))**2
                candidates.append((score,push,side,yaw,delta))
        if candidates and candidates[-1][0]<.001:break
    if candidates and min(c[0] for c in candidates)<.001:break
assert candidates,'No bounded rigid back mount clears complete sampled bow bank'
_,push,side,yaw,delta=min(candidates,key=lambda v:v[0])
print('## R58 chosen rigid lance mount',push,side,yaw,flush=True)
old_carry=m['carry']
def corrected_carry():
    old_carry()
    S=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    lance.matrix_world=S@delta@L
m['carry']=corrected_carry
(H/'mount_fit.json').write_text(json.dumps(dict(push_out_m=push,side_m=side,yaw_deg=yaw,delta_spine=list(map(list,delta)),source_rel=list(map(list,L)),candidate_count=len(candidates),bow_union_vertices=len(union_q),bow_union_triangles=len(union_t),original_length_preserved=True,author_review='pending'),indent=2))

checks=[];pictures={}
indices=sorted(set(range(0,121,3))|{25,55,62,70,119})
for mode in ('stationary','riding'):
    for aim,(name,degrees,edit,root) in enumerate(x['bank'].AIMS):
        for i in indices:
            up,low,f,carry,bow,fitting=pose(aim,i,mode)
            donor=x['forward'].check(s,up,low,f,carry,bow,fitting)
            hits=contacts();shield_hits=len(g['mesh_tree'](lance).overlap(g['mesh_tree'](shield)))
            checks.append(dict(mode=mode,aim=name,index=i,donor=donor,lance_contacts=hits,shield_lance_pairs=shield_hits))
            assert not donor['failures'] and not any(hits.values()) and not shield_hits,('Corrected mount regression',mode,name,i,hits,donor['failures'])
            if i<120 and i%3==0:
                path=O/'frames'/mode/name/f'{i:03d}.png';g['shoot'](path,'game',384);pictures[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
            if i==55:
                for view in ('game','side'):g['shoot'](O/'probe'/f'{mode}_{name}_{view}.png',view,512)
        (H/'review_receipt.json').write_text(json.dumps(dict(checks=checks,frames=pictures,replay=replay,mount=dict(push_out_m=push,side_m=side,yaw_deg=yaw),author_review='pending',installed=False,scope='Complete four-second eight-aim standing/riding bow actions; R51j/R52/R56 retained. Lance rigid mount only changed.'),indent=2))
        print('## R58 complete clear action',mode,name,flush=True)
pose(0,0,'riding')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mameluke_R58_Live_Review_Setup.blend'))
print('## R58 complete bank',len(checks),'equipped checks',len(pictures),'native renders',flush=True)
