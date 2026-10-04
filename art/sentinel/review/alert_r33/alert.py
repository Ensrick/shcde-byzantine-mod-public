"""Upright equipped alert carry and slow source-derived head scan."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=HERE/'out';OUT.mkdir(exist_ok=True)
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);return mod
x=module('r33_tools',HERE.parent/'idle_r32/idle.py');pk=x.pk;m=x.m;c=x.c;v=m.old.geom.v
SOURCE=HERE.parent/'idle_r32/Sentinel_Ready_Idle_R32.blend';ACTION='Sentinel_Alert_Idle_R33';CANDIDATE=HERE/(ACTION+'.blend');FPS=30;DURATION=8.
def write(name,data):(HERE/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def setup(candidate=False):
    x.HERE=HERE;x.OUT=OUT;x.SOURCE=SOURCE;x.CANDIDATE=CANDIDATE;x.ACTION=ACTION
    return x.setup(candidate)
def totals(sen,selected,allowed,sides=('l','r')):
    contact,_=v.check(sen,selected,allowed,sides=sides)
    return sum(sum(r['surface_pairs'].values())+sum(r['contained_points'].values()) for r in contact.values()),contact
def quiver_contacts(sen,sel,side):
    co,tr,_=v.c.evaluated(sen,sen.quiver.name);assert co and tr
    quiver=BVHTree.FromPolygons(co,tr,all_triangles=True);points=[];faces=[]
    for name in v.c.ARM_OBJECTS:
        co,tr,_=v.c.evaluated(sen,name);offset=len(points);points.extend(co)
        faces.extend(tuple(offset+i for i in tr[j]) for j in sel[name]['sides'][side]['triangles'])
    assert len(faces)>100
    return len(BVHTree.FromPolygons(points,faces,all_triangles=True).overlap(quiver))
def pose_bow(sen,p,bow):return {'pose':p,'bow':bow,'nock':bow@Vector(sen.flex.rest_nock),'arrow':None,'source_phase':1,'phase':1,'time_s':0}
def prepare(sen):
    ready=x.start(sen);mount=ready['pose'].m['hand_l'].inverted()@ready['bow']
    rig=sen.rig;rig.animation_data.action=bpy.data.actions['Sentinel_Source_Idle_R6'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    ready_basis=ready['pose'].basis()
    for n in sen.digits:basis[n]=ready_basis[n]
    rig.animation_data.action=None;p=c.br.Pose(rig).fk(basis);sen.apply(p)
    sole=[]
    for obj in sen.body:
        if not obj.vertex_groups:continue
        co,_,weights=m.old.fit.c.evaluated(sen,obj.name)
        ids=[i for i,w in enumerate(weights) if sum(q for n,q in w.items() if n in ('foot_l','ball_l','foot_r','ball_r'))>.85]
        sole.extend((sen.H@co[i]).z for i in ids)
    assert len(sole)>20
    delta=sen.H.to_3x3().inverted()@Vector((0,0,.0002-min(sole)));p.apply('root',Matrix.Translation(delta))
    selected=v.c.regions(sen);allowed=v.seam_permissions(sen);front=sen.chest_front(p).normalized();report={'right':[],'left':[],'whole_root_floor_offset':list(delta)}
    right=None
    for degrees in (0,2,4,6,8,10,12):
        trial=p.clone();trial.rotate('upperarm_r',Quaternion(front,math.radians(-degrees)));sen.apply(trial)
        hits,contact=totals(sen,selected,allowed,('r',));report['right'].append({'source':'original_idle_arms','outward_deg':degrees,'hits':hits,'contact':contact})
        print('## R33 right original',degrees,hits,flush=True)
        if hits==0:right=trial;break
    if right is None:
        rb=p.basis()
        for n in ('clavicle_r','upperarm_r','lowerarm_r','hand_r'):rb[n]=ready_basis[n]
        carried=c.br.Pose(rig).fk(rb)
        for degrees in (0,2,4,6,8,10,12):
            trial=carried.clone();trial.rotate('upperarm_r',Quaternion(front,math.radians(-degrees)));sen.apply(trial)
            hits,contact=totals(sen,selected,allowed,('r',));report['right'].append({'source':'current_fitted_right_arm','outward_deg':degrees,'hits':hits,'contact':contact})
            print('## R33 right fitted',degrees,hits,flush=True)
            if hits==0:right=trial;break
    write('carry_probe.json',report)
    assert right is not None,'No clear natural right arm';p=right
    m.old.show(sen,pose_bow(sen,p,ready['bow']))
    if quiver_contacts(sen,selected,'r'):
        right=None
        for hx,hy,hz in [(xx,yy,zz) for xx in (-.34,-.38,-.42) for yy in (-.12,-.18,-.06) for zz in (.92,.96,1.)]:
            for pole_x in (-.3,-.6,-1.):
                trial=p.clone()
                for n in ('upperarm_r','lowerarm_r','hand_r'):trial.set(n,trial.m[trial.parent[n]]@trial.rel[n])
                short,bend=c.br.hinge_limb(trial,'upperarm_r','lowerarm_r',Vector((hx,hy,hz)),Vector((pole_x,-.8,-.35)),sen.signs['upperarm_r'])
                if short>.00005:continue
                natural=trial.m['lowerarm_r']@trial.rel['hand_r']@sen.grip['r']['straight'].to_matrix().to_4x4()
                trial.set('hand_r',natural);m.old.show(sen,pose_bow(sen,trial,ready['bow']))
                hits,contact=totals(sen,selected,allowed,('r',));qhits=quiver_contacts(sen,selected,'r')
                record={'source':'relaxed_right_forward_fit','hand':[hx,hy,hz],'pole_x':pole_x,'hits':hits,'quiver_pairs':qhits,'elbow_deg':bend,'wrist_deg':c.br.wrist_bend(trial,'r',sen.grip['r']['straight']),'contact':contact}
                report['right'].append(record);print('## R33 right clear quiver',record,flush=True)
                if not hits and not qhits:right=trial;break
            if right:break
        write('carry_probe.json',report);assert right is not None,'No right arm clear of torso and quiver';p=right
    best=None
    # A lowered carry must also have a lowered elbow and an upright bow.
    # Merely choosing the first collision-free solution produced a raised
    # elbow and almost horizontal bow in the rejected proof.
    for height,px,py in [(h,xx,yy) for h in (1.10,1.06,1.14,1.,.96) for xx in (.34,.38,.42) for yy in (-.22,-.28,-.16)]:
        for tilt in (0,15,-15,30,-30,45,-45):
            z=Vector((0,math.sin(math.radians(tilt)),math.cos(math.radians(tilt))))
            for roll in (180,150,-150,120,-120,90,-90,60,-60,30,-30,0):
                bow=c.bs.frame_z((px,py,height),z,roll,(1,0,0))
                hand=bow@mount.inverted()
                for swivel in (0,30,-30,60,-60,90,-90,120,-120,150,-150,180):
                    trial,rep=m.old.fit.fixed(sen,p,'l',hand,swivel)
                    wrist=c.br.wrist_bend(trial,'l',sen.grip['l']['straight'])
                    drop=(sen.H@trial.head('upperarm_l')).z-(sen.H@trial.head('lowerarm_l')).z
                    lateral=abs((trial.head('lowerarm_l')-trial.head('upperarm_l')).x)
                    if rep['short_mm']>.05 or wrist>14 or drop<.19 or lateral>.21:continue
                    f=pose_bow(sen,trial,bow);m.old.show(sen,f);hits,contact=totals(sen,selected,allowed,('l',))
                    grip=sen.H@bow.translation
                    props={n:sum(c.bs.crossings_away(o,[b],[grip],.12) for b in sen.body+sen.review_shield+[sen.quiver]) for n,o in [('bow',sen.bow),('string',sen.string)]}
                    low=min((sen.bow.matrix_world@vert.co).z for vert in sen.bow.data.vertices)
                    record={'height':height,'position_x':px,'position_y':py,'tilt':tilt,'roll':roll,'swivel':swivel,'wrist_deg':wrist,'elbow_deg':rep['elbow_deg'],'elbow_drop_m':drop,'elbow_lateral_m':lateral,'hits':hits,'props':props,'bow_lowest_m':low};report['left'].append(record)
                    print('## R33 carry',record,flush=True)
                    if hits==0 and sum(props.values())==0 and low>.035:
                        best=(trial,bow,record);break
                if best:break
            if best:break
        if best:break
    write('carry_probe.json',report)
    assert best is not None,'No clear low carry with natural wrist'
    p,bow,chosen=best;basis=p.basis();p=c.br.Pose(rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in basis.items()})
    mount=p.m['hand_l'].inverted()@bow
    write('alert_base.json',{'basis':c.shot.plain(p.basis()),'bow_mount':c.shot.plain(mount),'rest_nock':list(sen.flex.rest_nock),'chosen':chosen,'right_fit':report['right'][-1],'fingers_source':'protected R31/R32 ready source','root_floor_offset':list(delta)})
    return p,mount
def pchip(values,times,t):
    i=max(0,min(len(times)-2,int(np.searchsorted(times,t,side='right')-1)));h=times[i+1]-times[i];u=(t-times[i])/h
    slopes=np.diff(values)/np.diff(times);d=[0.]*len(values)
    for j in range(1,len(values)-1):
        a,b=slopes[j-1],slopes[j]
        if a*b>0:d[j]=2*a*b/(a+b)
    return (2*u**3-3*u**2+1)*values[i]+(u**3-2*u**2+u)*h*d[i]+(-2*u**3+3*u**2)*values[i+1]+(u**3-u**2)*h*d[i+1]
def sample(sen,t):
    data=json.loads((HERE/'alert_base.json').read_text());basis={n:Matrix(mat) for n,mat in data['basis'].items()}
    donor=json.loads((HERE.parent/'idle_r32/donor.json').read_text())['rotations']
    u=(t%4)/4;pos=u*(len(donor)-1);i=min(len(donor)-2,int(pos));fraction=pos-i;closing=u*u*u*(u*(u*6-15)+10)
    for n in ('spine_01','spine_02','spine_03'):
        q0=Quaternion(donor[0][n]);q=q0.inverted()@Quaternion(donor[i][n]).slerp(Quaternion(donor[i+1][n]),fraction)
        residual=q0.inverted()@Quaternion(donor[-1][n]);q=q@Quaternion((1,0,0,0)).slerp(residual.inverted(),closing)
        loc,base,scale=basis[n].decompose();basis[n]=Matrix.LocRotScale(loc,base@q,scale)
    scan=json.loads((HERE/'scan_reference.json').read_text());rows=scan['samples']
    # The original clip shakes its head rapidly between the broad turns.
    # Retain its primary excursions, spread them over the eight-second scan,
    # and omit those repeated shake reversals. This is an explicit adaptation,
    # not a wholesale retarget of every original head key.
    ids=(0,5,10,15,24,30);times=(0,1.6,4.4,6.4,7.4,8.)
    yaw=pchip([rows[j]['yaw_deg'] for j in ids],times,t)*1.5
    residual=rows[-1]['yaw_deg'];u=t/DURATION;weight=u*u*u*(u*(u*6-15)+10);yaw-=1.5*residual*weight
    p=c.br.Pose(sen.rig).fk(basis)
    for n,factor in [('spine_01',.02),('spine_02',.03),('spine_03',.03),('neck_01',.32),('Head',.60)]:p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(yaw*factor)))
    p=c.br.Pose(sen.rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in p.basis().items()})
    bow=p.m['hand_l']@Matrix(data['bow_mount'])
    return {'pose':p,'bow':bow,'nock':bow@Vector(data['rest_nock']),'arrow':None,'source_phase':1,'phase':round(t*FPS)+1,'time_s':t,'scan_yaw_deg':yaw}
def native(sen,t):
    frame=1+t*FPS;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
    p=c.br.Pose(sen.rig).fk({b.name:b.matrix_basis.copy() for b in sen.rig.pose.bones});data=json.loads((HERE/'alert_base.json').read_text());bow=p.m['hand_l']@Matrix(data['bow_mount'])
    return {'pose':p,'bow':bow,'nock':bow@Vector(data['rest_nock']),'arrow':None,'source_phase':1,'phase':round(t*FPS)+1,'time_s':t}
def proof():
    sen=setup();prepare(sen);root=m.prior.prior.source;root.OUT=OUT
    for t in (0,1.6,3.2,4.8,6.4,8):
        f=sample(sen,t)
        for label,angle in [('proof_front',0),('proof_side',90),('proof_close',45)]:root.render(sen,f,label,angle)
    write('source_inputs.json',{'source_sha256':c.shot.sha(SOURCE),'scan':c.shot.sha(HERE/'scan_reference.json'),'breathing':c.shot.sha(HERE.parent/'idle_r32/donor.json')})
def build():
    sen=setup();assert (HERE/'alert_base.json').exists();rows=[sample(sen,j/FPS) for j in range(round(DURATION*FPS)+1)];bases=[f['pose'].basis() for f in rows]
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));baseline=pk.protected_snapshot();materials=pk.p.materials();mounts=pk.old.mounts();actions={a.name:pk.old.action_hash(a) for a in bpy.data.actions}
    rig=bpy.data.objects[c.br.RIG];original=rig.animation_data.action;frame=bpy.context.scene.frame_current;poses={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    action=bpy.data.actions.new(ACTION);action.use_fake_user=True;rig.animation_data.action=action;times=np.arange(len(rows),dtype=float)+1
    for n in bases[0]:
        trs=[b[n].decompose() for b in bases];qs=[v[1].copy() for v in trs]
        for j in range(1,len(qs)):
            if qs[j-1].dot(qs[j])<0:qs[j].negate()
        for prop,values in [('location',[v[0] for v in trs]),('scale',[v[2] for v in trs]),('rotation_quaternion',qs)]:
            if prop=='rotation_quaternion' and rig.pose.bones[n].rotation_mode!='QUATERNION':prop='rotation_euler';values=[q.to_euler(rig.pose.bones[n].rotation_mode) for q in qs]
            for i in range(len(values[0])):
                curve=action.fcurves.new(f'pose.bones["{n}"].{prop}',index=i,action_group=n);curve.keyframe_points.add(len(rows));curve.keyframe_points.foreach_set('co',np.column_stack([times,[v[i] for v in values]]).ravel())
                for k in curve.keyframe_points:k.interpolation='LINEAR'
                curve.update()
    action['source_sha256']=c.shot.sha(SOURCE);action['fps']=FPS;action['review']='R33 alert, lowered bow, slow source-derived scan, pending author'
    rig.animation_data.action=original;bpy.context.scene.frame_set(frame)
    for n,mat in poses.items():rig.pose.bones[n].matrix_basis=mat
    bpy.context.view_layer.update();bpy.context.scene.render.fps=FPS;bpy.context.scene.frame_end=len(rows)
    assert pk.protected_snapshot()==baseline and pk.p.materials()==materials and pk.old.mounts()==mounts
    assert {a.name:pk.old.action_hash(a) for a in bpy.data.actions if a.name!=ACTION}==actions
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    write('preservation.json',{'candidate_sha256':c.shot.sha(CANDIDATE),'source_sha256':c.shot.sha(SOURCE),'baseline':baseline,'materials':materials,'mounts':mounts,'original_actions':actions,'new_action':ACTION,'frame_count':len(rows),'fps':FPS,'duration_s':DURATION,'vendor_meshes_saved':False})
    write('intended.json',{'basis':[{n:c.shot.plain(mat) for n,mat in b.items()} for b in bases]});print('## R33 saved',len(rows),'frames',flush=True)
if __name__=='__main__':{'proof':proof,'build':build}[sys.argv[sys.argv.index('--')+1]]()
