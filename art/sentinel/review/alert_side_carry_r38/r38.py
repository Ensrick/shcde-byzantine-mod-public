"""Lower the complete left bow arm; preserve stance, right elbow and scan."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_alert_side_carry_r38');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r37_frozen_stance',HERE.parent/'alert_low_bow_r37/r37.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
old=prev.old;SOURCE=prev.CANDIDATE;ACTION='Sentinel_Alert_Idle_R38';CANDIDATE=MEDIA/(ACTION+'.blend')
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
    original=p.m['hand_l'].copy()
    for pos in ((.36,-.20,1.00),(.38,-.18,1.02),(.34,-.22,1.00),(.38,-.22,1.02),(.34,-.18,1.02),(.40,-.18,1.04),(.36,-.24,1.04),(.32,-.20,1.04)):
        hand=Matrix.Translation(Vector(pos))@original.to_3x3().to_4x4()
        for swivel in (0,30,-30,60,-60,90,-90,120,-120,150,-150,180):
            trial,rep=m.old.fit.fixed(sen,p,'l',hand,swivel);wrist=c.br.wrist_bend(trial,'l',sen.grip['l']['straight']);drop=(sen.H@p.head('hand_l')).z-(sen.H@trial.head('hand_l')).z
            row={'position':pos,'swivel_deg':swivel,'wrist_deg':wrist,'elbow_deg':rep['elbow_deg'],'short_mm':rep['short_mm'],'hand_lower_than_r36_m':drop}
            if rep['short_mm']>.05 or wrist>30 or not 15<rep['elbow_deg']<100 or drop<.07:row['rejected']='reach_or_wrist_or_height';rows.append(row);print('## R38 reject',row,flush=True);continue
            bow=trial.m['hand_l']@mount;f=dict(base,pose=trial,bow=bow,nock=bow@Vector(sen.flex.rest_nock));m.old.show(sen,f);hits,contact=totals(sen,sel,allowed,('l',));q=quiver_contacts(sen,sel,'l');grip=sen.H@bow.translation
            props={n:sum(c.bs.crossings_away(o,[b],[grip],.12) for b in sen.body+sen.review_shield+[sen.quiver]) for n,o in [('bow',sen.bow),('string',sen.string)]};low=min((sen.bow.matrix_world@vert.co).z for vert in sen.bow.data.vertices)
            error=math.degrees(original.to_quaternion().rotation_difference(trial.m['hand_l'].to_quaternion()).angle);error=min(error,360-error)
            row.update(body_hits=hits,quiver_pairs=q,prop_pairs=props,bow_lowest_m=low,hand_orientation_error_deg=error);rows.append(row);print('## R38 carry',row,flush=True)
            if not hits and not q and not sum(props.values()) and low>.12 and error<.01:chosen=(trial,bow,row);break
        if chosen:break
    write('carry_probe.json',{'source_sha256':c.shot.sha(SOURCE),'orientation_reference_sha256':c.shot.sha(prev.SOURCE),'records':rows});assert chosen,'No side carry clears equipment while retaining upright hand/bow orientation'
    trial,bow,row=chosen;data['basis']=c.shot.plain(trial.basis());data['bow_mount']=c.shot.plain(mount);data['carry_r38']=row;write('alert_base.json',data)
    root=m.prior.prior.source;root.OUT=OUT
    for t in (0,1.6,4.4,6.4,8):
        f=sample(sen,t);m.old.show(sen,f)
        for view,angle in [('proof_front',0),('proof_side',90),('proof_quarter',45)]:root.render(sen,f,view,angle)
if __name__=='__main__':{'carry':carry,'build':old.build}[sys.argv[sys.argv.index('--')+1]]()
