"""Bake fresh physical orientations on the preserved original65-bone rig."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r5';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((OUT/'body_physics.json').read_text(encoding='utf-8'));source=Path(d['source']);assert sha(source)==d['source_sha256']
path=json.loads((OUT/'controlled_body_path.json').read_text(encoding='utf-8'));assert path['raw_body_physics_sha256']==sha(OUT/'body_physics.json');assert path['r4_rest_path_sha256']==sha(ROOT/'art/varangian/review/sword_disease_r4/body_physics.json');d['rows']=path['rows']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.animation_data_clear();turn.rotation_euler.z=0;sc.frame_set(25);bpy.context.view_layer.update();rig.animation_data_clear()
order=sorted(rig.pose.bones,key=lambda b:len(b.parent_recursive));basis={b.name:b.matrix_basis.copy() for b in order};fingers=[n for n in basis if n.startswith(('index','middle','pinky','ring','thumb'))];assert len(fingers)==40
for o in sc.objects:
    if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
actual=[bpy.data.objects[n] for n in ('Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Coif')]
keys={};prev={};fit=[];floor=[];inv=rig.matrix_world.inverted()
def minimum_z(obj):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();assert len(mesh.vertices)>0,obj.name
    co=np.empty(len(mesh.vertices)*3);mesh.vertices.foreach_get('co',co);world=np.array(e.matrix_world);z=co.reshape(-1,3)@world[2,:3]+world[2,3];low=float(z.min());e.to_mesh_clear();return low
def put(path,val,t):
    for i,v in enumerate(val):keys.setdefault((path,i),[]).extend([float(t),float(v)])
def sample(t,n):
    t=min(t,132);a=Matrix(d['rows'][int(t)]['matrices'][n]);b=Matrix(d['rows'][min(132,int(t)+1)]['matrices'][n]);la,qa,sa=a.decompose();lb,qb,sb=b.decompose();return inv@Matrix.LocRotScale(la.lerp(lb,t%1),qa.slerp(qb,t%1),sa.lerp(sb,t%1))
for i in range(325):
    t=i/2;computed={}
    for b in order:
        parent=b.parent;kw={'parent_matrix':computed[parent.name],'parent_matrix_local':parent.bone.matrix_local} if parent else {}
        if b.name in fingers or b.name not in d['rows'][0]['matrices']:b.matrix_basis=basis[b.name]
        else:
            local=b.bone.convert_local_to_pose(sample(t,b.name),b.bone.matrix_local,invert=True,**kw);loc,q,s=local.decompose();b.rotation_quaternion=q;b.scale=(1,1,1);b.location=loc if b.name=='pelvis' else basis[b.name].translation
        computed[b.name]=b.bone.convert_local_to_pose(b.matrix_basis,b.bone.matrix_local,**kw)
    bpy.context.view_layer.update()
    errors={n:(rig.pose.bones[n].matrix.translation-sample(t,n).translation).length for n in d['rows'][0]['matrices'] if n not in ('shield','sword')}
    low=min(minimum_z(o) for o in actual)
    if t==0:
        old=min(float(ac.world_mesh(o)[0][:,2].min()) for o in actual);assert abs(old-low)<1e-9,('Floor optimization changed geometry',old,low)
    lift=max(0,-.003-low);rig.pose.bones['root'].location+=rig.data.bones['root'].matrix_local.to_3x3().inverted()@Vector((0,0,lift));bpy.context.view_layer.update()
    floor.append({'frame':t,'lift':lift,'min_z':low});fit.append({'frame':t,'physical_position_fit_error':errors,'floor_lift_m':lift})
    for b in order:
        q=b.rotation_quaternion.copy();q.make_compatible(prev.get(b.name,q));prev[b.name]=q.copy()
        put(f'pose.bones["{b.name}"].rotation_quaternion',q,t);put(f'pose.bones["{b.name}"].location',b.location,t);put(f'pose.bones["{b.name}"].scale',b.scale,t)
    if t%30==0:print('PHYSICAL_BAKE',t,lift,max(errors.values()),flush=True)
action=ac.write_keys('Varangian Sword Disease R5 physical collapse',rig,keys);action.use_fake_user=True;ac.play(rig,action)
sc.frame_start=0;sc.frame_end=162;sc.render.fps=30;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Disease_R5_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
r=dict(state='PROPOSED',source_body_r7=source.relative_to(ROOT).as_posix(),source_body_r7_sha256=d['source_sha256'],candidate=candidate.name,candidate_sha256=sha(candidate),body_candidate=candidate.name,body_candidate_sha256=sha(candidate),frames=[0,162],body_active_frames=[0,132],fps=30,action=action.name,original_finger_pose={n:[list(v) for v in basis[n]] for n in fingers},floor_alignment=floor,method='Fresh native Bullet from exact sword guard, release2; physical orientations fitted onto original native lengths, explicit actual-surface vertical fit. No hit-reaction blend.',body_physics_sha256=sha(OUT/'body_physics.json'),limitations=d['limits'])
r.update(force_pulse=d['force_pulse'],controlled_body_path_sha256=sha(OUT/'controlled_body_path.json'),guided_finish=path['method'],method='Actual native force pulse2..6, artist-guided body finish18..48, fitted to original native lengths with actual-surface vertical fit; passive shield has no solver feedback.')
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));(OUT/'trajectory_fit.json').write_text(json.dumps(fit,indent=2));print('BODY_SAVED',r['candidate_sha256'],flush=True)
