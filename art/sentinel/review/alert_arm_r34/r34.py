"""Scoped R33 alert correction: right forearm/palm orientation only."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';ROOT=HERE.parents[3]
sp=importlib.util.spec_from_file_location('r34_frozen_alert',HERE.parent/'alert_r33/alert.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
SOURCE=old.CANDIDATE;ACTION='Sentinel_Alert_Idle_R34';CANDIDATE=HERE/(ACTION+'.blend')
old.HERE=HERE;old.OUT=OUT;old.SOURCE=SOURCE;old.ACTION=ACTION;old.CANDIDATE=CANDIDATE
pk=old.pk;m=old.m;c=old.c;v=old.v;FPS=old.FPS;DURATION=old.DURATION
def setup(candidate=False):
    sen=old.setup(candidate);sen.signs['upperarm_r']=-1
    return sen
sample=old.sample;native=old.native;write=old.write;totals=old.totals;quiver_contacts=old.quiver_contacts
def palm(p):
    names=[n for n in p.children['hand_r']]
    index=next(n for n in names if 'index' in n);pinky=next(n for n in names if 'pinky' in n)
    wrist=p.head('hand_r');across=p.head(index)-p.head(pinky);length=(p.head(index)+p.head(pinky))*.5-wrist
    assert across.length>.01 and length.length>.01
    return across.cross(length).normalized()
def proof():
    sen=setup();base=sample(sen,0);selected=v.c.regions(sen);allowed=v.seam_permissions(sen);root=m.prior.prior.source;root.OUT=OUT;records=[]
    for angle in (0,90,-90,180):
        f=dict(base);p=base['pose'].clone();axis=(p.head('hand_r')-p.head('lowerarm_r')).normalized();p.rotate('lowerarm_r',Quaternion(axis,math.radians(angle)));f['pose']=p
        m.old.show(sen,f);hits,contacts=totals(sen,selected,allowed,('r',));q=quiver_contacts(sen,selected,'r');normal=palm(p)
        records.append({'angle_deg':angle,'palm_landmark_normal':list(normal),'body_hits':hits,'quiver_pairs':q,'joint_report':v.joint_report(sen,p)['r']});print('## R34 trial',records[-1],flush=True)
        root.render(sen,f,f'proof_{angle}_front',0);root.render(sen,f,f'proof_{angle}_side',90)
        cam=bpy.data.objects['Sentinel_Body_Review_Camera'];sen.tt.rotation_euler.z=0
        for label,eye in [('front',(0,-8,1.6)),('side',(-8,0,1.6))]:
            cam.location=eye;cam.rotation_euler=(Vector((-.33,-.10,1.04))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.58
            bpy.context.scene.render.filepath=str(OUT/f'hand_{angle}_{label}.png');bpy.ops.render.render(write_still=True)
    write('palm_probe.json',{'source_sha256':c.shot.sha(SOURCE),'landmarks':'Index and pinky first finger bone origins and wrist; signed cross product requires visual calibration','records':records})
def arm_proof():
    sen=setup();base=sample(sen,0);selected=v.c.regions(sen);allowed=v.seam_permissions(sen);root=m.prior.prior.source;root.OUT=OUT;records=[]
    rig=sen.rig;rig.animation_data.action=bpy.data.actions['Sentinel_Source_Idle_R6'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    original=c.br.Pose(rig).fk({b.name:b.matrix_basis.copy() for b in rig.pose.bones});original_sign=c.br.hinge_signs(original)['upperarm_r'];rig.animation_data.action=None
    for sign in (1,-1):
        p=base['pose'].clone();target=p.head('hand_r');pole=p.head('lowerarm_r')-p.head('upperarm_r')
        for n in ('upperarm_r','lowerarm_r','hand_r'):p.set(n,p.m[p.parent[n]]@p.rel[n])
        short,bend=c.br.hinge_limb(p,'upperarm_r','lowerarm_r',target,pole,sign)
        p.set('hand_r',p.m['lowerarm_r']@p.rel['hand_r']@sen.grip['r']['straight'].to_matrix().to_4x4())
        f=dict(base,pose=p);m.old.show(sen,f);hits,contacts=totals(sen,selected,allowed,('r',));q=quiver_contacts(sen,selected,'r');normal=palm(p)
        upper_difference=math.degrees(original.m['upperarm_r'].to_quaternion().rotation_difference(p.m['upperarm_r'].to_quaternion()).angle);upper_difference=min(upper_difference,360-upper_difference)
        records.append({'hinge_sign':sign,'source_R6_sign':original_sign,'old_sign':sen.signs['upperarm_r'],'short_mm':short*1000,'elbow_deg':bend,'upper_R6_difference_deg':upper_difference,'palm_normal':list(normal),'body_hits':hits,'quiver_pairs':q,'joint_report':v.joint_report(sen,p)['r']});print('## R34 whole arm',records[-1],flush=True)
        write(f'arm_basis_{sign}.json',c.shot.plain(p.basis()))
        root.render(sen,f,f'arm_{sign}_front',0);root.render(sen,f,f'arm_{sign}_side',90)
        cam=bpy.data.objects['Sentinel_Body_Review_Camera'];sen.tt.rotation_euler.z=0
        for label,eye in [('front',(0,-8,1.6)),('side',(-8,0,1.6))]:
            cam.location=eye;cam.rotation_euler=(Vector((-.33,-.10,1.04))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.58
            bpy.context.scene.render.filepath=str(OUT/f'arm_hand_{sign}_{label}.png');bpy.ops.render.render(write_still=True)
    write('arm_probe.json',{'source_sha256':c.shot.sha(SOURCE),'native_original_R6_hinge_sign':original_sign,'records':records})
def choose():
    sen=setup();selected=v.c.regions(sen);allowed=v.seam_permissions(sen);base=sample(sen,0)
    seed=c.br.Pose(sen.rig).fk({n:Matrix(mat) for n,mat in json.loads((HERE/'arm_basis_-1.json').read_text()).items()});records=[];chosen=None
    for degrees in (0,2,4,6,8):
        p=seed.clone();p.rotate('upperarm_r',Quaternion(sen.chest_front(p),math.radians(-degrees)));f=dict(base,pose=p);m.old.show(sen,f)
        hits,contacts=totals(sen,selected,allowed,('r',));q=quiver_contacts(sen,selected,'r');normal=palm(p)
        record={'outward_deg':degrees,'palm_normal':list(normal),'body_hits':hits,'quiver_pairs':q,'contact':contacts,'hand_shift_m':(p.head('hand_r')-base['pose'].head('hand_r')).length};records.append(record);print('## R34 chosen fit',record,flush=True)
        if hits==0 and q==0:chosen=p;break
    write('fit_probe.json',{'records':records});assert chosen is not None
    data=json.loads((HERE/'alert_base.json').read_text());data['basis']=c.shot.plain(chosen.basis());data['right_fit_r34']=records[-1];write('alert_base.json',data)
    root=m.prior.prior.source;root.OUT=OUT
    for t in (0,1.6,4.4,6.4,8):
        f=sample(sen,t);m.old.show(sen,f);hits,contacts=totals(sen,selected,allowed,('r',));q=quiver_contacts(sen,selected,'r');assert not hits and not q,(t,hits,q)
        for label,angle in [('fitted_front',0),('fitted_side',90),('fitted_close',45)]:root.render(sen,f,label,angle)
if __name__=='__main__':{'proof':proof,'arm_proof':arm_proof,'choose':choose,'build':old.build}[sys.argv[sys.argv.index('--')+1]]()
