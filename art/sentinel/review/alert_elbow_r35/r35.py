"""Relaxed elbow: original hinge sign, rearward elbow pole, inward palm."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
MEDIA=Path('D:/CodexArtReviews/sentinel_alert_elbow_r35');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r35_frozen_arm',HERE.parent/'alert_arm_r34/r34.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
old=prev.old;SOURCE=prev.CANDIDATE;ACTION='Sentinel_Alert_Idle_R35';CANDIDATE=MEDIA/(ACTION+'.blend')
old.HERE=HERE;old.OUT=OUT;old.SOURCE=SOURCE;old.ACTION=ACTION;old.CANDIDATE=CANDIDATE
pk=old.pk;m=old.m;c=old.c;v=old.v;FPS=30;DURATION=8
sample=old.sample;native=old.native;write=old.write;totals=old.totals;quiver_contacts=old.quiver_contacts;palm=prev.palm
def setup(candidate=False):
    sen=old.setup(candidate);sen.signs['upperarm_r']=1
    return sen
def signed_bend(p):
    u=(p.head('lowerarm_r')-p.head('upperarm_r')).normalized();l=(p.head('hand_r')-p.head('lowerarm_r')).normalized()
    return math.degrees(math.atan2(u.cross(l).dot(p.axis('upperarm_r',0)),u.dot(l)))
def probe():
    sen=setup();base=sample(sen,0);selected=v.c.regions(sen);allowed=v.seam_permissions(sen);root=m.prior.prior.source;root.OUT=OUT
    rig=sen.rig;rig.animation_data.action=bpy.data.actions['Sentinel_Source_Idle_R6'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    orig=c.br.Pose(rig).fk({b.name:b.matrix_basis.copy() for b in rig.pose.bones});rig.animation_data.action=None
    print('## native original signed bend',signed_bend(orig),flush=True)
    start=base['pose'];shoulder=start.head('upperarm_r');direction=(start.head('hand_r')-shoulder).normalized();l1=start.length['upperarm_r'];l2=start.length['lowerarm_r'];rows=[]
    for flex in (30,40):
        distance=math.sqrt(l1*l1+l2*l2+2*l1*l2*math.cos(math.radians(flex)));target=shoulder+direction*distance
        for outward in (0,-.35,-.7):
            p=start.clone()
            for n in ('upperarm_r','lowerarm_r','hand_r'):p.set(n,p.m[p.parent[n]]@p.rel[n])
            pole=sen.chest_rot(p)@Vector((outward,1,0));short,bend=c.br.hinge_limb(p,'upperarm_r','lowerarm_r',target,pole,1)
            p.set('hand_r',p.m['lowerarm_r']@p.rel['hand_r']@Matrix(start.basis()['hand_r']))
            f=dict(base,pose=p);m.old.show(sen,f);hits,contact=totals(sen,selected,allowed,('r',));q=quiver_contacts(sen,selected,'r');normal=palm(p);inward=(sen.chest_rot(p)@Vector((1,0,0))).normalized()
            label=f'flex{flex}_pole{abs(outward):.2f}';row={'label':label,'flex_deg':bend,'signed_bend_deg':signed_bend(p),'original_signed_bend_deg':signed_bend(orig),'pole_outward':outward,'body_hits':hits,'quiver_pairs':q,'palm_inward_dot':normal.dot(inward),'palm_normal':list(normal),'hand_shift_m':(p.head('hand_r')-start.head('hand_r')).length};rows.append(row);print('## R35 trial',row,flush=True)
            write(label+'_basis.json',c.shot.plain(p.basis()))
            for view,angle in [('front',0),('side',90),('quarter',45)]:root.render(sen,f,label+'_'+view,angle)
    write('elbow_probe.json',{'source_sha256':c.shot.sha(SOURCE),'reference':'Original native R6 bend direction; unchanged original UAL2 scan reference retained','records':rows})
def choose():
    name=sys.argv[sys.argv.index('--')+2];data=json.loads((HERE/'alert_base.json').read_text());data['basis']=json.loads((HERE/(name+'_basis.json')).read_text());data['right_fit_r35']=next(r for r in json.loads((HERE/'elbow_probe.json').read_text())['records'] if r['label']==name);write('alert_base.json',data)
def fit():
    sen=setup();base=sample(sen,0);selected=v.c.regions(sen);allowed=v.seam_permissions(sen);root=m.prior.prior.source;root.OUT=OUT;rows=[];chosen=None
    for pole in ('0.00','0.35'):
        basis=json.loads((HERE/f'flex30_pole{pole}_basis.json').read_text())
        for outward in (0,2,4,6):
            p=c.br.Pose(sen.rig).fk({n:Matrix(mat) for n,mat in basis.items()});p.rotate('upperarm_r',Quaternion(sen.chest_front(p),math.radians(-outward)))
            axis=(p.head('hand_r')-p.head('lowerarm_r')).normalized();inward=(sen.chest_rot(p)@Vector((1,0,0))).normalized();normal=palm(p);desired=(inward-axis*inward.dot(axis)).normalized();turn=math.atan2(axis.dot(normal.cross(desired)),normal.dot(desired));p.rotate('lowerarm_r',Quaternion(axis,turn))
            f=dict(base,pose=p);m.old.show(sen,f);hits,contact=totals(sen,selected,allowed,('r',));q=quiver_contacts(sen,selected,'r');label=f'fit_pole{pole}_out{outward}';row={'label':label,'source_pole':pole,'shoulder_outward_deg':outward,'forearm_pronation_deg':math.degrees(turn),'signed_bend_deg':signed_bend(p),'body_hits':hits,'quiver_pairs':q,'palm_inward_dot':palm(p).dot(inward),'palm_world_up_dot':(sen.H.to_3x3()@palm(p)).normalized().z};rows.append(row);print('## R35 fit',row,flush=True)
            write(label+'_basis.json',c.shot.plain(p.basis()))
            for view,angle in [('front',0),('side',90),('quarter',45)]:root.render(sen,f,label+'_'+view,angle)
            if not hits and not q and row['palm_inward_dot']>.9 and abs(row['forearm_pronation_deg'])<50:
                chosen=(p,row);break
        if chosen:break
    write('elbow_fit.json',{'source_sha256':c.shot.sha(SOURCE),'records':rows});assert chosen
    data=json.loads((HERE/'alert_base.json').read_text());data['basis']=c.shot.plain(chosen[0].basis());data['right_fit_r35']=chosen[1];write('alert_base.json',data)
if __name__=='__main__':{'probe':probe,'fit':fit,'choose':choose,'build':old.build}[sys.argv[sys.argv.index('--')+1]]()
