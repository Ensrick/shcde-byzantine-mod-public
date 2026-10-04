"""Lower the complete left bow arm; preserve stance, right elbow and scan."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_alert_low_bow_r37');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r37_frozen_stance',HERE.parent/'alert_stance_r36/r36.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
old=prev.old;SOURCE=prev.CANDIDATE;ACTION='Sentinel_Alert_Idle_R37';CANDIDATE=MEDIA/(ACTION+'.blend')
old.HERE=HERE;old.OUT=OUT;old.SOURCE=SOURCE;old.ACTION=ACTION;old.CANDIDATE=CANDIDATE
pk=old.pk;m=old.m;c=old.c;v=old.v;FPS=30;DURATION=8
sample=old.sample;native=old.native;write=old.write;totals=old.totals;quiver_contacts=old.quiver_contacts;palm=prev.palm;signed_bend=prev.signed_bend;knee=prev.knee

def setup(candidate=False):
    sen=old.setup(candidate);sen.signs['upperarm_r']=1
    return sen

def left_signed(p):
    u=(p.head('lowerarm_l')-p.head('upperarm_l')).normalized();l=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
    return math.degrees(math.atan2(u.cross(l).dot(p.axis('upperarm_l',0)),u.dot(l)))

def carry():
    sen=setup();old.HERE=HERE.parent/'alert_stance_r36';base=sample(sen,0);old.HERE=HERE
    p=base['pose'];data=json.loads((HERE.parent/'alert_stance_r36/alert_base.json').read_text());mount=Matrix(data['bow_mount']);sel=v.c.regions(sen);allowed=v.seam_permissions(sen);rows=[];chosen=None
    hand_basis=Matrix(data['basis']['hand_l'])
    print('## R37 source heads',{n:list(sen.H@p.head(n)) for n in ('upperarm_l','lowerarm_l','hand_l')},'lengths',{n:p.length[n] for n in ('upperarm_l','lowerarm_l')},flush=True)
    for pos in ((.34,-.20,.94),(.36,-.20,.95),(.34,-.18,.93),(.36,-.16,.94),(.32,-.18,.94),(.38,-.18,.96)):
        for swivel in (30,45,60,0,-30,-60):
            pc=p.clone()
            for n in ('upperarm_l','lowerarm_l','hand_l'):pc.set(n,pc.m[pc.parent[n]]@pc.rel[n])
            target=Matrix.Translation(Vector(pos))@p.m['hand_l'].to_3x3().to_4x4();rep=sen.arm(pc,'l',target,swivel)
            if rep['short_mm']>.05 or not 15<rep['elbow_deg']<90:
                rows.append({'position':pos,'swivel_deg':swivel,'rejected':'reach_or_elbow','short_mm':rep['short_mm'],'elbow_deg':rep['elbow_deg']});continue
            if (sen.H@p.head('lowerarm_l')).z-(sen.H@pc.head('lowerarm_l')).z<.04:
                rows.append({'position':pos,'swivel_deg':swivel,'rejected':'elbow_not_lower'});continue
            pc.set('hand_l',pc.m['lowerarm_l']@pc.rel['hand_l']@hand_basis)
            for twist in (0,15,-15,30,-30,45,-45,60,-60,90,-90,120,-120,150,-150,180):
                trial=pc.clone();trial.rotate('lowerarm_l',Quaternion(trial.axis('lowerarm_l',1),math.radians(twist)));bow=trial.m['hand_l']@mount
                wrist=c.br.wrist_bend(trial,'l',sen.grip['l']['straight']);drop=(sen.H@trial.head('upperarm_l')).z-(sen.H@trial.head('lowerarm_l')).z
                f=dict(base,pose=trial,bow=bow,nock=bow@Vector(sen.flex.rest_nock));m.old.show(sen,f);hits,contact=totals(sen,sel,allowed,('l',));q=quiver_contacts(sen,sel,'l');grip=sen.H@bow.translation
                props={n:sum(c.bs.crossings_away(o,[b],[grip],.12) for b in sen.body+sen.review_shield+[sen.quiver]) for n,o in [('bow',sen.bow),('string',sen.string)]};low=min((sen.bow.matrix_world@vert.co).z for vert in sen.bow.data.vertices)
                row={'position':pos,'swivel_deg':swivel,'forearm_twist_deg':twist,'wrist_deg':wrist,'elbow_deg':rep['elbow_deg'],'elbow_drop_m':drop,'body_hits':hits,'quiver_pairs':q,'prop_pairs':props,'bow_lowest_m':low,'hand_lower_than_r36_m':(sen.H@p.head('hand_l')).z-(sen.H@trial.head('hand_l')).z,'elbow_lower_than_r36_m':(sen.H@p.head('lowerarm_l')).z-(sen.H@trial.head('lowerarm_l')).z};rows.append(row);print('## R37 carry',row,flush=True)
                if wrist<15 and drop>.20 and not hits and not q and not sum(props.values()) and low>.12 and row['hand_lower_than_r36_m']>.16 and row['elbow_lower_than_r36_m']>.04:chosen=(trial,bow,row);break
            if chosen:break
        if chosen:break
    write('carry_probe.json',{'source_sha256':c.shot.sha(SOURCE),'records':rows});assert chosen,'No lowered carry clears equipment with original wrist'
    trial,bow,row=chosen;data['basis']=c.shot.plain(trial.basis());data['bow_mount']=c.shot.plain(mount);data['carry_r37']=row;write('alert_base.json',data)
    root=m.prior.prior.source;root.OUT=OUT
    for t in (0,1.6,4.4,6.4,8):
        f=sample(sen,t);m.old.show(sen,f)
        for view,angle in [('proof_front',0),('proof_side',90),('proof_quarter',45)]:root.render(sen,f,view,angle)
if __name__=='__main__':{'carry':carry,'build':old.build}[sys.argv[sys.argv.index('--')+1]]()
