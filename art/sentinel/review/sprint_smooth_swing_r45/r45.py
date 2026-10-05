"""Smooth connected upper-body world motion and restore the free sprint arm pump."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];PREV=HERE.parent/'sprint_elbow_r44'
MEDIA=Path('D:/CodexArtReviews/sentinel_sprint_smooth_swing_r45');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r45_checkpoint',PREV/'r44.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
n=r.n;a=r.a;review=r.review;SOURCE=r.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Sprint_Smooth_Swing_R45.blend'
ALLOWED=('spine_01','spine_02','spine_03','neck_01','Head','upperarm_r','lowerarm_r')
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.ACTIONS={'run':'Sentinel_Sprint_R45'}
MEAN=33.;AMPLITUDE=21.;SPREAD=.45;QUIVER_OFFSET=0.
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8')
a.write=write
def basis_pose(sen,b):return a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in b.items()})
def pitch(p):return r.pitch(p)
def fit_rotation(poses,bone):
    qs=[p.m[bone].to_quaternion().normalized() for p in poses[:-1]];ref=qs[0];qs=[q if q.dot(ref)>=0 else -q for q in qs]
    mean=Quaternion(tuple(np.array([list(q) for q in qs]).mean(axis=0)));mean.normalize()
    log=np.array([list((mean.inverted()@q).to_exponential_map()) for q in qs]);u=np.arange(64)/64
    X=np.column_stack([np.ones(64),np.cos(2*np.pi*u),np.sin(2*np.pi*u)])
    return mean,np.linalg.lstsq(X,log,rcond=None)[0]
def sample_rotation(model,u):
    mean,co=model;v=np.array([1.,math.cos(2*math.pi*u),math.sin(2*math.pi*u)])@co
    # Keep the cycle's mean, damp its first harmonic; remove faster local jerks.
    v=co[0]+.3*(v-co[0]);return mean@Quaternion(Vector(v))
def models(sen,data):
    poses=[basis_pose(sen,b) for b in data];return {name:fit_rotation(poses,name) for name in ALLOWED[:3]}
def fitted(sen,b,u,model,mean=MEAN,amplitude=AMPLITUDE,spread=SPREAD):
    before=basis_pose(sen,b);p=before.clone()
    for name in ALLOWED[:3]:p.rotate(name,sample_rotation(model[name],u)@p.m[name].to_quaternion().inverted())
    yaw=Quaternion(Vector((0,0,1)),math.radians(1.5*math.sin(2*math.pi*u)))
    for name,tilt in [('neck_01',10),('Head',8)]:
        target=yaw@Quaternion(Vector((1,0,0)),math.radians(tilt))@sen.pose0.m[name].to_quaternion()
        p.rotate(name,target@p.m[name].to_quaternion().inverted())
    swing=math.radians(mean+amplitude*math.cos(2*math.pi*u));out=Vector((-1,0,0));upper=Vector((-spread,-math.sin(swing),-math.cos(swing))).normalized()
    hinge=(out-upper*out.dot(upper)).normalized();lower=Quaternion(hinge,math.radians(55))@upper
    shoulder=p.head('upperarm_r');elbow=shoulder+upper*p.length['upperarm_r'];hand=elbow+lower*p.length['lowerarm_r']
    short,bend=a.c.br.hinge_limb(p,'upperarm_r','lowerarm_r',hand,elbow-(shoulder+hand)/2,1);assert short<1e-5 and abs(bend-55)<.1
    clean={name:Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()};p=basis_pose(sen,clean)
    local=max(abs(clean[name][i][k]-Matrix(b[name])[i][k]) for name in clean if name not in ALLOWED for i in range(4) for k in range(4))
    legs=['pelvis']+p.subtree('thigh_l')+p.subtree('thigh_r');leg=max(abs(before.m[name][i][k]-p.m[name][i][k]) for name in legs for i in range(4) for k in range(4))
    assert local<2e-5 and leg<2e-5
    record={'phase':u,'old_trunk_pitch_deg':pitch(before),'trunk_pitch_deg':pitch(p),'right_elbow_deg':a.a.signed_bend(p),'right_wrist_deg':a.c.br.wrist_bend(p,'r',sen.grip['r']['straight']),'arm_swing_deg':math.degrees(swing),'right_hand_relative_shoulder':list(p.head('hand_r')-p.head('upperarm_r')),'protected_local_error':local,'lower_body_world_error':leg}
    assert 54.9<record['right_elbow_deg']<55.1
    return p,record
def contacts(sen,p,j,sel,allowed):
    f=a.frame(sen,p,'run',j);sen.tt.rotation_euler.z=0;a.m.old.show(sen,f)
    hits,_=a.a.totals(sen,sel,allowed);q={s:a.a.quiver_contacts(sen,sel,s) for s in 'lr'};grip=sen.H@f['bow'].translation
    props={name:sum(a.c.bs.crossings_away(obj,[o],[grip],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
    return {'key':j,'body':hits,'quiver':q,'props':props}
def grid():
    global QUIVER_OFFSET
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((PREV/'fitted.json').read_text())['basis']['run'];model=models(sen,data);sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);rows=[]
    for mean,amp,spread,offset in [(33,21,.45,0),(34,20,.45,0),(35,19,.45,0),(33,21,.4,0),(34,20,.4,0),(35,19,.4,0)]:
        QUIVER_OFFSET=offset
        hits=[]
        for j in (0,24,32,36,40):
            p,rec=fitted(sen,data[j],j/64,model,mean,amp,spread);c=contacts(sen,p,j,sel,allowed);hits.append(c)
        item={'mean':mean,'amplitude':amp,'spread':spread,'quiver_rear_offset_m':offset,'rows':hits,'hits':sum(c['body']+sum(c['quiver'].values())+sum(c['props'].values()) for c in hits)};rows.append(item);print('## R45 grid',item,flush=True)
    write('grid.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':rows,'coverage':'Five known risk poses per hypothesis only; complete native audit is separate.'})
def prepare():
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((PREV/'fitted.json').read_text());old=data['basis']['run'];model=models(sen,old);sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);rows=[];metrics=[];checked=[]
    for j,b in enumerate(old):
        p,rec=fitted(sen,b,j/64,model);rows.append(p.basis());metrics.append(rec)
        if j%4==0:
            c=contacts(sen,p,j,sel,allowed);checked.append(c);print('## recipe',rec,c,flush=True)
        if j in (0,16,32):
            root=a.m.prior.prior.source;root.OUT=OUT;f=a.frame(sen,p,'run',j)
            for label,angle in [('front',0),('right',90),('quarter',45)]:root.render(sen,f,'recipe_'+label,angle)
    data['basis']['run']=rows;data['source_sha256']=a.c.shot.sha(SOURCE);data['upperbody_smoothing']={'world_first_harmonic_amplitude_scale':.3,'spine_bones':list(ALLOWED[:3]),'head_pitch_deg':8,'neck_pitch_deg':10,'head_yaw_amplitude_deg':1.5,'right_arm_inclination_deg':[MEAN-AMPLITUDE,MEAN+AMPLITUDE],'right_elbow_deg':55,'allowed_joints':ALLOWED,'quiver_sprint_rear_offset_m':QUIVER_OFFSET}
    write('fitted.json',data);write('fit_metrics.json',json.loads((PREV/'fit_metrics.json').read_text()));write('scope_recipe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':metrics});write('recipe_contacts.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':checked,'coverage':'Seventeen evenly spaced equipped fitted keys; saved native contacts and motion separate.'})
    r.r.r.HERE=HERE;r.r.r.SOURCE=SOURCE;r.r.r.check_recipe()
def build():
    rows=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert len(rows)==17 and all(c['body']==0 and not sum(c['quiver'].values()) and not sum(c['props'].values()) for c in rows)
    n.build();bpy.data.actions[a.ACTIONS['run']]['review']='R45 smooth upper-body world cycle and natural bent arm pump; pending author';bpy.data.actions[a.ACTIONS['run']]['quiver_sprint_rear_offset_m']=QUIVER_OFFSET
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False);rec=json.loads((HERE/'preservation.json').read_text());rec['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',rec)
def rebake():
    rows=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert len(rows)==17 and all(c['body']==0 and not sum(c['quiver'].values()) and not sum(c['props'].values()) for c in rows)
    prior=r.r.r.r;prior.HERE=HERE;prior.CANDIDATE=CANDIDATE;prior.rebake()
    action=bpy.data.actions[a.ACTIONS['run']];action['review']='R45 smooth connected upper body and12-54degree bent arm pump; pending author';action['quiver_sprint_rear_offset_m']=0.
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False);rec=json.loads((HERE/'preservation.json').read_text());rec['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',rec)
def clips():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for j in range(33):
        f=n.native(sen,'run',j/33);f['phase']=j+1
        for label,angle in [('front',0),('left',-90),('right',90),('rear',180),('quarter',45)]:root.render(sen,f,'run_'+label,angle)
        root.render(sen,f,'run_game',45,True)
        if j%8==0:print('## R45 rendered',j,flush=True)
    write('review_inputs.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'source_sha256':a.c.shot.sha(SOURCE),'donor_sha256':a.c.shot.sha(a.DONOR),'views':['front','left','right','rear','quarter','game'],'fixed_view_degrees':{'front':0,'left':-90,'right':90,'rear':180,'quarter':45,'game':45},'samples_per_view':33,'duration_s':a.DURATIONS,'production_materials':True,'installed':False,'author_review':'pending','preview_timing':'33 uniform20ms GIF frames;660ms preview versus exact2/3second native action.'})
def proof():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for version in ('R44','R45'):
        a.ACTIONS={'run':'Sentinel_Sprint_'+version}
        for j in (0,8,16,24):f=n.native(sen,'run',j/32);f['phase']=j+1;root.render(sen,f,'proof_'+version,90)
    a.ACTIONS={'run':'Sentinel_Sprint_R45'}
def angle(aq,bq):
    value=math.degrees(aq.rotation_difference(bq).angle);return min(value,360-value)
def scope():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG];rows=[];rots={v:{bone:[] for bone in ('spine_03','Head')} for v in ('R44','R45')}
    for j in range(129):
        poses=[]
        for version in ('R44','R45'):
            rig.animation_data.action=bpy.data.actions['Sentinel_Sprint_'+version];t=1+j/128*a.DURATIONS['run']*a.FPS;bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update();poses.append(basis_pose(type('S',(),{'rig':rig}),{b.name:b.matrix_basis.copy() for b in rig.pose.bones}))
            for bone in rots[version]:rots[version][bone].append(rig.pose.bones[bone].matrix.to_quaternion())
        old,p=poses;bs=p.basis();source=old.basis();local=max(abs(bs[name][i][k]-source[name][i][k]) for name in bs if name not in ALLOWED for i in range(4) for k in range(4));names=['pelvis']+p.subtree('thigh_l')+p.subtree('thigh_r');leg=max(abs(old.m[name][i][k]-p.m[name][i][k]) for name in names for i in range(4) for k in range(4))
        upper=p.head('lowerarm_r')-p.head('upperarm_r');hand=p.head('hand_r')-p.head('upperarm_r');flex=a.a.signed_bend(p)
        assert local<2e-5 and leg<2e-5 and 54.9<flex<55.1
        rows.append({'phase':j/128,'protected_local_error':local,'lower_body_world_error':leg,'trunk_pitch_deg':pitch(p),'right_elbow_deg':flex,'arm_inclination_deg':math.degrees(math.atan2(-upper.y,-upper.z)),'hand_forward_m':-hand.y,'hand_vertical_m':hand.z,'old_hand_forward_m':-(old.head('hand_r')-old.head('upperarm_r')).y})
    smooth={}
    for version,table in rots.items():
        smooth[version]={}
        for bone,qs in table.items():
            steps=[angle(x,y) for x,y in zip(qs,qs[1:])];vel=[(x.inverted()@y).to_exponential_map() for x,y in zip(qs,qs[1:])];accel=[math.degrees((y-x).length) for x,y in zip(vel,vel[1:])]
            smooth[version][bone]={'largest_halfkey_step_deg':max(steps),'largest_halfkey_rotation_second_difference_deg':max(accel),'loop_angle_deg':angle(qs[0],qs[-1])}
    travel=max(x['hand_forward_m'] for x in rows)-min(x['hand_forward_m'] for x in rows);oldtravel=max(x['old_hand_forward_m'] for x in rows)-min(x['old_hand_forward_m'] for x in rows)
    assert travel>.12 and travel>oldtravel*1.7 and all(smooth['R45'][b]['largest_halfkey_step_deg']<smooth['R44'][b]['largest_halfkey_step_deg'] for b in ('spine_03','Head'))
    write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'allowed_local_joints':ALLOWED,'rows':rows,'upperbody_rotation':smooth,'right_hand_forward_travel_m':travel,'old_right_hand_forward_travel_m':oldtravel,'coverage':'Saved R44/R45 at every key and midpoint: protected locals and actual hips/legs, actual bent-arm inclination/hand travel and world chest/head rotation increments and second differences. Not continuous dynamics or artistic quality; contact and complete pixels separate.'})
def audit():
    review.audit();data=json.loads((HERE/'audit.json').read_text());data['limitations']=data['limitations'].replace('across both complete reopened loops','across the complete reopened R45 sprint');write('audit.json',data)
def gear():
    sen=a.setup(True);rows=[]
    for j in range(17):
        table={};matrices={}
        for version in ('R44','R45'):
            a.ACTIONS={'run':'Sentinel_Sprint_'+version};f=n.native(sen,'run',j/16);sen.tt.rotation_euler.z=0;a.m.old.show(sen,f)
            matrices[version]=sen.quiver.matrix_world.copy();co,tr=a.c.bs.hc.ac.world_mesh(sen.quiver);assert len(co)>10 and len(tr)>10
            table[version]={'body':sum(a.c.bs.crossings_away(sen.quiver,[o],[Vector((100,100,100))],0) for o in sen.body),'shield':sum(a.c.bs.crossings_away(sen.quiver,[o],[Vector((100,100,100))],0) for o in sen.review_shield)}
        error=max(abs(matrices['R44'][i][k]-matrices['R45'][i][k]) for i in range(4) for k in range(4));assert error<2e-5
        rows.append({'phase':j/16,'quiver_world_matrix_error':error,'diagnostic_surface_pairs':table,'quiver_vertices':len(co),'quiver_triangles':len(tr)})
    a.ACTIONS={'run':'Sentinel_Sprint_R45'}
    write('gear_fit.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':17,'quiver_rear_offset_m':0,'rows':rows,'coverage':'Actual equipped quiver world matrix preserved against R44 at17poses, with nonempty evaluated surface selection. Full quiver/body/back-shield surface pairs retained as diagnostics, including inherited crossings; this is attachment preservation, not quiver/body/shield clearance. Complete pixels inspect appearance. A rear-offset trial was withdrawn because it increased back-shield crossings; final motion uses original mount.'})
if __name__=='__main__':{'grid':grid,'prepare':prepare,'build':build,'rebake':rebake,'fresh':n.fresh,'scope':scope,'audit':audit,'clips':clips,'proof':proof,'gear':gear}[sys.argv[sys.argv.index('--')+1]]()
