"""Lower the complete left bow arm; preserve stance, right elbow and scan."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_alert_elbow_open_r39');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r37_frozen_stance',HERE.parent/'alert_side_carry_r38/r38.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
old=prev.old;SOURCE=prev.CANDIDATE;ACTION='Sentinel_Alert_Idle_R39';CANDIDATE=MEDIA/(ACTION+'.blend')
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
    sen=setup();base=sample(sen,0);p=base['pose'];data=json.loads((HERE/'alert_base.json').read_text());mount=Matrix(data['bow_mount']);sel=v.c.regions(sen);allowed=v.seam_permissions(sen);rows=[];chosen=None
    print('## R39 source heads',{n:list(p.head(n)) for n in ('upperarm_l','lowerarm_l','hand_l')},'flex',left_signed(p),flush=True)
    for flex,outward,forward in ((20,-12,-4),(20,-12,-8),(25,-12,-4),(20,-10,0),(20,-8,0),(20,-6,0),(15,-10,-4),(20,-16,-8)):
        trial=p.clone();trial.rotate('lowerarm_l',Quaternion(trial.axis('upperarm_l',0),math.radians(flex-left_signed(p))))
        trial.rotate('upperarm_l',Quaternion(sen.chest_front(trial),math.radians(outward)))
        trial.rotate('upperarm_l',Quaternion(sen.chest_rot(trial)@Vector((1,0,0)),math.radians(forward)))
        bow=trial.m['hand_l']@mount;f=dict(base,pose=trial,bow=bow,nock=bow@Vector(sen.flex.rest_nock));sen.tt.rotation_euler.z=0;m.old.show(sen,f)
        hits,contact=totals(sen,sel,allowed,('l',));q=quiver_contacts(sen,sel,'l');grip=sen.H@bow.translation
        props={n:sum(c.bs.crossings_away(o,[b],[grip],.12) for b in sen.body+sen.review_shield+[sen.quiver]) for n,o in [('bow',sen.bow),('string',sen.string)]};co=[sen.bow.matrix_world@vert.co for vert in sen.bow.data.vertices];low=min(v.z for v in co)
        row={'flex_deg':left_signed(trial),'interior_elbow_deg':180-left_signed(trial),'shoulder_inward_deg':-outward,'shoulder_forward_deg':-forward,'wrist_deg':c.br.wrist_bend(trial,'l',sen.grip['l']['straight']),'hand_position':list(trial.head('hand_l')),'hand_lower_m':(p.head('hand_l')-trial.head('hand_l')).z,'body_hits':hits,'body_contact_regions':contact,'quiver_pairs':q,'prop_pairs':props,'bow_lowest_m':low,'bow_bounds':[[min(v[k] for v in co),max(v[k] for v in co)] for k in range(3)]};rows.append(row);print('## R39 trial',row,flush=True)
        if not hits and not q and not sum(props.values()) and low>.10 and row['hand_lower_m']>.12 and abs(trial.head('hand_l').y)<.11:
            chosen=(trial,row);root=m.prior.prior.source;root.OUT=OUT
            for view,angle in [('front',0),('side',-90),('quarter',45)]:root.render(sen,f,'chosen_'+view,angle)
            break
    write('carry_probe.json',{'source_sha256':c.shot.sha(SOURCE),'records':rows});assert chosen,'No opened elbow trial clears actual equipped geometry'
    trial,row=chosen;data['basis']=c.shot.plain(trial.basis());data['carry_r39']=row;write('alert_base.json',data)
if __name__=='__main__':{'carry':carry,'build':old.build}[sys.argv[sys.argv.index('--')+1]]()
