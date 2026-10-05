"""Bring both walking arm chains inward on preserved R46; all other motion stays."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];PREV=HERE.parent/'walk_sway_arm_r46'
MEDIA=Path('D:/CodexArtReviews/sentinel_walk_arms_in_r47');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r47_checkpoint',PREV/'r46.py');prior=importlib.util.module_from_spec(sp);sp.loader.exec_module(prior)
n=prior.n;a=prior.a;review=prior.review;SOURCE=prior.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Walk_Arms_In_R47.blend'
ALLOWED=('clavicle_l','clavicle_r','upperarm_l','upperarm_r');INWARD={'l':10.,'r':10.};FORWARD=0.;PROTRACTION=12.
assert a.c.shot.sha(SOURCE)=='61c715dca3b10c68f7fec9cb1f5bd2f51ad41ffb7aeb0cd4707207d4cab05d35'
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.CLIPS={'walk':'Walk_Loop'};a.ACTIONS={'walk':'Sentinel_Walk_R47'};a.DURATIONS={'walk':1.2}
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8')
a.write=write
pose=prior.pose;contacts=prior.contacts
def arm_metrics(p):
    return {s:{'hand_side_from_shoulder_m':abs((p.head('hand_'+s)-p.head('upperarm_'+s)).x),'upperarm_side_angle_deg':math.degrees(math.atan2(abs((p.head('lowerarm_'+s)-p.head('upperarm_'+s)).x),-(p.head('lowerarm_'+s)-p.head('upperarm_'+s)).z))} for s in 'lr'}
def fitted(sen,b,angles=INWARD,forward=FORWARD,protraction=PROTRACTION):
    before=pose(sen,b);p=before.clone()
    for side in 'lr':p.rotate('clavicle_'+side,Quaternion(Vector((0,0,1)),math.radians(protraction*(-1 if side=='l' else 1))))
    for side in 'lr':p.rotate('upperarm_'+side,Quaternion(Vector((0,1,0)),math.radians(angles[side]*(1 if side=='l' else -1))))
    for side in 'lr':p.rotate('upperarm_'+side,Quaternion(Vector((1,0,0)),math.radians(-forward)))
    clean={name:Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()};p=pose(sen,clean)
    error=max(abs(clean[name][i][k]-Matrix(b[name])[i][k]) for name in clean if name not in ALLOWED for i in range(4) for k in range(4));assert error<2e-5
    protected=set(p.m)-set(p.subtree('clavicle_l'))-set(p.subtree('clavicle_r'));world=max(abs(p.m[name][i][k]-before.m[name][i][k]) for name in protected for i in range(4) for k in range(4));assert world<2e-5
    return p,{'old':arm_metrics(before),'new':arm_metrics(p),'protected_local_error':error,'protected_world_error':world,'right_elbow_deg':a.a.signed_bend(p),'left_elbow_deg':a.a.left_signed(p),'wrist_deg':{s:a.c.br.wrist_bend(p,s,sen.grip[s]['straight']) for s in 'lr'}}
def grid():
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((PREV/'fitted.json').read_text())['basis']['walk'];sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);rows=[]
    for delta in (8.,12.,16.):
        records=[]
        for j in (0,16,32,48):
            p,rec=fitted(sen,data[j],{'l':delta,'r':delta});c=contacts(sen,p,j,sel,allowed);records.append(dict(c,metrics=rec));
        row={'inward_deg':delta,'rows':records,'hits':sum(c['body']+sum(c['quiver'].values())+sum(c['props'].values()) for c in records)};rows.append(row);print('## R47 grid',row,flush=True)
    write('grid.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':rows,'coverage':'Four equipped sample keys per angle trial only; full native and pixels separate.'})
def prepare():
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((PREV/'fitted.json').read_text());rows=[];records=[];checks=[];sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);root=a.m.prior.prior.source;root.OUT=OUT
    for j,b in enumerate(data['basis']['walk']):
        p,rec=fitted(sen,b);rows.append(p.basis());records.append(dict(rec,phase=j/64))
        if j%4==0:
            c=contacts(sen,p,j,sel,allowed);checks.append(c);print('## R47 recipe',j,rec,c,flush=True)
        if j in (0,16,32):
            f=a.frame(sen,p,'walk',j)
            for label,angle in [('front',0),('right',90),('quarter',45)]:root.render(sen,f,'recipe_'+label,angle)
    data['basis']={'walk':rows};data['source_sha256']=a.c.shot.sha(SOURCE);data['source_action']='Sentinel_Walk_R46';data.pop('walking_correction',None);data['arm_correction']={'inward_deg':INWARD,'forward_deg':FORWARD,'shoulder_protraction_deg':PROTRACTION,'allowed_local_joints':ALLOWED,'preserved':'All other local controls, entire non-shoulder/arm world motion, original wrist/finger/grip and190 source actions/assets.'}
    write('fitted.json',data);write('scope_recipe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':records});write('recipe_contacts.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':checks,'coverage':'Seventeen equipped fitted keys; full saved key/midpoint contacts and pixels separate.'});write('fit_metrics.json',json.loads((PREV/'fit_metrics.json').read_text()))
    check_recipe()
def check_recipe():
    prior.HERE=HERE;prior.SOURCE=SOURCE;prior.check_recipe();rec=json.loads((HERE/'recipe_check.json').read_text());rec['coverage']='All65 fitted R47 keys: angular continuity with original R46 spine/head/hip/leg/foot motion, fingers and timing. Full native and equipped contacts/pixels separate.';write('recipe_check.json',rec)
def build():
    rows=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert len(rows)==17 and all(c['body']==0 and not sum(c['quiver'].values()) and not sum(c['props'].values()) for c in rows)
    n.build();bpy.data.actions[a.ACTIONS['walk']]['review']='R47 author-requested both walking arms closer to sides; pending author';bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False);rec=json.loads((HERE/'preservation.json').read_text());rec['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',rec)
def scope():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG];sen=type('S',(),{'rig':rig});rows=[]
    for j in range(129):
        table=[]
        for version in ('R46','R47'):
            rig.animation_data.action=bpy.data.actions['Sentinel_Walk_'+version];t=1+j/128*1.2*a.FPS;bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update();table.append(pose(sen,{b.name:b.matrix_basis.copy() for b in rig.pose.bones}))
        old,p=table;bs=p.basis();before=old.basis();local=max(abs(bs[name][i][k]-before[name][i][k]) for name in bs if name not in ALLOWED for i in range(4) for k in range(4));protected=set(p.m)-set(p.subtree('clavicle_l'))-set(p.subtree('clavicle_r'));world=max(abs(p.m[name][i][k]-old.m[name][i][k]) for name in protected for i in range(4) for k in range(4));om=arm_metrics(old);nm=arm_metrics(p)
        assert local<2e-5 and world<2e-5
        for side in 'lr':assert om[side]['hand_side_from_shoulder_m']-nm[side]['hand_side_from_shoulder_m']>.025 and nm[side]['upperarm_side_angle_deg']<om[side]['upperarm_side_angle_deg']
        rows.append({'phase':j/128,'old':om,'new':nm,'protected_local_error':local,'protected_world_error':world,'right_elbow_deg':a.a.signed_bend(p),'left_elbow_deg':a.a.left_signed(p)})
    write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'allowed_local_joints':ALLOWED,'rows':rows,'coverage':'Saved R46/R47 at every key and midpoint: only clavicle_l/r and upperarm_l/r locals change; all non-shoulder/arm world motion and remaining locals protected. Actual hand spread and upper-arm side angle measured. Contacts/pixels separate.'})
def clips():
    prior.HERE=HERE;prior.SOURCE=SOURCE;prior.CANDIDATE=CANDIDATE;prior.OUT=OUT;prior.clips();rec=json.loads((HERE/'review_inputs.json').read_text());rec['source_action']='Sentinel_Walk_R46';write('review_inputs.json',rec)
def proof():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for version in ('R46','R47'):
        a.ACTIONS={'walk':'Sentinel_Walk_'+version}
        for j in (0,8,16,24):
            f=n.native(sen,'walk',j/32);f['phase']=j+1
            for view,angle in [('front',0),('right',90)]:root.render(sen,f,'proof_'+version+'_'+view,angle)
    a.ACTIONS={'walk':'Sentinel_Walk_R47'}
    for obj in sen.review_shield:obj.hide_render=True
    for j in (0,8,16,24):
        f=n.native(sen,'walk',j/32);f['phase']=j+1;root.render(sen,f,'diagnostic_no_shield_right',90)
    for obj in sen.review_shield:obj.hide_render=False
def audit():
    review.audit();rec=json.loads((HERE/'audit.json').read_text());rec['limitations']=rec['limitations'].replace('across both complete reopened loops','across complete R47 walk').replace('Run includes deliberate flight.','');write('audit.json',rec)
if __name__=='__main__':{'grid':grid,'prepare':prepare,'check-recipe':check_recipe,'build':build,'fresh':n.fresh,'scope':scope,'audit':audit,'clips':clips,'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
