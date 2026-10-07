"""Retain R2's path; slow preparation and accelerate the entire delivered cut."""
import bpy,hashlib,json,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_power_r3'
SOURCE=ROOT/'art/varangian/review/sword_horizontal_power_r2/Varangian_Sword_Horizontal_Power_R2.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='f664988593d144f6cab1e7b952ce524716d095ba261b751ea4bf832fe6ed24df'
r=json.loads((SOURCE.parent/'manifest.json').read_text())
fit=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/edge_fit.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
visibility={o.name:o.hide_viewport for o in sc.objects if o.type=='MESH'}
for n in visibility:bpy.data.objects[n].hide_viewport=True
sc.frame_set(25);guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones};data={n:[] for n in guard};previous={};points=[]
times=np.arange(23,147.001,.25)
for t in times:
    sc.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update()
    for b in rig.pose.bones:
        l,q,s=b.matrix_basis.decompose();q.make_compatible(previous.get(b.name,q));previous[b.name]=q.copy();data[b.name].append(list(l)+list(q)+list(s))
    points.append(rig.matrix_world@rig.pose.bones['hand_r'].matrix@Matrix(r['mounts']['Varangian_Core_sword_shield_Weapon'])@Vector(fit['tip_local']))
data={n:np.array(a) for n,a in data.items()}
selected=[i for i,t in enumerate(times) if 61<=t<=73];cut_times=times[selected];cut_points=[points[i] for i in selected]
arc=np.r_[0,np.cumsum([(b-a).length for a,b in zip(cut_points,cut_points[1:])])];length=float(arc[-1]);arc/=length
def raw_phase(t):
    if t<=25:return 25.
    if t<69:return 25+(t-25)*36/44
    if t<77:
        u=(t-69)/8;return float(np.interp(.15*u+.85*u*u,arc,cut_times))
    if t<125:return t-4
    return 121.
# Smooth the time-map joins over a fraction of a native frame. This changes
# phase rate only; it does not filter body poses or reuse an old cloth cache.
map_times=np.arange(23,151.001,.0625);raw=np.array([raw_phase(float(t)) for t in map_times])
offset=np.arange(-16,17);weights=np.exp(-.5*(offset*.0625/.25)**2);weights/=weights.sum()
mapped=np.convolve(np.pad(raw,16,mode='edge'),weights,mode='valid')
def phase(t):return float(np.interp(t,map_times,mapped))
def pose(t):
    if t<=25 or t>=125:return {n:m.copy() for n,m in guard.items()}
    z=(phase(t)-23)*4;i=int(z);u=z-i;p={}
    for n,a in data.items():
        if n in r['original_finger_pose']:p[n]=Matrix(r['original_finger_pose'][n]);continue
        p0,p1,p2,p3=a[i-1],a[i],a[i+1],a[i+2]
        v=.5*(2*p1+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u**3)
        q=Quaternion(v[3:7]);q.normalize();p[n]=Matrix.LocRotScale(Vector(v[:3]),q,Vector(v[7:]))
    edge=min((t-25)/2,(125-t)/2,1);edge=max(0,edge);w=edge**3*(10-15*edge+6*edge*edge)
    if w<1:
        for n,m in p.items():
            l,q,s=guard[n].decompose();ll,qq,ss=m.decompose();qq.make_compatible(q)
            p[n]=Matrix.LocRotScale(l.lerp(ll,w),q.slerp(qq,w),s.lerp(ss,w))
    return p
rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_Horizontal_Power_R3')
props={bpy.data.objects[n]:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']}
for o in props:o.animation_data_clear()
previous={};pp={}
for t in np.arange(1,149.001,.25):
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
sc.frame_start=25;sc.frame_end=149;sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Horizontal_Power_R3_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for key in ('body_candidate','body_candidate_sha256','time_map_knots'):r.pop(key,None)
r.update(state='PROPOSED_BODY_ONLY',author_review='pending',candidate=candidate.name,candidate_sha256=sha(candidate),action=rig.animation_data.action.name,source_horizontal_r2=SOURCE.relative_to(ROOT).as_posix(),source_horizontal_r2_sha256=sha(SOURCE),frames=[25,149],body_active_frames=[25,125],settle_hold_frames=[125,149],delivery_frames=[69,77],preparation_frames=[25,69],followthrough_frames=[77,89],guard_return_frames=[117,125],delivery_distance_law='.15*u+.85*u*u',measured_cut_arc_length_m=length,time_map_join_sigma_native_frames=.25,allowed_changes='Whole-action retiming only: slower preparation, shorter accelerating delivery, original R2 native path/grasp/kit and guard; fresh native cloth.',source_pose_smoothing_sigma_native_frames=r.pop('pose_smoothing_sigma_native_frames',.55),preview_pixels=320)
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('R3_BODY_READY',r['candidate_sha256'],flush=True)
