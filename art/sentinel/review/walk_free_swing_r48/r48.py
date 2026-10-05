"""Restore visible sagittal free-arm walking swing on the narrow R47 carry."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];PREV=HERE.parent/'walk_arms_in_r47'
MEDIA=Path('D:/CodexArtReviews/sentinel_walk_free_swing_r48');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r48_checkpoint',PREV/'r47.py');prior=importlib.util.module_from_spec(sp);sp.loader.exec_module(prior)
n=prior.n;a=prior.a;review=prior.review;SOURCE=prior.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Walk_Free_Swing_R48.blend'
ALLOWED=('clavicle_r','upperarm_r');AMPLITUDE=12.;BIAS=0.;SHOULDER=8.;OUTWARD=7.
assert a.c.shot.sha(SOURCE)=='ca9119e763df8f2a822e308fd64ae36075c03b3d4ce5a328f511cdc8b1988ea4'
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.CLIPS={'walk':'Walk_Loop'};a.ACTIONS={'walk':'Sentinel_Walk_R48'};a.DURATIONS={'walk':1.2}
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8')
a.write=write
pose=prior.pose;contacts=prior.contacts
def metrics(p):
    hand=p.head('hand_r')-p.head('upperarm_r');upper=p.head('lowerarm_r')-p.head('upperarm_r')
    return {'hand_shoulder_x_m':hand.x,'hand_shoulder_y_m':hand.y,'hand_shoulder_z_m':hand.z,'upperarm_forward_deg':math.degrees(math.atan2(-upper.y,-upper.z)),'upperarm_side_deg':math.degrees(math.atan2(abs(upper.x),-upper.z))}
def fitted(sen,b,u,amplitude=AMPLITUDE,bias=BIAS,shoulder=SHOULDER,outward=OUTWARD):
    before=pose(sen,b);p=before.clone();delta=bias+amplitude*math.cos(2*math.pi*u)
    p.rotate('clavicle_r',Quaternion(Vector((0,0,1)),math.radians(shoulder)))
    p.rotate('upperarm_r',Quaternion(Vector((0,1,0)),math.radians(outward)))
    p.rotate('upperarm_r',Quaternion(Vector((1,0,0)),math.radians(-delta)))
    clean={name:Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()};p=pose(sen,clean)
    local=max(abs(clean[name][i][k]-Matrix(b[name])[i][k]) for name in clean if name not in ALLOWED for i in range(4) for k in range(4));protected=set(p.m)-set(p.subtree('clavicle_r'));world=max(abs(p.m[name][i][k]-before.m[name][i][k]) for name in protected for i in range(4) for k in range(4));assert local<2e-5 and world<2e-5
    assert abs(metrics(p)['hand_shoulder_x_m'])<.14
    return p,{'phase':u,'old':metrics(before),'new':metrics(p),'added_swing_deg':delta,'protected_local_error':local,'protected_world_error':world,'right_elbow_deg':a.a.signed_bend(p),'right_wrist_deg':a.c.br.wrist_bend(p,'r',sen.grip['r']['straight'])}
def grid():
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((PREV/'fitted.json').read_text())['basis']['walk'];sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);rows=[]
    for amplitude in (8.,12.,16.):
        checks=[]
        for j in (0,16,32,48):
            p,rec=fitted(sen,data[j],j/64,amplitude);c=contacts(sen,p,j,sel,allowed);checks.append(dict(c,metrics=rec))
        row={'amplitude_deg':amplitude,'rows':checks,'hits':sum(c['body']+sum(c['quiver'].values())+sum(c['props'].values()) for c in checks)};rows.append(row);print('## R48 grid',row,flush=True)
    write('grid.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':rows,'coverage':'Four equipped fitted keys per hypothesis only; complete native/pixels separate.'})
def prepare():
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((PREV/'fitted.json').read_text());rows=[];records=[];checks=[];sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);root=a.m.prior.prior.source;root.OUT=OUT
    for j,b in enumerate(data['basis']['walk']):
        p,rec=fitted(sen,b,j/64);rows.append(p.basis());records.append(rec)
        if j%4==0:
            c=contacts(sen,p,j,sel,allowed);checks.append(c);print('## R48 recipe',j,rec,c,flush=True)
        if j in (0,16,32):
            f=a.frame(sen,p,'walk',j)
            for label,angle in [('front',0),('right',90),('quarter',45)]:root.render(sen,f,'recipe_'+label,angle)
    data['basis']={'walk':rows};data['source_sha256']=a.c.shot.sha(SOURCE);data['source_action']='Sentinel_Walk_R47';data['free_swing_correction']={'added_amplitude_deg':AMPLITUDE,'forward_bias_deg':BIAS,'additional_right_shoulder_protraction_deg':SHOULDER,'small_upperarm_clearance_deg':OUTWARD,'phase':'Same walking support phase: free right arm forward with left foot forward','allowed_local_joints':ALLOWED,'preserved':'All other local controls, all non-right-shoulder/arm world motion, narrow lateral hand offset from shoulder, original elbow/wrist/fingers/grip and191 source actions/assets.'}
    write('fitted.json',data);write('scope_recipe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':records});write('recipe_contacts.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':checks,'coverage':'Seventeen equipped fitted keys; complete native key/midpoint contacts and pixels separate.'});write('fit_metrics.json',json.loads((PREV/'fit_metrics.json').read_text()));check_recipe()
def check_recipe():
    base=prior.prior;base.HERE=HERE;base.SOURCE=SOURCE;base.check_recipe();rec=json.loads((HERE/'recipe_check.json').read_text());rec['coverage']='All65 fitted R48 keys: angular continuity; only free right shoulder/upper-arm locals change. Full native, actual hand-travel spans, equipped contacts and pixels separate.';write('recipe_check.json',rec)
def build():
    rows=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert len(rows)==17 and all(c['body']==0 and not sum(c['quiver'].values()) and not sum(c['props'].values()) for c in rows)
    n.build();bpy.data.actions[a.ACTIONS['walk']]['review']='R48 increased visible free right arm swing, narrow walking carry retained; pending author';bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False);rec=json.loads((HERE/'preservation.json').read_text());rec['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',rec)
def scope():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG];sen=type('S',(),{'rig':rig});rows=[]
    for j in range(129):
        table=[]
        for version in ('R47','R48'):
            rig.animation_data.action=bpy.data.actions['Sentinel_Walk_'+version];t=1+j/128*1.2*a.FPS;bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update();table.append(pose(sen,{b.name:b.matrix_basis.copy() for b in rig.pose.bones}))
        old,p=table;bs=p.basis();before=old.basis();local=max(abs(bs[name][i][k]-before[name][i][k]) for name in bs if name not in ALLOWED for i in range(4) for k in range(4));protected=set(p.m)-set(p.subtree('clavicle_r'));world=max(abs(p.m[name][i][k]-old.m[name][i][k]) for name in protected for i in range(4) for k in range(4));om=metrics(old);nm=metrics(p);side=abs(om['hand_shoulder_x_m']-nm['hand_shoulder_x_m'])
        assert local<2e-5 and world<2e-5 and abs(nm['hand_shoulder_x_m'])<.14 and 14<a.a.signed_bend(p)<16
        rows.append({'phase':j/128,'old':om,'new':nm,'protected_local_error':local,'protected_world_error':world,'lateral_hand_error_m':side,'right_elbow_deg':a.a.signed_bend(p)})
    spans={version:{key:max(r[version][key] for r in rows)-min(r[version][key] for r in rows) for key in ('hand_shoulder_y_m','hand_shoulder_z_m','upperarm_forward_deg')} for version in ('old','new')}
    assert spans['new']['hand_shoulder_y_m']>2*spans['old']['hand_shoulder_y_m'] and spans['new']['hand_shoulder_y_m']>.14
    write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'allowed_local_joints':ALLOWED,'actual_motion_spans':spans,'rows':rows,'coverage':'Saved R47/R48 at every key/midpoint: all controls except clavicle_r/upperarm_r and all non-right-shoulder/arm world motion preserved. Actual shoulder-relative sagittal hand travel increases, narrow lateral offset under14cm from shoulder. Contacts/pixels and dynamics separate.'})
def clips():
    base=prior.prior;base.HERE=HERE;base.SOURCE=SOURCE;base.CANDIDATE=CANDIDATE;base.OUT=OUT;base.clips();rec=json.loads((HERE/'review_inputs.json').read_text());rec['source_action']='Sentinel_Walk_R47';write('review_inputs.json',rec)
def proof():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for version in ('R47','R48'):
        a.ACTIONS={'walk':'Sentinel_Walk_'+version}
        for j in (0,8,16,24):
            f=n.native(sen,'walk',j/32);f['phase']=j+1
            for view,angle in [('front',0),('right',90)]:root.render(sen,f,'proof_'+version+'_'+view,angle)
    a.ACTIONS={'walk':'Sentinel_Walk_R48'}
    for obj in sen.review_shield:obj.hide_render=True
    for j in (0,8,16,24):
        f=n.native(sen,'walk',j/32);f['phase']=j+1;root.render(sen,f,'diagnostic_no_shield_right',90)
    for obj in sen.review_shield:obj.hide_render=False
def audit():
    review.audit();rec=json.loads((HERE/'audit.json').read_text());rec['limitations']=rec['limitations'].replace('across both complete reopened loops','across complete R48 walk').replace('Run includes deliberate flight.','');write('audit.json',rec)
if __name__=='__main__':{'grid':grid,'prepare':prepare,'check-recipe':check_recipe,'build':build,'fresh':n.fresh,'scope':scope,'audit':audit,'clips':clips,'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
