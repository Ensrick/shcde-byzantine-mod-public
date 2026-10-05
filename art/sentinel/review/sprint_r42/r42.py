"""Full Quaternius sprint, original cadence, current Sentinel and low arms."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
MEDIA=Path('D:/CodexArtReviews/sentinel_sprint_r42');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
PREV=HERE.parent/'locomotion_r41';RAW=HERE.parent/'locomotion_r40'
sp=importlib.util.spec_from_file_location('r42_previous',PREV/'r41.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
n=r.n;a=r.a;review=r.review
SOURCE=r.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Sprint_R42.blend';STRIDE=4.0
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT
a.CLIPS={'run':'Sprint_Loop'};a.DURATIONS={'run':2/3};a.ACTIONS={'run':'Sentinel_Sprint_R42'}
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n')
a.write=write

def prepare():
    sen=a.setup();sen.rig.animation_data.action=None;boot=a.boots(sen)
    raw=json.loads((RAW/'transfer.json').read_text())['raw_adapted_basis']['run']
    carry=json.loads((PREV/'fitted.json').read_text())['basis']['run'];rows=[];records=[]
    arm_names=['clavicle_'+s for s in 'lr']
    model=a.c.br.Pose(sen.rig)
    for s in 'lr':arm_names+=model.subtree('upperarm_'+s)
    ranges={'l':(1,14),'r':(33,46)}
    anchors={s:model.fk({name:Matrix(mat) for name,mat in raw[start].items()}).head('foot_'+s) for s,(start,end) in ranges.items()}
    for j,b in enumerate(raw):
        basis={name:Matrix(mat) for name,mat in b.items()}
        for name in arm_names:basis[name]=Matrix(carry[j][name])
        p=model.fk(basis);feet={s:p.m['foot_'+s].copy() for s in 'lr'};targets={};weights={}
        for s in 'lr':
            start,end=ranges[s];target=feet[s].translation.copy();weight=a.smooth((j-start+3)/3)*a.smooth((end+3-j)/3)
            anchor=anchors[s]
            target.y=target.y*(1-weight)+(anchor.y+STRIDE*(j-start)/64)*weight
            target.x=target.x*(1-weight)+(.093 if s=='l' else -.093)*weight
            targets[s]=target;weights[s]=weight
        p.apply('pelvis',Matrix.Translation((0,0,.025)))
        for iteration in range(5):
            sen.tt.rotation_euler.z=0;a.m.old.show(sen,a.frame(sen,p,'run',j));bottom=a.sole(sen,boot)
            for s in 'lr':
                target=targets[s]
                if iteration==0:target.z=p.head('foot_'+s).z+(.0015-bottom[s])*weights[s]
                else:target.z+=max(0,.0015-bottom[s])
                target.z+=max(0,.0015-(bottom[s]+target.z-p.head('foot_'+s).z))
                distance=(target-p.head('thigh_'+s)).length;maximum=p.length['thigh_'+s]+p.length['calf_'+s]-.004
                if distance>maximum:p.apply('pelvis',Matrix.Translation((0,0,-(distance-maximum)/max(.5,abs((target-p.head('thigh_'+s)).normalized().z))-.002)))
                short,_=a.c.br.hinge_limb(p,'thigh_'+s,'calf_'+s,target,Vector((.08 if s=='l' else -.08,-1,0)),sen.signs['thigh_'+s])
                assert short<.002
                p.set('foot_'+s,Matrix.Translation(p.head('foot_'+s))@feet[s].to_3x3().to_4x4())
        p.apply('pelvis',Matrix.Translation((0,0,.0015)))
        clean={name:Matrix.LocRotScale(mat.to_translation(),mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()}
        p=model.fk(clean);sen.tt.rotation_euler.z=0;a.m.old.show(sen,a.frame(sen,p,'run',j))
        rows.append(clean);records.append({'phase':j/64,'sole':a.sole(sen,boot),'pelvis_z':p.head('pelvis').z,'foot':{s:list(p.head('foot_'+s)) for s in 'lr'}})
        if j%16==0:print('## full sprint fit',records[-1],flush=True)
    rows[-1]=rows[0]
    write('fitted.json',{'basis':{'run':rows},'mount':a.MOUNT['bow_mount'],'rest_nock':a.MOUNT['rest_nock'],'source_sha256':a.c.shot.sha(SOURCE),'full_original_sprint_body':True,'cycle_s':2/3})
    write('fit_metrics.json',{'run':{'stride_m':STRIDE,'plants':ranges,'rows':records}})
    check_recipe()

def check_recipe():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));rig=bpy.data.objects[a.c.br.RIG]
    rows=json.loads((HERE/'fitted.json').read_text())['basis']['run'];previous=None;steps=[]
    for j,b in enumerate(rows):
        p=a.c.br.Pose(rig).fk({name:Matrix(mat) for name,mat in b.items()})
        if previous:
            angles={name:math.degrees(previous.m[name].to_quaternion().rotation_difference(mat.to_quaternion()).angle) for name,mat in p.m.items()};angles={name:min(v,360-v) for name,v in angles.items()};steps.append({'key':j,'bone':max(angles,key=angles.get),'angle':max(angles.values())})
        previous=p
    write('recipe_check.json',{'steps':steps,'largest_step_deg':max(v['angle'] for v in steps),'coverage':'All65 fitted poses of full original sprint, stable knee branch and original hand controls; native reopen/contact/visual review still required.'})
    assert max(v['angle'] for v in steps)<25

def clips():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
    # The sprint travels along -Y. A leaned/twisted spine's rest-delta
    # projection is unsuitable for naming a fixed front camera.
    zero=0
    for j in range(32):
        f=n.native(sen,'run',j/32);f['phase']=j+1
        for label,angle in [('front',zero),('left',zero+90),('right',zero-90),('rear',zero+180),('quarter',45)]:root.render(sen,f,'run_'+label,angle)
        root.render(sen,f,'run_game',45,True)
        if j%8==0:print('## full sprint rendered',j,flush=True)
    write('review_inputs.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'source_sha256':a.c.shot.sha(SOURCE),'donor_sha256':a.c.shot.sha(a.DONOR),'views':['front','left','right','rear','quarter','game'],'samples_per_view':32,'duration_s':a.DURATIONS,'production_materials':True,'installed':False,'author_review':'pending'})

def carry_grid():
    sen=a.setup(True);sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);records=[]
    for forward,opening in [(5,0),(10,0),(15,0),(20,0),(5,10),(10,10),(15,10),(20,10)]:
        rows=[]
        for j in (20,28,32,36):
            f=n.native(sen,'run',j/64);old=f['pose'];p=old.clone();p.rotate('upperarm_r',Quaternion(sen.chest_rot(p)@Vector((1,0,0)),math.radians(-forward)))
            p.rotate('lowerarm_r',Quaternion(p.axis('upperarm_r',0),math.radians(-opening)))
            sen.rig.animation_data.action=None;sen.tt.rotation_euler.z=0;a.m.old.show(sen,dict(f,pose=p))
            body,_=a.a.totals(sen,sel,allowed,('r',));quiver=a.a.quiver_contacts(sen,sel,'r');rows.append({'key':j,'body':body,'quiver':quiver,'hand_lift_m':p.head('hand_r').z-old.head('hand_r').z,'elbow_deg':a.a.signed_bend(p)})
        record={'forward_deg':forward,'opening_deg':opening,'rows':rows,'failures':sum(x['body']+x['quiver'] for x in rows)};records.append(record);print('## carry grid',record,flush=True)
    write('carry_grid.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'records':records,'coverage':'Four offending native phases, right arm/torso/quiver only. Diagnostic, final full native cycle still required.'})

def adjust_carry():
    forward=float(sys.argv[sys.argv.index('--')+2]);opening=float(sys.argv[sys.argv.index('--')+3]);sen=a.setup();data=json.loads((HERE/'fitted.json').read_text())
    for j,b in enumerate(data['basis']['run']):
        p=a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in b.items()})
        p.rotate('upperarm_r',Quaternion(sen.chest_rot(p)@Vector((1,0,0)),math.radians(-forward)));p.rotate('lowerarm_r',Quaternion(p.axis('upperarm_r',0),math.radians(-opening)))
        p.apply('pelvis',Matrix.Translation((0,0,.004)))
        data['basis']['run'][j]=p.basis()
    data['carry_compensation']={'forward_deg':forward,'opening_deg':opening};data['additional_native_floor_margin_m']=.004;write('fitted.json',data);check_recipe()

def rebake():
    # Reuse the exact preserved checkpoint; change only its newly added action.
    r.HERE=HERE;r.CANDIDATE=CANDIDATE;r.rebake()
    bpy.data.actions[a.ACTIONS['run']]['review']='R42 complete original Sprint_Loop cadence and full-body excursion with native fitted low carry; pending author review'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    receipt=json.loads((HERE/'preservation.json').read_text());receipt['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',receipt)

if __name__=='__main__':{'prepare':prepare,'recipe':check_recipe,'build':n.build,'fresh':n.fresh,'audit':review.audit,'clips':clips,'grid':carry_grid,'adjust':adjust_carry,'rebake':rebake}[sys.argv[sys.argv.index('--')+1]]()
