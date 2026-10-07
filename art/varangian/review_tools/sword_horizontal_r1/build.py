"""Approved Icon Bearer R82 cut on the Varangian, with its own shield and grip."""
import argparse,bpy,hashlib,json,math,sys
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_r1'
args=argparse.ArgumentParser();args.add_argument('--donor',required=True)
opt=args.parse_args(sys.argv[sys.argv.index('--')+1:]);donor=Path(opt.donor)
SOURCE=ROOT/'art/varangian/review/sword_backswing_r4/Varangian_Sword_Backswing_R4.blend'
base=json.loads((ROOT/'art/varangian/review_tools/sword_backswing_r4/manifest.json').read_text())
fit=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/edge_fit.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)==base['candidate_sha256']
assert sha(donor)=='8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.scene.frame_set(25)
guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
digits={n for n in guard if n.startswith(('thumb','index','middle','ring','pinky'))}
left={n for n in guard if n.endswith('_l') and any(s in n for s in ('arm','hand','clavicle','shoulder'))}
bpy.ops.wm.open_mainfile(filepath=str(donor),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert rig.animation_data.action.name=='IB_R82_Restrained_Forearm_Roll'
assert all(not b.constraints for b in rig.pose.bones)
assert max(abs(x-y) for n,m in rest.items() for a,b in zip(m,rig.data.bones[n].matrix_local) for x,y in zip(a,b))<1e-7
for o in sc.objects:
    if o.type=='MESH':o.hide_viewport=True
source=[]
for f in range(61,206):
    sc.frame_set(f);bpy.context.view_layer.update()
    source.append({n:rig.pose.bones[n].matrix_basis.copy() for n in guard})
source_wrist_difference=math.degrees(source[0]['hand_r'].to_quaternion().rotation_difference(guard['hand_r'].to_quaternion()).angle)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];mounts={n:Matrix(m) for n,m in base['mounts'].items()}
axis=Vector(fit['axis_local']);normal=Vector(fit['blade_face_normal_local']);tip=Vector(fit['tip_local']);grip=Vector(fit['grip_axis_pivot_local'])
def smooth(u):return u*u*(3-2*u)
def blend(a,b,u):
    p={}
    for n in a:
        la,qa,sa=a[n].decompose();lb,qb,sb=b[n].decompose();qb.make_compatible(qa)
        p[n]=Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
    return p
def source_sample(s):
    i=min(144,max(0,int(s-61)));p=blend(source[i],source[min(i+1,144)],s-61-i)
    for n in digits|left:p[n]=guard[n].copy()
    return p
def pose(t):
    if t<=25:p={n:m.copy() for n,m in guard.items()}
    elif t<33:p=blend(guard,source[0],smooth((t-25)/8))
    elif t<61:p=source_sample(61+2*(t-33))
    elif t<=73:
        u=(t-61)/12;p=source_sample(float(np.interp(.2*u+.8*u*u,cut_arc,cut_times)))
    elif t<=85:
        u=(t-73)/12;distance=(1-math.exp(-follow_k*u))/(1-math.exp(-follow_k));p=source_sample(float(np.interp(distance,follow_arc,follow_times)))
    elif t<=113:p=source_sample(136+(t-85)*69/28)
    elif t<121:p=blend(source[-1],guard,smooth((t-113)/8))
    else:p={n:m.copy() for n,m in guard.items()}
    for n in digits|left:p[n]=guard[n].copy()
    return p
def put(p):
    for n,m in p.items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update()
rig.animation_data_clear()
def measured_arc(a,b):
    ts=np.arange(a,b+.001,.25);pts=[]
    for t in ts:
        put(source_sample(float(t)));pts.append(rig.matrix_world@rig.pose.bones['hand_r'].matrix@mounts[weapon.name]@tip)
    cumulative=np.r_[0,np.cumsum([(b-a).length for a,b in zip(pts,pts[1:])])];length=float(cumulative[-1]);return ts,cumulative/length,length
cut_times,cut_arc,cut_length=measured_arc(117,124)
follow_times,follow_arc,follow_length=measured_arc(124,136)
ratio=1.8*cut_length/follow_length
lo,hi=.001,40
for _ in range(60):
    mid=(lo+hi)/2
    if mid/(1-math.exp(-mid))<ratio:lo=mid
    else:hi=mid
follow_k=(lo+hi)/2
times=np.arange(1,145.001,.5);poses=[pose(float(t)) for t in times]
tips=[]
for p in poses:
    put(p);tips.append(rig.matrix_world@rig.pose.bones['hand_r'].matrix@mounts[weapon.name]@tip)
angles=[]
for i,t in enumerate(times):
    if not 61<t<73:continue
    put(poses[i]);m=rig.matrix_world@rig.pose.bones['hand_r'].matrix@mounts[weapon.name]
    a=(m.to_3x3()@axis).normalized();v=tips[i+1]-tips[i-1];perp=v-a*v.dot(a)
    if perp.length<1e-6:continue
    wanted=m.to_3x3().inverted()@a.cross(perp).normalized();wanted=(wanted-axis*wanted.dot(axis)).normalized()
    angle=math.atan2(axis.dot(normal.cross(wanted)),normal.dot(wanted));angle=(angle+math.pi/2)%math.pi-math.pi/2
    angles.append((angle,perp.length))
roll=.5*math.atan2(sum(w*math.sin(2*a) for a,w in angles),sum(w*math.cos(2*a) for a,w in angles))
mounts[weapon.name]=mounts[weapon.name]@Matrix.Translation(grip)@Matrix.Rotation(roll,4,axis)@Matrix.Translation(-grip)
props={weapon:'hand_r',bpy.data.objects['Varangian_Core_sword_shield_Shield']:'lowerarm_l'}
props.update({bpy.data.objects[n]:'spine_03' for n in ('Chest clasp boss','Chest clasp disk','Chest clasp inset')})
rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_Horizontal_R1_From_IconBearer_R82')
for o in props:o.animation_data_clear()
previous={};previous_props={}
for t,p in zip(times,poses):
    put(p)
    for b in rig.pose.bones:
        q=b.rotation_quaternion.copy();q.make_compatible(previous.get(b.name,q));b.rotation_quaternion=q;previous[b.name]=q.copy()
        for path in ('location','rotation_quaternion','scale'):b.keyframe_insert(path,frame=float(t))
    bpy.context.view_layer.update()
    for o,n in props.items():
        m=turn.matrix_world.inverted()@rig.matrix_world@rig.pose.bones[n].matrix@mounts[o.name];l,q,s=m.decompose();q.make_compatible(previous_props.get(o.name,q));previous_props[o.name]=q.copy()
        o.location=l;o.rotation_quaternion=q;o.scale=s
        for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=float(t))
for o in [rig]+list(props):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_start=25;sc.frame_end=145;sc.frame_set(25);sc.render.fps=30;bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Horizontal_R1_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
base.update({'state':'PROPOSED_BODY_ONLY','author_review':'pending','approved_candidate_commit':None,'candidate':candidate.name,'candidate_sha256':sha(candidate),
    'source_overhead_r4':SOURCE.relative_to(ROOT).as_posix(),'source_overhead_r4_sha256':sha(SOURCE),
    'donor':'Icon Bearer review/free_cape_r85 approved W scene (supply --donor)','donor_sha256':sha(donor),'donor_action':'IB_R82_Restrained_Forearm_Roll',
    'action':rig.animation_data.action.name,'frames':[25,145],'fps':30,'mounts':{n:[list(r) for r in m] for n,m in mounts.items()},
    'allowed_changes':'Approved donor body/right arm/hand; original Varangian fingers and left shield-arm basis; complete guard blends, rigid edge roll and fresh native cloak.',
    'source_phases':[61,117,124,136,205],'target_phases':[33,61,73,85,113],'guard_return_frames':[113,121],'settle_hold_frames':[121,145],'delivery_distance_law':'.2*u+.8*u*u','followthrough_decay_k':follow_k,'cut_arc_length_m':cut_length,'followthrough_arc_length_m':follow_length,'edge_roll_delta_deg':math.degrees(roll),'donor_wrist_basis_difference_at_entry_deg':source_wrist_difference,
    'protected_left_arm_bones':sorted(left),'cloth':'Original cloak temporarily retained; fresh action solve pending.'})
for obsolete in ('body_candidate','body_candidate_sha256','baseline_r3_sha256','extra_sword_roll_deg'):base.pop(obsolete,None)
(OUT/'manifest.json').write_text(json.dumps(base,indent=2))
print('HORIZONTAL_BODY_READY',base['candidate_sha256'],'roll',math.degrees(roll),'wrist source difference',source_wrist_difference,flush=True)
