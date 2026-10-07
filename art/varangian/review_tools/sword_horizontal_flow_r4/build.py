"""Reparameterize the complete equipped path; remove inherited phase-rate stalls."""
import bpy, hashlib, json, math
import numpy as np
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector

ROOT=Path(__file__).absolute().parents[4]
OUT=ROOT/'art/varangian/review/sword_horizontal_flow_r4'
SOURCE=ROOT/'art/varangian/review/sword_horizontal_power_r3/Varangian_Sword_Horizontal_Power_R3.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='14d20a73dd4526ac5c03fc3a7711973d5ebd3a17269124ea25718fe449fb4855'
r=json.loads((SOURCE.parent/'manifest.json').read_text())
fit=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/edge_fit.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
visibility={o.name:o.hide_viewport for o in sc.objects if o.type=='MESH'}
for n in visibility:bpy.data.objects[n].hide_viewport=True
sc.frame_set(25);guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
data={n:[] for n in guard};previous={};points=[];body=[]
major=('pelvis','spine_02','spine_03','upperarm_r','lowerarm_r','upperarm_l','thigh_r','thigh_l','calf_r','calf_l')
major=tuple(n for n in major if n in rig.pose.bones)
assert len(major)>=8
times=np.arange(25,125.0001,.0625)
for t in times:
    sc.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update()
    for b in rig.pose.bones:
        l,q,s=b.matrix_basis.decompose();q.make_compatible(previous.get(b.name,q));previous[b.name]=q.copy()
        data[b.name].append(list(l)+list(q)+list(s))
    points.append(rig.matrix_world@rig.pose.bones['hand_r'].matrix@Matrix(r['mounts']['Varangian_Core_sword_shield_Weapon'])@Vector(fit['tip_local']))
    body.append({n:rig.pose.bones[n].matrix.to_quaternion() for n in major})
data={n:np.array(a) for n,a in data.items()}
# Tip arc alone can skip body motion when the hand is stationary. Include a
# small whole-body angular metric, without adding constant progress through
# stationary source holds. All native channels share the resulting phase.
ds=[]
for i in range(1,len(times)):
    angle=max(min((a:=body[i][n].rotation_difference(body[i-1][n]).angle),2*math.pi-a) for n in major)
    ds.append(math.hypot((points[i]-points[i-1]).length,.15*angle))
arc=np.r_[0,np.cumsum(ds)];total=float(arc[-1])
cut0=float(np.interp(69,times,arc));cut1=float(np.interp(77,times,arc));follow=float(np.interp(89,times,arc))
def smooth(u):
    u=max(0,min(1,u));return u*u*u*(10-15*u+6*u*u)
def speed(s):
    if s<cut0:
        v=3.6+2.4*smooth((s-(cut0-.65))/.65)
    elif s<cut1:v=6+7*smooth((s-cut0)/(cut1-cut0))
    elif s<follow:v=13-9.5*smooth((s-cut1)/(follow-cut1))
    else:v=3.5
    # Square-root distance ramp produces finite acceleration and zero endpoint
    # velocity in time. No interior pause or late recovery restart is scheduled.
    v*=math.sqrt(math.sin(math.pi/2*min(1,s/.4)))
    v*=math.sqrt(math.sin(math.pi/2*min(1,(total-s)/.65)))
    return v
# Integrate dt=ds/v on a dense distance grid, then invert a single monotone
# elapsed-time map. There are no independently spliced phase-rate laws.
dist=np.linspace(0,total,60001);mid=(dist[1:]+dist[:-1])/2
elapsed=np.r_[0,np.cumsum(np.diff(dist)/np.array([speed(float(s)) for s in mid]))]*30
duration=float(elapsed[-1]);ACTIVE=25+math.ceil(duration);END=ACTIVE+24
# Round to native frames by uniform scaling, keeping every interval coherent.
elapsed*=((ACTIVE-25)/duration)
def phase(t):
    d=float(np.interp(max(0,min(ACTIVE-25,t-25)),elapsed,dist))
    return float(np.interp(d,arc,times))
def pose(t):
    if t<=25 or t>=ACTIVE:return {n:m.copy() for n,m in guard.items()}
    z=(phase(t)-25)*16;i=min(len(times)-2,int(z));u=z-i;p={}
    for n,a in data.items():
        if n in r['original_finger_pose']:p[n]=Matrix(r['original_finger_pose'][n]);continue
        p0,p1,p2,p3=a[max(0,i-1)],a[i],a[i+1],a[min(len(a)-1,i+2)]
        v=.5*(2*p1+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u**3)
        q=Quaternion(v[3:7]);q.normalize();p[n]=Matrix.LocRotScale(Vector(v[:3]),q,Vector(v[7:]))
    return p
rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_Horizontal_Flow_R4')
props={bpy.data.objects[n]:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']}
for o in props:o.animation_data_clear()
previous={};pp={}
for t in np.arange(1,END+.001,.25):
    for n,m in pose(float(t)).items():rig.pose.bones[n].matrix_basis=m
    for b in rig.pose.bones:
        q=b.rotation_quaternion.copy();q.make_compatible(previous.get(b.name,q));b.rotation_quaternion=q;previous[b.name]=q.copy()
        for path in ('location','rotation_quaternion','scale'):b.keyframe_insert(path,frame=float(t))
    bpy.context.view_layer.update()
    for o,n in props.items():
        m=turn.matrix_world.inverted()@rig.matrix_world@rig.pose.bones[n].matrix@Matrix(r['mounts'][o.name]);l,q,s=m.decompose();q.make_compatible(pp.get(o.name,q));pp[o.name]=q.copy();o.location=l;o.rotation_quaternion=q;o.scale=s
        for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=float(t))
    if t%10==0:print('BODY',t,flush=True)
for o in [rig]+list(props):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
for n,v in visibility.items():bpy.data.objects[n].hide_viewport=v
sc.frame_start=25;sc.frame_end=END;sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Horizontal_Flow_R4_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for key in ('body_candidate','body_candidate_sha256','delivery_distance_law','time_map_join_sigma_native_frames'):r.pop(key,None)
for key in ('target_phases','shield_fit'):
    if key in r:r['source_r1_'+key]=r.pop(key)
def target(source):return 25+float(np.interp(float(np.interp(source,times,arc)),dist,elapsed))
phases={'preparation':[25,target(69)],'delivery':[target(69),target(77)],'followthrough':[target(77),target(89)],'recovery':[target(89),ACTIVE]}
r.update(state='PROPOSED_BODY_ONLY',author_review='pending',candidate=candidate.name,candidate_sha256=sha(candidate),action=rig.animation_data.action.name,source_horizontal_r3=SOURCE.relative_to(ROOT).as_posix(),source_horizontal_r3_sha256=sha(SOURCE),frames=[25,END],body_active_frames=[25,ACTIVE],settle_hold_frames=[ACTIVE,END],phase_frames=phases,delivery_frames=phases['delivery'],preparation_frames=phases['preparation'],followthrough_frames=phases['followthrough'],guard_return_frames=phases['recovery'],allowed_changes='Whole-action arc-based timing; preserve fitted source trajectory, anatomy, fingers, rigid equipment and exact guard; fresh native cloth.',preview_pixels=320)
(OUT/'manifest.json').write_text(json.dumps(r,indent=2))
receipt={'source_sha256':sha(SOURCE),'metric':'hypot(tip arc, .15m * largest major-bone quaternion arc)','arc_total_m':total,'source_distance_landmarks':{'cut_start':cut0,'cut_end':cut1,'follow_end':follow},'phase_frames':phases,'endpoint_velocity':'zero','schedule':'windup 3.6 -> 6; delivery 6 -> 13; follow-through 13 -> 3.5; recovery 3.5 -> zero; quintic distance ramps','phase_map':[{'frame':float(t),'source_frame':phase(float(t))} for t in np.arange(25,ACTIVE+.001,.25)]}
(OUT/'timing_map.json').write_text(json.dumps(receipt,indent=2));print('FLOW_BODY_READY',r['candidate_sha256'],phases,flush=True)
