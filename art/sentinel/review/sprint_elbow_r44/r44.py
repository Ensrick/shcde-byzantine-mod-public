"""Another16deg less trunk lean, natural hinged right carry, full sprint legs."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];PREV=HERE.parent/'sprint_posture_r43'
MEDIA=Path('D:/CodexArtReviews/sentinel_sprint_elbow_r44');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r44_prior',PREV/'r43.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
n=r.n;a=r.a;review=r.review;SOURCE=r.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Sprint_Elbow_R44.blend';ALLOWED=('spine_01','upperarm_r','lowerarm_r')
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.ACTIONS={'run':'Sentinel_Sprint_R44'}
r.r.HERE=HERE;r.r.MEDIA=MEDIA;r.r.OUT=OUT;r.r.SOURCE=SOURCE;r.r.CANDIDATE=CANDIDATE
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8')
a.write=write
def pitch(p):
    v=p.head('spine_03')-p.head('pelvis');return math.degrees(math.atan2(-v.y,v.z))
def fitted(sen,b,u,spread=.78,mean_swing=40):
    before=a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in b.items()});target=pitch(before)-16;lo,hi=0.,40.
    working=before.clone()
    across=working.head('upperarm_l')-working.head('upperarm_r');yaw=math.atan2(across.y,across.x)
    working.rotate('spine_01',Quaternion(Vector((0,0,1)),-.9*yaw))
    for k in range(24):
        angle=(lo+hi)/2;p=working.clone();p.rotate('spine_01',Quaternion(Vector((1,0,0)),math.radians(-angle)))
        if pitch(p)>target:lo=angle
        else:hi=angle
    p=working.clone();angle=(lo+hi)/2;p.rotate('spine_01',Quaternion(Vector((1,0,0)),math.radians(-angle)))
    # Keep the free forearm in the travel plane. Following the chest's large
    # counterrotation sweeps it across the chest and hip quiver.
    forward=Vector((0,-1,0));outward=Vector((-1,0,0))
    swing=math.radians(mean_swing+6*math.cos(2*math.pi*u));upper=(outward*spread+forward*math.sin(swing)-Vector((0,0,math.cos(swing)))).normalized()
    # Rotate toward the travel direction, keeping a real positive55deg hinge.
    hinge=(outward-upper*outward.dot(upper)).normalized();lower=Quaternion(hinge,math.radians(55))@upper
    root=p.head('upperarm_r');elbow=root+upper*p.length['upperarm_r'];hand=elbow+lower*p.length['lowerarm_r']
    pole=elbow-(root+hand)/2
    short,bend=a.c.br.hinge_limb(p,'upperarm_r','lowerarm_r',hand,pole,1)
    assert short<1e-5 and abs(bend-55)<.1
    clean={name:Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()}
    p=a.c.br.Pose(sen.rig).fk(clean);error=max(abs(clean[name][i][k]-Matrix(b[name])[i][k]) for name in clean if name not in ALLOWED for i in range(4) for k in range(4))
    names=['pelvis']+before.subtree('thigh_l')+before.subtree('thigh_r');leg=max(abs(before.m[name][i][k]-p.m[name][i][k]) for name in names for i in range(4) for k in range(4))
    assert error<2e-5 and leg<2e-5 and abs(pitch(before)-pitch(p)-16)<.001
    record={'phase':u,'old_trunk_pitch_deg':pitch(before),'trunk_pitch_deg':pitch(p),'reduction_deg':pitch(before)-pitch(p),'spine_back_deg':angle,'right_elbow_deg':a.a.signed_bend(p),'right_wrist_deg':a.c.br.wrist_bend(p,'r',sen.grip['r']['straight']),'upperarm_swing_deg':math.degrees(swing),'source_shoulder_yaw_deg':math.degrees(yaw),'shoulder_yaw_deg':math.degrees(math.atan2((p.head('upperarm_l')-p.head('upperarm_r')).y,(p.head('upperarm_l')-p.head('upperarm_r')).x)),'protected_local_error':error,'lower_body_world_error':leg}
    assert 54.9<record['right_elbow_deg']<55.1
    return p,record
def prepare():
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((PREV/'fitted.json').read_text());records=[];diagnostics=[];sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);root=a.m.prior.prior.source;root.OUT=OUT
    for j,b in enumerate(data['basis']['run']):
        p,record=fitted(sen,b,j/64);records.append(record);data['basis']['run'][j]=p.basis()
        if j%8==0 or 33<=j<=39:
            f=a.frame(sen,p,'run',j);sen.tt.rotation_euler.z=0;a.m.old.show(sen,f)
            hits,_=a.a.totals(sen,sel,allowed);quiver={s:a.a.quiver_contacts(sen,sel,s) for s in 'lr'};grip=sen.H@f['bow'].translation
            props={name:sum(a.c.bs.crossings_away(obj,[o],[grip],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
            row={'key':j,'body':hits,'quiver':quiver,'props':props};diagnostics.append(row);print('## R44 recipe',record,row,flush=True)
        if j in (0,16,32):
            f=a.frame(sen,p,'run',j)
            for label,angle in [('right',-90),('front',0),('quarter',45)]:root.render(sen,f,'recipe_'+label,angle)
    data['source_sha256']=a.c.shot.sha(SOURCE);data['posture_correction']={'measured_trunk_pitch_reduction_deg':16,'right_elbow_deg':55,'upperarm_forward_swing_deg':[34,46],'upperarm_outward_ratio':.78,'source_chest_yaw_reduction_fraction':.9,'allowed_local_joints':ALLOWED};data['full_original_sprint_body']=False
    write('fitted.json',data);write('scope_recipe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':records});write('recipe_contacts.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':diagnostics,'coverage':'Sixteen equipped recipe keys including previously offending neighbors; final native129phase checks required.'});write('fit_metrics.json',json.loads((PREV/'fit_metrics.json').read_text()));r.r.check_recipe()
def build():
    diagnostics=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert {row['key'] for row in diagnostics}==set(range(0,65,8))|set(range(33,40)) and all(row['body']==0 and not sum(row['quiver'].values()) and not sum(row['props'].values()) for row in diagnostics)
    n.build();bpy.data.actions[a.ACTIONS['run']]['review']='R44 measured16degree reduction and natural55degree right elbow; pending author review'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False);receipt=json.loads((HERE/'preservation.json').read_text());receipt['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',receipt)
def scope():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG];rows=[]
    for j in range(129):
        samples=[]
        for action in ('Sentinel_Sprint_R43','Sentinel_Sprint_R44'):
            rig.animation_data.action=bpy.data.actions[action];t=1+j/128*(2/3)*30;bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update();samples.append(({b.name:b.matrix_basis.copy() for b in rig.pose.bones},{b.name:b.matrix.copy() for b in rig.pose.bones}))
        before,after=samples;local=max(abs(before[0][name][i][k]-after[0][name][i][k]) for name in before[0] if name not in ALLOWED for i in range(4) for k in range(4));names=['pelvis','thigh_l','calf_l','foot_l','ball_l','thigh_r','calf_r','foot_r','ball_r'];leg=max(abs(before[1][name][i][k]-after[1][name][i][k]) for name in names for i in range(4) for k in range(4))
        ps=[a.c.br.Pose(rig).fk(x[0]) for x in samples];reduction=pitch(ps[0])-pitch(ps[1]);elbow=a.a.signed_bend(ps[1]);assert local<2e-5 and leg<2e-5 and abs(reduction-16)<.02 and 54.9<elbow<55.1
        rows.append({'phase':j/128,'protected_local_error':local,'lower_body_world_error':leg,'pitch_reduction_deg':reduction,'right_elbow_deg':elbow})
    write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'allowed_local_joints':ALLOWED,'rows':rows,'coverage':'Saved old/new at every key and midpoint; all other locals, actual hips/legs, sixteen-degree trunk pitch reduction and positive55degree right elbow. Contacts/pixels separate.'})
def proof():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for version in ('R43','R44'):
        a.ACTIONS={'run':'Sentinel_Sprint_'+version}
        for j in (0,8,16,24):f=n.native(sen,'run',j/32);f['phase']=j+1;root.render(sen,f,'proof_'+version,90)
    a.ACTIONS={'run':'Sentinel_Sprint_R44'}

def clips():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for j in range(32):
        f=n.native(sen,'run',j/32);f['phase']=j+1
        for label,angle in [('front',0),('left',-90),('right',90),('rear',180),('quarter',45)]:root.render(sen,f,'run_'+label,angle)
        root.render(sen,f,'run_game',45,True)
        if j%8==0:print('## R44 rendered',j,flush=True)
    write('review_inputs.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'source_sha256':a.c.shot.sha(SOURCE),'donor_sha256':a.c.shot.sha(a.DONOR),'views':['front','left','right','rear','quarter','game'],'fixed_view_degrees':{'front':0,'left':-90,'right':90,'rear':180,'quarter':45,'game':45},'samples_per_view':32,'duration_s':a.DURATIONS,'production_materials':True,'installed':False,'author_review':'pending'})

def audit():
    review.audit();data=json.loads((HERE/'audit.json').read_text())
    data['limitations']=data['limitations'].replace('across both complete reopened loops','across the complete reopened R44 sprint')
    write('audit.json',data)

def rebake():
    rows=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert {row['key'] for row in rows}==set(range(0,65,8))|set(range(33,40)) and all(row['body']==0 and not sum(row['quiver'].values()) and not sum(row['props'].values()) for row in rows)
    r.r.r.HERE=HERE;r.r.r.CANDIDATE=CANDIDATE;r.r.r.rebake()
    bpy.data.actions[a.ACTIONS['run']]['review']='R44 measured16degree reduction and natural55degree right elbow; pending author review'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    receipt=json.loads((HERE/'preservation.json').read_text());receipt['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',receipt)
if __name__=='__main__':{'prepare':prepare,'build':build,'rebake':rebake,'fresh':n.fresh,'scope':scope,'audit':audit,'clips':clips,'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
