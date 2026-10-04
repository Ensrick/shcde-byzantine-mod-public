"""Wider soft-knee alert stance and close front bow carry; preserve right elbow."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_alert_stance_r36');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r36_frozen_elbow',HERE.parent/'alert_elbow_r35/r35.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
old=prev.old;SOURCE=prev.CANDIDATE;ACTION='Sentinel_Alert_Idle_R36';CANDIDATE=MEDIA/(ACTION+'.blend')
old.HERE=HERE;old.OUT=OUT;old.SOURCE=SOURCE;old.ACTION=ACTION;old.CANDIDATE=CANDIDATE
pk=old.pk;m=old.m;c=old.c;v=old.v;FPS=30;DURATION=8
sample=old.sample;native=old.native;write=old.write;totals=old.totals;quiver_contacts=old.quiver_contacts;palm=prev.palm;signed_bend=prev.signed_bend
def setup(candidate=False):
    sen=old.setup(candidate);sen.signs['upperarm_r']=1
    return sen
def knee(p,s):
    return math.degrees((p.head('calf_'+s)-p.head('thigh_'+s)).angle(p.head('foot_'+s)-p.head('calf_'+s)))
def sole_min(sen):
    values={s:[] for s in 'lr'}
    for obj in sen.body:
        if obj.type!='MESH' or not obj.vertex_groups:continue
        co,_,w=v.c.evaluated(sen,obj.name)
        for s in 'lr':values[s].extend((sen.H@co[i]).z for i,weights in enumerate(w) if sum(q for n,q in weights.items() if n in ('foot_'+s,'ball_'+s))>.85)
    assert all(len(v)>10 for v in values.values())
    return {s:min(v) for s,v in values.items()}
def stance():
    sen=setup();base=sample(sen,0);start=base['pose'];feet={s:start.m['foot_'+s].copy() for s in 'lr'};centre=(feet['l'].translation+feet['r'].translation)*.5;root=m.prior.prior.source;root.OUT=OUT;rows=[];chosen=None
    for drop in (.015,.025,.035,.045):
        p=start.clone();p.apply('pelvis',Matrix.Translation(Vector((0,0,-drop))));targets={}
        for s,sign in [('l',1),('r',-1)]:
            ft=feet[s].copy();ft.translation.x=centre.x+sign*.20;ft.translation.y=centre.y-sign*.065
            ft=Matrix.Translation(ft.translation)@Matrix.Rotation(math.radians(sign*8),4,'Z')@ft.to_3x3().to_4x4();targets[s]=ft
        for iteration in range(3):
            for s in 'lr':
                ft=targets[s];pole=ft.to_3x3()@(feet[s].inverted().to_3x3()@(start.head('ball_'+s)-start.head('foot_'+s)));pole.z=0;pole.normalize()
                short,bend=c.br.hinge_limb(p,'thigh_'+s,'calf_'+s,ft.translation,pole,sen.signs['thigh_'+s]);assert short<1e-5,('reach',drop,s,short)
                p.set('foot_'+s,Matrix.Translation(p.head('foot_'+s))@ft.to_3x3().to_4x4())
            sen.apply(p);floor=sole_min(sen)
            if iteration<2:
                for s in 'lr':targets[s].translation.z+=.0003-floor[s]
        f=dict(base,pose=p,bow=p.m['hand_l']@Matrix(json.loads((HERE/'alert_base.json').read_text())['bow_mount']));f['nock']=f['bow']@Vector(sen.flex.rest_nock)
        row={'pelvis_drop_m':drop,'ankle_separation_m':(p.head('foot_l')-p.head('foot_r')).length,'ankle_width_m':abs(p.head('foot_l').x-p.head('foot_r').x),'stagger_m':abs(p.head('foot_l').y-p.head('foot_r').y),'knee_deg':{s:knee(p,s) for s in 'lr'},'sole_min_m':floor};rows.append(row);print('## R36 stance',row,flush=True)
        write(f'stance_drop{drop:.3f}_basis.json',c.shot.plain(p.basis()))
        for view,angle in [('front',0),('side',90),('quarter',45)]:root.render(sen,f,f'stance_{drop:.3f}_{view}',angle)
        if all(8<angle<25 for angle in row['knee_deg'].values()):chosen=(p,row);break
    write('stance_probe.json',{'source_sha256':c.shot.sha(SOURCE),'records':rows});assert chosen,'No soft supported stance'
    data=json.loads((HERE/'alert_base.json').read_text());data['basis']=c.shot.plain(chosen[0].basis());data['stance_r36']=chosen[1];write('alert_base.json',data)
def carry():
    sen=setup();base=sample(sen,0);p=base['pose'];data=json.loads((HERE/'alert_base.json').read_text());mount=Matrix(data['bow_mount']);sel=v.c.regions(sen);allowed=v.seam_permissions(sen);rows=[];chosen=None
    for pos in ((.20,-.40,1.12),(.24,-.40,1.12),(.18,-.46,1.14),(.26,-.43,1.08)):
        for z in ((-.25,-.15,.95),(-.40,-.15,.90),(0,-.25,.97)):
            for roll in (-150,150,-120,120,180):
                bow=c.bs.frame_z(pos,Vector(z).normalized(),roll,(1,0,0));hand=bow@mount.inverted()
                for swivel in (-30,0,30,-60,60):
                    trial,rep=m.old.fit.fixed(sen,p,'l',hand,swivel);wrist=c.br.wrist_bend(trial,'l',sen.grip['l']['straight']);drop=(sen.H@trial.head('upperarm_l')).z-(sen.H@trial.head('lowerarm_l')).z
                    if rep['short_mm']>.05 or wrist>15 or drop<.15 or not 25<rep['elbow_deg']<115:continue
                    f=dict(base,pose=trial,bow=bow,nock=bow@Vector(sen.flex.rest_nock));m.old.show(sen,f);hits,contact=totals(sen,sel,allowed,('l',));q=quiver_contacts(sen,sel,'l');grip=sen.H@bow.translation
                    props={n:sum(c.bs.crossings_away(o,[b],[grip],.12) for b in sen.body+sen.review_shield+[sen.quiver]) for n,o in [('bow',sen.bow),('string',sen.string)]};low=min((sen.bow.matrix_world@vert.co).z for vert in sen.bow.data.vertices)
                    row={'position':pos,'axis':z,'roll_deg':roll,'swivel_deg':swivel,'wrist_deg':wrist,'elbow_deg':rep['elbow_deg'],'elbow_drop_m':drop,'body_hits':hits,'quiver_pairs':q,'prop_pairs':props,'bow_lowest_m':low};rows.append(row);print('## R36 carry',row,flush=True)
                    if not hits and not q and not sum(props.values()) and low>.08:chosen=(trial,bow,row);break
                if chosen:break
            if chosen:break
        if chosen:break
    write('carry_probe.json',{'records':rows});assert chosen,'No close front carry clears equipment'
    trial,bow,row=chosen;data['basis']=c.shot.plain(trial.basis());data['bow_mount']=c.shot.plain(trial.m['hand_l'].inverted()@bow);data['carry_r36']=row;write('alert_base.json',data)
    root=m.prior.prior.source;root.OUT=OUT
    for t in (0,1.6,4.4,6.4,8):
        f=sample(sen,t);m.old.show(sen,f)
        for view,angle in [('proof_front',0),('proof_side',90),('proof_quarter',45)]:root.render(sen,f,view,angle)
if __name__=='__main__':{'stance':stance,'carry':carry,'build':old.build}[sys.argv[sys.argv.index('--')+1]]()
