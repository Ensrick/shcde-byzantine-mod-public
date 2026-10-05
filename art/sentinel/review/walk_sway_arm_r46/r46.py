"""Damp walking side roll and lower free arm; preserve approved sprint and feet."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];PREV=HERE.parent/'sprint_smooth_swing_r45';WALK=HERE.parent/'locomotion_r41'
MEDIA=Path('D:/CodexArtReviews/sentinel_walk_sway_arm_r46');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r46_prior',PREV/'r45.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
n=r.n;a=r.a;review=r.review;SOURCE=r.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Walk_Sway_Arm_R46.blend'
ALLOWED=('pelvis','thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r','spine_01','spine_03','upperarm_r','lowerarm_r');PELVIS_SCALE=.5;PELVIS_CENTER=0.;ROLL_SCALE=.2;SPREAD=.55;BEND=15.;SWING=5.;MEAN=22.
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.CLIPS={'walk':'Walk_Loop'};a.ACTIONS={'walk':'Sentinel_Walk_R46'};a.DURATIONS={'walk':1.2}
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8')
a.write=write
def pose(sen,b):return a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in b.items()})
def angles(p):
    v=p.head('spine_03')-p.head('pelvis');s=p.head('upperarm_l')-p.head('upperarm_r')
    return {'trunk_side_deg':math.degrees(math.atan2(v.x,v.z)),'trunk_pitch_deg':math.degrees(math.atan2(-v.y,v.z)),'shoulder_roll_deg':math.degrees(math.atan2(s.z,s.xy.length))}
def fit_roll(p,bone,target,key):
    lo=-15.;hi=15.
    for _ in range(20):
        value=(lo+hi)/2;q=p.clone();q.rotate(bone,Quaternion(Vector((0,1,0)),math.radians(value)));current=angles(q)[key]
        # Y rotation increases a vertical trunk's X/Z angle, but lowers a horizontal shoulder line's Z.
        if (current<target)==(key=='trunk_side_deg'):lo=value
        else:hi=value
    p.rotate(bone,Quaternion(Vector((0,1,0)),math.radians((lo+hi)/2)))
def fitted(sen,b,u,spread=SPREAD,bend=BEND,mean=MEAN):
    before=pose(sen,b);p=before.clone();old=angles(before)
    p.apply('pelvis',Matrix.Translation(Vector(((PELVIS_CENTER-before.head('pelvis').x)*(1-PELVIS_SCALE),0,0))))
    # Retain exact original foot targets with connected native-length knee chains.
    for _ in range(3):
        for side in 'lr':
            target=before.head('foot_'+side);v=target-p.head('thigh_'+side);maximum=p.length['thigh_'+side]+p.length['calf_'+side]-.0021
            if v.length>maximum:
                p.apply('pelvis',Matrix.Translation(Vector((0,0,-(v.length-maximum)/max(.5,abs(v.normalized().z))-.0001))))
    for side in 'lr':
        pole=before.head('calf_'+side)-(before.head('thigh_'+side)+before.head('foot_'+side))/2
        short,knee=a.c.br.hinge_limb(p,'thigh_'+side,'calf_'+side,before.head('foot_'+side),pole,sen.signs['thigh_'+side])
        assert short<1e-5 and (p.head('foot_'+side)-before.head('foot_'+side)).length<1e-5
        p.set('foot_'+side,before.m['foot_'+side].copy())
    fit_roll(p,'spine_01',old['trunk_side_deg']*ROLL_SCALE,'trunk_side_deg')
    fit_roll(p,'spine_03',old['shoulder_roll_deg']*ROLL_SCALE,'shoulder_roll_deg')
    swing=math.radians(mean+SWING*math.cos(2*math.pi*u));out=Vector((-1,0,0));upper=Vector((-spread,-math.sin(swing),-math.cos(swing))).normalized();hinge=(out-upper*out.dot(upper)).normalized();lower=Quaternion(hinge,math.radians(bend))@upper
    shoulder=p.head('upperarm_r');elbow=shoulder+upper*p.length['upperarm_r'];hand=elbow+lower*p.length['lowerarm_r'];short,flex=a.c.br.hinge_limb(p,'upperarm_r','lowerarm_r',hand,elbow-(shoulder+hand)/2,1);assert short<1e-5 and abs(flex-bend)<.1
    clean={name:Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()};p=pose(sen,clean)
    local=max(abs(clean[name][i][k]-Matrix(b[name])[i][k]) for name in clean if name not in ALLOWED for i in range(4) for k in range(4));names=p.subtree('foot_l')+p.subtree('foot_r');leg=max(abs(before.m[name][i][k]-p.m[name][i][k]) for name in names for i in range(4) for k in range(4))
    now=angles(p);drop=before.head('hand_r').z-p.head('hand_r').z
    assert local<2e-5 and leg<2e-5 and abs(now['trunk_pitch_deg']-old['trunk_pitch_deg'])<.02
    assert abs(now['trunk_side_deg']-old['trunk_side_deg']*ROLL_SCALE)<.001 and abs(now['shoulder_roll_deg']-old['shoulder_roll_deg']*ROLL_SCALE)<.001
    return p,{'phase':u,'old':old,'new':now,'protected_local_error':local,'foot_world_error':leg,'pelvis_vertical_adjust_m':p.head('pelvis').z-before.head('pelvis').z,'right_hand_drop_m':drop,'right_hand_above_pelvis_m':p.head('hand_r').z-p.head('pelvis').z,'right_elbow_deg':a.a.signed_bend(p),'right_wrist_deg':a.c.br.wrist_bend(p,'r',sen.grip['r']['straight']),'upperarm_swing_deg':math.degrees(swing)}
def contacts(sen,p,j,sel,allowed):
    f=a.frame(sen,p,'walk',j);sen.tt.rotation_euler.z=0;a.m.old.show(sen,f);hits,_=a.a.totals(sen,sel,allowed);q={s:a.a.quiver_contacts(sen,sel,s) for s in 'lr'};grip=sen.H@f['bow'].translation
    props={name:sum(a.c.bs.crossings_away(obj,[o],[grip],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
    return {'key':j,'body':hits,'quiver':q,'props':props}
def grid():
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((WALK/'fitted.json').read_text())['basis']['walk'];sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);rows=[]
    for mean,spread,bend in [(20,.45,35),(20,.5,35),(20,.55,35),(15,.55,35),(25,.55,15),(20,.55,10),(15,.75,10)]:
        checks=[]
        for j in (0,16,32,48):
            p,rec=fitted(sen,data[j],j/64,spread,bend,mean);c=contacts(sen,p,j,sel,allowed);c['hand_drop_m']=rec['right_hand_drop_m'];c['hand_above_pelvis_m']=rec['right_hand_above_pelvis_m'];checks.append(c)
        item={'mean':mean,'spread':spread,'bend':bend,'rows':checks,'hits':sum(c['body']+sum(c['quiver'].values())+sum(c['props'].values()) for c in checks)};rows.append(item);print('## R46 grid',item,flush=True)
    write('grid.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':rows,'coverage':'Four equipped recipe poses per hypothesis only; native all-key/midpoint and pixels separate.'})
def prepare():
    global PELVIS_CENTER
    sen=a.setup();sen.rig.animation_data.action=None;data=json.loads((WALK/'fitted.json').read_text());rows=[];records=[];checks=[];sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);root=a.m.prior.prior.source;root.OUT=OUT
    PELVIS_CENTER=sum(pose(sen,b).head('pelvis').x for b in data['basis']['walk'][:-1])/64
    for j,b in enumerate(data['basis']['walk']):
        p,rec=fitted(sen,b,j/64);rows.append(p.basis());records.append(rec)
        if j%4==0:
            c=contacts(sen,p,j,sel,allowed);checks.append(c);print('## R46 recipe',rec,c,flush=True)
        if j in (0,16,32):
            f=a.frame(sen,p,'walk',j)
            for label,angle in [('front',0),('right',90),('quarter',45)]:root.render(sen,f,'recipe_'+label,angle)
    data['basis']={'walk':rows};data['source_sha256']=a.c.shot.sha(SOURCE);data['source_action']='Sentinel_Walk_R41';data['walking_correction']={'pelvis_side_excursion_scale':PELVIS_SCALE,'pelvis_side_center_m':PELVIS_CENTER,'lateral_trunk_and_shoulder_roll_scale':ROLL_SCALE,'upperarm_swing_deg':[MEAN-SWING,MEAN+SWING],'right_elbow_deg':BEND,'outward_down_ratio':SPREAD,'allowed_joints':ALLOWED,'forward_posture':'preserved within.02degree','feet_cadence_and_approved_sprint':'protected; thighs/calves compensate lateral pelvis shift' }
    write('fitted.json',data);write('scope_recipe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':records});write('recipe_contacts.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':checks,'coverage':'Seventeen evenly spaced equipped fitted keys; native checks and full pixels remain separate.'});write('fit_metrics.json',{'walk':json.loads((WALK/'fit_metrics.json').read_text())['walk']})
    check_recipe()
def check_recipe():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));sen=type('S',(),{'rig':bpy.data.objects[a.c.br.RIG]});data=json.loads((HERE/'fitted.json').read_text())['basis']['walk'];previous=None;steps=[]
    for j,b in enumerate(data):
        p=pose(sen,b)
        if previous:
            angles_by_bone={name:min(math.degrees(previous.m[name].to_quaternion().rotation_difference(mat.to_quaternion()).angle),360-math.degrees(previous.m[name].to_quaternion().rotation_difference(mat.to_quaternion()).angle)) for name,mat in p.m.items()};steps.append({'key':j,'bone':max(angles_by_bone,key=angles_by_bone.get),'angle':max(angles_by_bone.values())})
        previous=p
    assert len(data)==65 and max(x['angle'] for x in steps)<25
    write('recipe_check.json',{'source_sha256':a.c.shot.sha(SOURCE),'steps':steps,'largest_step_deg':max(x['angle'] for x in steps),'coverage':'All65 fitted R46 walk keys: angular steps only, with original foot targets/time and fingers retained; hips and knee chains compensate reduced lateral shift; native reopen, equipped contacts and full pixels required separately.'})
def build():
    rows=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert len(rows)==17 and all(c['body']==0 and not sum(c['quiver'].values()) and not sum(c['props'].values()) for c in rows)
    n.build();bpy.data.actions[a.ACTIONS['walk']]['review']='R46 walking sideways sway damped and relaxed low right arm; pending author';bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False);rec=json.loads((HERE/'preservation.json').read_text());rec['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',rec)
def rebake():
    prior=r.r.r.r.r;prior.HERE=HERE;prior.CANDIDATE=CANDIDATE;prior.rebake()
    bpy.data.actions[a.ACTIONS['walk']]['review']='R46 reduced actual walking lateral travel and low free arm; pending author'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    rec=json.loads((HERE/'preservation.json').read_text());rec['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',rec)
def scope():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG];sen=type('S',(),{'rig':rig});rows=[]
    for j in range(129):
        table=[]
        for version in ('R41','R46'):
            rig.animation_data.action=bpy.data.actions['Sentinel_Walk_'+version];t=1+j/128*1.2*a.FPS;bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update();table.append(pose(sen,{b.name:b.matrix_basis.copy() for b in rig.pose.bones}))
        old,p=table;bs=p.basis();before=old.basis();local=max(abs(bs[name][i][k]-before[name][i][k]) for name in bs if name not in ALLOWED for i in range(4) for k in range(4));names=p.subtree('foot_l')+p.subtree('foot_r');leg=max(abs(old.m[name][i][k]-p.m[name][i][k]) for name in names for i in range(4) for k in range(4));ao=angles(old);an=angles(p);drop=old.head('hand_r').z-p.head('hand_r').z
        assert local<2e-5 and leg<.001 and abs(an['trunk_pitch_deg']-ao['trunk_pitch_deg'])<.025 and abs(an['trunk_side_deg'])<.4 and abs(an['shoulder_roll_deg'])<1 and drop>.06 and 14<a.a.signed_bend(p)<16
        rows.append({'phase':j/128,'old':ao,'new':an,'protected_local_error':local,'foot_world_error':leg,'pelvis_vertical_adjust_m':p.head('pelvis').z-old.head('pelvis').z,'right_hand_drop_m':drop,'right_elbow_deg':a.a.signed_bend(p),'right_hand_above_pelvis_m':p.head('hand_r').z-p.head('pelvis').z,'old_head_side_m':old.head('Head').x,'head_side_m':p.head('Head').x,'old_shoulder_mid_side_m':((old.head('upperarm_l')+old.head('upperarm_r'))/2).x,'shoulder_mid_side_m':((p.head('upperarm_l')+p.head('upperarm_r'))/2).x,'pelvis_side_m':p.head('pelvis').x,'old_pelvis_side_m':old.head('pelvis').x})
    travel={key:max(row[key] for row in rows)-min(row[key] for row in rows) for key in ('old_head_side_m','head_side_m','old_shoulder_mid_side_m','shoulder_mid_side_m','old_pelvis_side_m','pelvis_side_m')}
    assert travel['head_side_m']<.7*travel['old_head_side_m'] and travel['shoulder_mid_side_m']<.7*travel['old_shoulder_mid_side_m']
    write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'lateral_travel_m':travel,'allowed_local_joints':ALLOWED,'rows':rows,'coverage':'Saved R41/R46 at every key and midpoint: protected locals, actual foot matrices (midpoint tolerance1mm), measured reduced lateral head/shoulder/pelvis travel and side roll and preserved forward trunk pitch, actual right hand drop and positive elbow bend. Contacts/pixels and physical balance separate.'})
def clips():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for j in range(40):
        f=n.native(sen,'walk',j/40);f['phase']=j+1
        for label,angle in [('front',0),('left',-90),('right',90),('rear',180),('quarter',45)]:root.render(sen,f,'walk_'+label,angle)
        root.render(sen,f,'walk_game',45,True)
        if j%8==0:print('## R46 rendered',j,flush=True)
    write('review_inputs.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'source_sha256':a.c.shot.sha(SOURCE),'source_action':'Sentinel_Walk_R41','donor_sha256':a.c.shot.sha(a.DONOR),'views':['front','left','right','rear','quarter','game'],'samples_per_view':40,'duration_s':a.DURATIONS,'production_materials':True,'installed':False,'author_review':'pending','preview_timing':'40uniform30msframes, exact1.2second cycle.'})
def proof():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for version in ('R41','R46'):
        a.ACTIONS={'walk':'Sentinel_Walk_'+version}
        for j in (0,8,16,24):
            f=n.native(sen,'walk',j/32);f['phase']=j+1
            for view,angle in [('front',0),('right',90)]:root.render(sen,f,'proof_'+version+'_'+view,angle)
    a.ACTIONS={'walk':'Sentinel_Walk_R46'}
def audit():
    review.audit();data=json.loads((HERE/'audit.json').read_text());data['limitations']=data['limitations'].replace('across both complete reopened loops','across the complete reopened R46 walk').replace('Run includes deliberate flight.','');write('audit.json',data)
if __name__=='__main__':{'grid':grid,'prepare':prepare,'check-recipe':check_recipe,'build':build,'rebake':rebake,'fresh':n.fresh,'scope':scope,'audit':audit,'clips':clips,'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
