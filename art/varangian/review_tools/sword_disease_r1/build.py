"""Replay the approved forward ragdoll body on the unchanged 65-bone sword rig."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r1'
sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((OUT/'donor_motion.json').read_text());source=Path(d['source']);assert sha(source)==d['source_sha256'];assert sha(Path(d['donor']))==d['donor_sha256']
assert all(c['rest_delta']<1e-5 for c in d['changes'])
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;turn.animation_data_clear();sc.frame_set(25);bpy.context.view_layer.update()
order=sorted(rig.pose.bones,key=lambda b:len(b.parent_recursive));start={b.name:b.matrix.copy() for b in order};basis={b.name:b.matrix_basis.copy() for b in order};fingers=[n for n in basis if n.startswith(('index','middle','pinky','ring','thumb'))];assert len(fingers)==40
rig.animation_data_clear();keys={};previous={};floor=[];fit=[]
for o in sc.objects:
    if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
visible=[bpy.data.objects[n] for n in ('Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Coif')]
assert all(len(ac.world_mesh(o)[0])>0 for o in visible),'Empty actual body surface'
def put(dst,path,val,t):
    for i,v in enumerate(val):dst.setdefault((path,i),[]).extend([float(t),float(v)])
def mix(a,b,u):
    la,qa,sa=a.decompose();lb,qb,sb=b.decompose();return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
for row in d['rows']:
    t=row['frame'];u=min(1,t/18);u=u*u*(3-2*u)
    computed={};translations={}
    for b in order:
        parent=b.parent
        kw={'parent_matrix':computed[parent.name],'parent_matrix_local':parent.bone.matrix_local} if parent else {}
        if b.name in fingers:b.matrix_basis=basis[b.name]
        else:
            desired=mix(start[b.name],Matrix(row['matrices'][b.name]),u)
            local=b.bone.convert_local_to_pose(desired,b.bone.matrix_local,invert=True,**kw)
            loc,q,scale=local.decompose();translations[b.name]=list(loc);b.rotation_quaternion=q;b.scale=(1,1,1);b.location=loc if b.name in ('root','pelvis') else basis[b.name].translation
        computed[b.name]=b.bone.convert_local_to_pose(b.matrix_basis,b.bone.matrix_local,**kw)
    bpy.context.view_layer.update()
    native_error=max((b.matrix.translation-Vector(row['matrices'][b.name][i][3] for i in range(3))).length for b in order if b.name not in fingers) if t>=18 else 0
    low=min(float(ac.world_mesh(o)[0][:,2].min()) for o in visible);lift=max(0,-.003-low)
    rig.pose.bones['root'].location+=rig.data.bones['root'].matrix_local.to_3x3().inverted()@Vector((0,0,lift));bpy.context.view_layer.update();floor.append({'frame':t,'lift':lift,'min_z':low})
    error=max((b.matrix.translation-Vector(row['matrices'][b.name][i][3] for i in range(3))).length for b in order if b.name not in fingers) if t>=18 else 0
    fit.append({'frame':t,'max_original_joint_position_error_m':error,'native_joint_error_before_floor_m':native_error,'floor_lift_m':lift,'required_local_translations':translations if t in (18,30,60,132) else {}})
    for b in order:
        q=b.rotation_quaternion.copy();q.make_compatible(previous.get(b.name,q));previous[b.name]=q.copy()
        put(keys,f'pose.bones["{b.name}"].rotation_quaternion',q,t);put(keys,f'pose.bones["{b.name}"].location',b.location,t);put(keys,f'pose.bones["{b.name}"].scale',b.scale,t)
    if t%30==0:print('BODY',t,lift,error,flush=True)
action=ac.write_keys('Varangian_Sword_Disease_R1',rig,keys);ac.play(rig,action);action.use_fake_user=True
(OUT/'trajectory_fit.json').write_text(json.dumps(fit,indent=2))
assert max(x['native_joint_error_before_floor_m'] for x in fit)<1e-4,('Native ragdoll trajectory mismatch',max(x['native_joint_error_before_floor_m'] for x in fit))
sc.frame_start=0;sc.frame_end=162;sc.render.fps=30;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Disease_R1_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
r=dict(state='PROPOSED',source_body_r7=source.relative_to(ROOT).as_posix(),source_body_r7_sha256=d['source_sha256'],ragdoll_checkpoint=d['donor'],ragdoll_checkpoint_sha256=d['donor_sha256'],candidate=candidate.name,candidate_sha256=sha(candidate),body_candidate=candidate.name,body_candidate_sha256=sha(candidate),frames=[0,162],body_active_frames=[0,132],fps=30,action=action.name,original_finger_pose={n:[list(v) for v in basis[n]] for n in fingers},floor_alignment=floor,fit_errors=fit,method='Existing approved Bullet body trajectory replayed by original evaluated bone orientations on the unchanged sword rig; guard transition eased through frame18. Original rests, lengths, fingers and fittings retained. Not a fresh equipped body simulation.',limitations=['Shield was on back in body physics checkpoint; actual forearm shield contacts require separate current-loadout audit.','Original closed finger grasp is retained even after weapon release.','No clinical joint calibration; unchanged original lengths and approved source motion do not guarantee contact safety.','Fresh sword Bullet release and cloak solve still required.'])
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('BODY_SAVED',r['candidate_sha256'],flush=True)
