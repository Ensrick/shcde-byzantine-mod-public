"""Fit the shield arm from the current safe guard using bounded shoulder rotations."""
import bpy,json,sys,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion,Euler
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r1';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
r=json.loads((OUT/'manifest.json').read_text());source=OUT/'Varangian_Sword_Disease_R1_body.blend';bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];mount=Matrix(r['mounts'][shield.name]);sc.frame_set(0);bpy.context.view_layer.update()
guard={n:rig.pose.bones[n].matrix_basis.copy() for n in ('upperarm_l','lowerarm_l','hand_l')};verts=np.array([(*v.co,1) for v in shield.data.vertices]);shield.data.calc_loop_triangles();tri=[tuple(t.vertices) for t in shield.data.loop_triangles];assert len(verts)>0 and tri
phases=[0,12,18,24,30,32,34]+list(range(36,51))+[54,60,66,72,78,90,102,132,162];solutions=[];last=(0,0,0)
def desired(angles):
    b=rig.pose.bones['upperarm_l'];loc,q,scale=guard[b.name].decompose();qb=q@Euler([math.radians(a) for a in angles],'XYZ').to_quaternion();basis=Matrix.LocRotScale(loc,qb,scale)
    m=b.bone.convert_local_to_pose(basis,b.bone.matrix_local,parent_matrix=b.parent.matrix,parent_matrix_local=b.parent.bone.matrix_local)
    low=rig.pose.bones['lowerarm_l'];lm=low.bone.convert_local_to_pose(guard[low.name],low.bone.matrix_local,parent_matrix=m,parent_matrix_local=b.bone.matrix_local)
    mat=rig.matrix_world@lm@mount;points=(np.array(mat)@verts.T).T[:,:3];return basis,points
for t in phases:
    sc.frame_set(t);bpy.context.view_layer.update();bv=[];bt=[]
    for n in ('Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Helmet_Gold','Varangian_Helmet_Steel','Varangian_Helmet_Silver'):
        o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];tr=[tuple(p.vertices) for p in m.loop_triangles]
        if n=='Varangian_Armour_BG':
            ids={g.index for g in o.vertex_groups if g.name.startswith(('thigh_','calf_','foot_','ball_'))};sel={p.index for p in o.data.vertices if sum(w.weight for w in p.groups if w.group in ids)>.5};tr=[p for p in tr if any(i in sel for i in p)]
        assert v and tr;n0=len(bv);bv+=v;bt +=[tuple(n0+i for i in p) for p in tr];e.to_mesh_clear()
    tree=BVHTree.FromPolygons(bv,bt,all_triangles=True);best=None
    if 'anticipate' in sys.argv:
        u=min(1,max(0,(t-24)/16));u=u*u*(3-2*u);candidates=[(-60*u,0,30*u)]
    else:candidates=[last,(0,0,0)]+[(a,b,c) for a in range(-90,91,15) for b in (-45,-30,-15,0,15,30,45) for c in range(-90,91,15)]
    for angles in candidates:
        if math.sqrt(sum(x*x for x in angles))>115:continue
        basis,points=desired(angles);minimum=float(points[:,2].min())
        if minimum<-.004:continue
        st=BVHTree.FromPolygons([Vector(p) for p in points],tri,all_triangles=True)
        if st.overlap(tree):continue
        cost=sum((a-b)**2 for a,b in zip(angles,last))+.20*sum(a*a for a in angles)+(max(0,minimum-.02)*100)**2*(4 if t>=48 else 0)
        if best is None or cost<best[0]:best=(cost,angles,minimum)
        if angles==last and (t<48 or minimum<.03):break
    assert best is not None,('No safe native shield carry configuration',t)
    last=best[1];solutions.append({'frame':t,'angles_deg':list(last),'shield_min_z':best[2]});print('SHIELD_SAFE_PHASE',t,last,best[2],flush=True)
poses=[]
for i in range(325):
    t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
rig.animation_data_clear();props={n:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']};keys={};pk={n:{} for n in props};prev={};pv={}
for n in props:bpy.data.objects[n].animation_data_clear()
def put(dst,path,vals,t):
    for i,v in enumerate(vals):dst.setdefault((path,i),[]).extend([t,float(v)])
for i,p in enumerate(poses):
    t=i/2
    for n,m in p.items():rig.pose.bones[n].matrix_basis=m
    hi=next((j for j,s in enumerate(solutions) if s['frame']>=t),len(solutions)-1);lo=max(0,hi-1);a,b=solutions[lo],solutions[hi];u=0 if hi==lo else (t-a['frame'])/(b['frame']-a['frame']);u=u*u*(3-2*u);angles=[x+(y-x)*u for x,y in zip(a['angles_deg'],b['angles_deg'])]
    loc,q,s=guard['upperarm_l'].decompose();rig.pose.bones['upperarm_l'].matrix_basis=Matrix.LocRotScale(loc,q@Euler([math.radians(v) for v in angles],'XYZ').to_quaternion(),s)
    for n in ('lowerarm_l','hand_l'):rig.pose.bones[n].matrix_basis=guard[n]
    bpy.context.view_layer.update()
    for bone in rig.pose.bones:
        q=bone.rotation_quaternion.copy();q.make_compatible(prev.get(bone.name,q));prev[bone.name]=q.copy()
        for path,val in [('location',bone.location),('rotation_quaternion',q),('scale',bone.scale)]:put(keys,f'pose.bones["{bone.name}"].{path}',val,t)
    for n,bone in props.items():
        o=bpy.data.objects[n];o.matrix_world=rig.matrix_world@rig.pose.bones[bone].matrix@Matrix(r['mounts'][n]);q=o.rotation_quaternion.copy();q.make_compatible(pv.get(n,q));pv[n]=q.copy()
        for path,val in [('location',o.location),('rotation_quaternion',q),('scale',o.scale)]:put(pk[n],path,val,t)
ac.write_keys('Varangian Sword Disease R1 shield guard fit',rig,keys)
for n in props:ac.write_keys('Disease guard fitted '+n,bpy.data.objects[n],pk[n])
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=OUT/'Varangian_Sword_Disease_R1_guard_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
r.update(candidate=out.name,candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),body_candidate=out.name,body_candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),shield_arm_adaptation='Original R7 guard elbow/wrist and grasp, bounded shoulder rotations fitted to actual shield/torso/head/legs/ground at recorded phases. Smooth phase interpolation requires full saved audit; original Bullet body replay retained elsewhere.')
(OUT/'shield_guard_fit.json').write_text(json.dumps(solutions,indent=2));(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('GUARD_ARM_READY',r['candidate_sha256'],flush=True)
