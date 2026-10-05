"""Reduce sprint trunk pitch with equipped carry; preserve full legs and cadence."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];PREV=HERE.parent/'sprint_r42'
MEDIA=Path('D:/CodexArtReviews/sentinel_sprint_posture_r43');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r43_prior',PREV/'r42.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
n=r.n;a=r.a;review=r.review;SOURCE=r.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Sprint_Posture_R43.blend';BACK_DEG=12.0
r.HERE=HERE;r.MEDIA=MEDIA;r.OUT=OUT;r.SOURCE=SOURCE;r.CANDIDATE=CANDIDATE
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.ACTIONS={'run':'Sentinel_Sprint_R43'};CARRY_FORWARD_DEG=16.0
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8')
a.write=write

def prepare():
    sen=a.setup();data=json.loads((PREV/'fitted.json').read_text());records=[]
    for j,b in enumerate(data['basis']['run']):
        before=a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in b.items()});p=before.clone()
        p.rotate('spine_01',Quaternion(Vector((1,0,0)),math.radians(-BACK_DEG)))
        p.rotate('upperarm_r',Quaternion(Vector((1,0,0)),math.radians(-CARRY_FORWARD_DEG)))
        rows=p.basis();protected=[name for name in rows if name not in ('spine_01','upperarm_r')];error=max(abs(rows[name][i][k]-Matrix(b[name])[i][k]) for name in protected for i in range(4) for k in range(4))
        lower=['pelvis']+before.subtree('thigh_l')+before.subtree('thigh_r');lower_error=max(abs(p.m[name][i][k]-before.m[name][i][k]) for name in lower for i in range(4) for k in range(4))
        assert error<2e-5 and lower_error<2e-5
        def pitch(p):
            v=p.head('spine_03')-p.head('pelvis');return math.degrees(math.atan2(-v.y,v.z))
        records.append({'phase':j/64,'old_trunk_pitch_deg':pitch(before),'trunk_pitch_deg':pitch(p),'protected_local_error':error,'lower_body_world_error':lower_error})
        data['basis']['run'][j]=rows
    data['source_sha256']=a.c.shot.sha(SOURCE);data['posture_correction']={'spine_01_world_pitch_back_deg':BACK_DEG,'upperarm_r_world_pitch_forward_deg':CARRY_FORWARD_DEG,'all_other_local_channels':'preserved','hips_legs_stride_cadence':'preserved'}
    write('fitted.json',data);write('scope_recipe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':records})
    write('fit_metrics.json',json.loads((PREV/'fit_metrics.json').read_text()));r.check_recipe()

def build():
    n.build();bpy.data.actions[a.ACTIONS['run']]['review']='R43 sprint posture correction only; pending author review'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    receipt=json.loads((HERE/'preservation.json').read_text());receipt['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',receipt)

def scope():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG];rows=[]
    for j in range(129):
        samples=[]
        for action in ('Sentinel_Sprint_R42','Sentinel_Sprint_R43'):
            rig.animation_data.action=bpy.data.actions[action];t=1+j/128*(2/3)*30;bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update()
            samples.append(({b.name:b.matrix_basis.copy() for b in rig.pose.bones},{b.name:b.matrix.copy() for b in rig.pose.bones}))
        before,after=samples;local=max(abs(before[0][name][i][k]-after[0][name][i][k]) for name in before[0] if name not in ('spine_01','upperarm_r') for i in range(4) for k in range(4))
        names=['pelvis','thigh_l','calf_l','foot_l','ball_l','thigh_r','calf_r','foot_r','ball_r'];lower=max(abs(before[1][name][i][k]-after[1][name][i][k]) for name in names for i in range(4) for k in range(4))
        assert local<2e-5 and lower<2e-5;rows.append({'phase':j/128,'protected_local_error':local,'lower_body_world_error':lower})
    write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'allowed_local_joints':['spine_01','upperarm_r'],'rows':rows,'coverage':'Saved source versus corrected action at every key and midpoint; every other local channel and actual hips/legs matrices preserved. Contacts and appearance checked separately.'})

def rebake():
    r.r.HERE=HERE;r.r.CANDIDATE=CANDIDATE;r.r.rebake()
    bpy.data.actions[a.ACTIONS['run']]['review']='R43 reduced torso pitch and coupled low right carry clearance; pending author review'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    receipt=json.loads((HERE/'preservation.json').read_text());receipt['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',receipt)

def proof():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    for version in ('R42','R43'):
        a.ACTIONS={'run':'Sentinel_Sprint_'+version}
        for j in (0,8,16,24):
            f=n.native(sen,'run',j/32);f['phase']=j+1;root.render(sen,f,'proof_'+version,-90)
    a.ACTIONS={'run':'Sentinel_Sprint_R43'}

def carry_grid():
    sen=a.setup(True);sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);records=[]
    for forward in (4,8,12,16):
        rows=[]
        for j in (20,24,28,32,36,40):
            f=n.native(sen,'run',j/64);old=f['pose'];p=old.clone();p.rotate('upperarm_r',Quaternion(Vector((1,0,0)),math.radians(-forward)))
            sen.rig.animation_data.action=None;sen.tt.rotation_euler.z=0;a.m.old.show(sen,dict(f,pose=p))
            body,_=a.a.totals(sen,sel,allowed,('r',));quiver=a.a.quiver_contacts(sen,sel,'r');rows.append({'key':j,'body':body,'quiver':quiver,'hand_lift_m':p.head('hand_r').z-old.head('hand_r').z})
        record={'forward_deg':forward,'rows':rows,'failures':sum(x['body']+x['quiver'] for x in rows)};records.append(record);print('## carry grid',record,flush=True)
    write('carry_grid.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'records':records,'coverage':'Six torso-uprighting diagnostic phases, actual right-arm/body/quiver surfaces. Not final full-cycle acceptance.'})

if __name__=='__main__':{'prepare':prepare,'build':build,'rebake':rebake,'fresh':n.fresh,'scope':scope,'audit':review.audit,'clips':r.clips,'proof':proof,'grid':carry_grid}[sys.argv[sys.argv.index('--')+1]]()
