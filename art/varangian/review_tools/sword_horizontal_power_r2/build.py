"""Smooth the current fitted horizontal action and sharpen its coupled timing."""
import bpy, hashlib, json, math
import numpy as np
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
ROOT=Path(__file__).absolute().parents[4]
OUT=ROOT/'art/varangian/review/sword_horizontal_power_r2'
SOURCE=ROOT/'art/varangian/review/sword_horizontal_r1/Varangian_Sword_Horizontal_R1.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='5c91b735f56c6dbc26356ead0b622aa306cb23506fa073db8aef9f056c559bb6'
r=json.loads((SOURCE.parent/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
visibility={o.name:o.hide_viewport for o in sc.objects if o.type=='MESH'}
for n in visibility:bpy.data.objects[n].hide_viewport=True
for o in sc.objects:
    for m in o.modifiers:
        if m.type=='COLLISION':m.show_viewport=False;m.show_render=False
sc.frame_set(25);guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
names=list(guard); samples={n:[] for n in names};previous={}
for t in np.arange(23,147.001,.25):
    sc.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update()
    for b in rig.pose.bones:
        l,q,s=b.matrix_basis.decompose();q.make_compatible(previous.get(b.name,q));previous[b.name]=q.copy()
        samples[b.name].append(list(l)+list(q)+list(s))
print('SOURCE_POSES_SAMPLED',flush=True)
# A short symmetric filter operates on the complete native pose, before fresh cloth.
# Sign-compatible quaternion channels are normalized again at evaluation.
offset=np.arange(-8,9);weights=np.exp(-.5*(offset*.25/.55)**2);weights/=weights.sum()
data={}
for n,rows in samples.items():
    a=np.array(rows);data[n]=np.stack([np.convolve(np.pad(a[:,j],8,mode='edge'),weights,mode='valid') for j in range(10)],axis=1)
# Monotone cubic Hermite time map: continuous phase rate, restrained loading,
# fast late delivery, then whole-body braking and complete recovery.
x=np.array([25,33,45,55,61,65,69,73,75,78,85,95,105,113,121,145],float)
y=np.array([25,33,46,56,61,62,65,73,77,82,85,94,106,113,121,145],float)
h=np.diff(x);d=np.diff(y)/h;m=np.zeros(len(x));m[0]=d[0];m[-1]=d[-1]
for i in range(1,len(x)-1):
    w1=2*h[i]+h[i-1];w2=h[i]+2*h[i-1];m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
def phase(t):
    if t<=25:return 25.
    if t>=121:return 121.
    i=min(len(x)-2,int(np.searchsorted(x,t)-1));u=(t-x[i])/h[i]
    return (2*u**3-3*u*u+1)*y[i]+(u**3-2*u*u+u)*h[i]*m[i]+(-2*u**3+3*u*u)*y[i+1]+(u**3-u*u)*h[i]*m[i+1]
def pose(t):
    if t<=25 or t>=121:return {n:a.copy() for n,a in guard.items()}
    z=(phase(t)-23)*4;i=int(z);u=z-i;p={}
    for n in names:
        if n in r['original_finger_pose']:p[n]=Matrix(r['original_finger_pose'][n]);continue
        a=data[n];p0,p1,p2,p3=a[i-1],a[i],a[i+1],a[i+2]
        row=.5*((2*p1)+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u**3)
        q=Quaternion(row[3:7]);q.normalize();p[n]=Matrix.LocRotScale(Vector(row[:3]),q,Vector(row[7:]))
    # Preserve exact guard at the edges of the action without an entry snap.
    edge=min((t-25)/4,(121-t)/4,1);edge=max(0,edge);w=edge**3*(10-15*edge+6*edge*edge)
    if w<1:
        for n in names:
            l,q,s=guard[n].decompose();ll,qq,ss=p[n].decompose();qq.make_compatible(q)
            p[n]=Matrix.LocRotScale(l.lerp(ll,w),q.slerp(qq,w),s.lerp(ss,w))
    return p
rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_Horizontal_Power_R2')
props={bpy.data.objects[n]:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']}
for o in props:o.animation_data_clear()
previous={};propprev={}
for t in np.arange(1,145.001,.25):
    for n,a in pose(float(t)).items():rig.pose.bones[n].matrix_basis=a
    for b in rig.pose.bones:
        q=b.rotation_quaternion.copy();q.make_compatible(previous.get(b.name,q));b.rotation_quaternion=q;previous[b.name]=q.copy()
        for path in ('location','rotation_quaternion','scale'):b.keyframe_insert(path,frame=float(t))
    bpy.context.view_layer.update()
    for o,n in props.items():
        a=turn.matrix_world.inverted()@rig.matrix_world@rig.pose.bones[n].matrix@Matrix(r['mounts'][o.name]);l,q,s=a.decompose();q.make_compatible(propprev.get(o.name,q));propprev[o.name]=q.copy()
        o.location=l;o.rotation_quaternion=q;o.scale=s
        for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=float(t))
    if t%10==0:print('BODY_BAKE',t,flush=True)
for o in [rig]+list(props):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_start=25;sc.frame_end=145;sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0
for n,v in visibility.items():bpy.data.objects[n].hide_viewport=v
candidate=OUT/'Varangian_Sword_Horizontal_Power_R2_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for key in ('body_candidate','body_candidate_sha256'):r.pop(key,None)
for key in ('delivery_distance_law','followthrough_decay_k'):
    if key in r:r['source_r1_'+key]=r.pop(key)
r.update(state='PROPOSED_BODY_ONLY',author_review='pending',candidate=candidate.name,candidate_sha256=sha(candidate),source_horizontal_r1=SOURCE.relative_to(ROOT).as_posix(),source_horizontal_r1_sha256=sha(SOURCE),action=rig.animation_data.action.name,allowed_changes='Coupled whole-pose smoothing and timing; rigid prop reconstruction from original fitted mounts; fresh cloth. Appearance, fingers, guard and approved overhead protected.',pose_smoothing_sigma_native_frames=.55,time_map_knots=[list(x),list(y)],body_bake_step=.25,preview_fps=30)
(OUT/'manifest.json').write_text(json.dumps(r,indent=2))
print('SMOOTH_BODY_READY',r['candidate_sha256'],flush=True)
