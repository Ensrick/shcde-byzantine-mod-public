"""FAILED TRIAL, retained for reproduction only; use shield_guard_fit.py for the candidate.
Two-link adaptation preserved lengths but failed actual shield/body contacts.
"""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r1';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
r=json.loads((OUT/'manifest.json').read_text());source=OUT/r['candidate'];assert hashlib.sha256(source.read_bytes()).hexdigest()==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
poses=[]
for i in range(325):
    t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
rig.animation_data_clear();props={n:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']}
for n in props:bpy.data.objects[n].animation_data_clear()
keys={};prop_keys={n:{} for n in props};previous={};p_previous={};observations=[]
def put(dst,path,val,t):
    for i,v in enumerate(val):dst.setdefault((path,i),[]).extend([float(t),float(v)])
def rot(b,q):
    p=b.head.copy();b.matrix=Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@b.matrix;bpy.context.view_layer.update()
def aim(b,p):rot(b,(b.tail-b.head).normalized().rotation_difference((p-b.head).normalized()))
axis=min(range(3),key=lambda i:max(v.co[i] for v in shield.data.vertices)-min(v.co[i] for v in shield.data.vertices));normal_local=Vector([1 if i==axis else 0 for i in range(3)])
for i,pose in enumerate(poses):
    t=i/2
    for n,m in pose.items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update();a,b,c=[rig.pose.bones[n] for n in ('upperarm_l','lowerarm_l','hand_l')];shoulder,elbow,hand=a.head.copy(),b.head.copy(),c.head.copy();l1=(elbow-shoulder).length;l2=(hand-elbow).length;world=rig.matrix_world;sw=world@shoulder;span=(world.to_3x3()@(elbow-shoulder)).length+(world.to_3x3()@(hand-elbow)).length
    goal=Vector((sw.x+.72*span,sw.y+.12*span,max(.23,sw.z-.30*span)))
    target=world.inverted()@goal;line=target-shoulder
    if line.length>.94*(l1+l2):target=shoulder+line.normalized()*.94*(l1+l2)
    weight=min(1,t/18);weight=weight*weight*(3-2*weight);target=hand.lerp(target,weight);line=(target-shoulder).normalized();distance=(target-shoulder).length
    assert abs(l1-l2)+1e-5<distance<l1+l2-1e-5
    pole=(elbow-shoulder)-line*(elbow-shoulder).dot(line)
    if pole.length<.001:pole=Vector((0,-1,.2))-line*Vector((0,-1,.2)).dot(line)
    along=(l1*l1+distance*distance-l2*l2)/(2*distance);height=math.sqrt(max(0,l1*l1-along*along));knee=shoulder+along*line+height*pole.normalized();aim(a,knee)
    # Align the elbow bend plane by shoulder axial rotation, then flex the elbow in that plane.
    upper=(b.head-a.head).normalized();old=(c.head-b.head)-upper*(c.head-b.head).dot(upper);desired=(target-b.head)-upper*(target-b.head).dot(upper)
    if old.length>.001 and desired.length>.001:rot(a,Quaternion(upper,math.atan2(upper.dot(old.cross(desired)),old.dot(desired))))
    aim(b,target);end_error=(c.head-target).length;assert end_error<1e-4
    # As he reaches the ground, turn the board toward a horizontal rest by forearm axial rotation.
    m=rig.matrix_world@b.matrix@Matrix(r['mounts'][shield.name]);n=m.to_3x3()@normal_local;n.normalize();fore=rig.matrix_world.to_3x3()@(c.head-b.head);fore.normalize();up=Vector((0,0,1));up-=fore*up.dot(fore);np=n-fore*n.dot(fore)
    twist=0
    if up.length>.001 and np.length>.001:
        if np.dot(up)<0:up=-up
        twist=math.atan2(fore.dot(np.cross(up)),np.dot(up));twist=max(-math.pi/2,min(math.pi/2,twist));w=min(1,max(0,(t-18)/18));w=w*w*(3-2*w);twist*=w
        rot(b,Quaternion((c.head-b.head).normalized(),twist))
    for n in r['original_finger_pose']:rig.pose.bones[n].matrix_basis=Matrix(r['original_finger_pose'][n])
    bpy.context.view_layer.update()
    for bone in rig.pose.bones:
        q=bone.rotation_quaternion.copy();q.make_compatible(previous.get(bone.name,q));previous[bone.name]=q.copy();put(keys,f'pose.bones["{bone.name}"].rotation_quaternion',q,t);put(keys,f'pose.bones["{bone.name}"].location',bone.location,t);put(keys,f'pose.bones["{bone.name}"].scale',bone.scale,t)
    for n,bone in props.items():
        o=bpy.data.objects[n];o.matrix_world=rig.matrix_world@rig.pose.bones[bone].matrix@Matrix(r['mounts'][n]);q=o.rotation_quaternion.copy();q.make_compatible(p_previous.get(n,q));p_previous[n]=q.copy()
        for path,val in [('location',o.location),('rotation_quaternion',q),('scale',o.scale)]:put(prop_keys[n],path,val,t)
    observations.append({'frame':t,'wrist_target_error_m':end_error,'forearm_twist_deg':math.degrees(twist),'elbow_flex_deg':math.degrees((b.head-a.head).angle(c.head-b.head))})
ac.write_keys('Varangian_Sword_Disease_R1_ShieldAdapted',rig,keys)
for n in props:ac.write_keys('Disease R1 shield fitted '+n,bpy.data.objects[n],prop_keys[n])
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=OUT/'Varangian_Sword_Disease_R1_adapted_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
r.update(candidate=out.name,candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),body_candidate=out.name,body_candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),shield_arm_adaptation='Native two-link IK wrist toward free shield side; shoulder aligns elbow bend plane, forearm axial twist capped90degrees to align board for ground rest. Body physics replay unchanged elsewhere; not fresh full equipped dynamics.')
(OUT/'shield_arm_fit.json').write_text(json.dumps(observations,indent=2));(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('SHIELD_ARM_ADAPTED',r['candidate_sha256'],flush=True)
