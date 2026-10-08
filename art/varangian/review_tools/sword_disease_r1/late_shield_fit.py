"""Finish the safe shoulder rest earlier, avoiding the late 79-85 ground dip."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Euler
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r1';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
r=json.loads((OUT/'manifest.json').read_text());source=OUT/r['candidate'];assert hashlib.sha256(source.read_bytes()).hexdigest()==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc.frame_set(0);bpy.context.view_layer.update();guard=rig.pose.bones['upperarm_l'].matrix_basis.copy();poses=[]
for i in range(325):
    t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
rig.animation_data_clear();shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];shield.animation_data_clear();keys={};sk={};prev={};ps=None;limits=[]
def put(dst,path,vals,t):
    for j,v in enumerate(vals):dst.setdefault((path,j),[]).extend([t,float(v)])
def bounds(o):
    pts=ac.world_mesh(o)[0];assert len(pts)>0
    return [(float(pts[:,i].min()),float(pts[:,i].max())) for i in range(3)]
for i,p in enumerate(poses):
    t=i/2
    for n,m in p.items():rig.pose.bones[n].matrix_basis=m
    if 72<=t<=90:
        u=min(1,(t-72)/6);u=u*u*(3-2*u);loc,q,s=guard.decompose();angles=(-30*u,-30*(1-u),45);rig.pose.bones['upperarm_l'].matrix_basis=Matrix.LocRotScale(loc,q@Euler([math.radians(v) for v in angles],'XYZ').to_quaternion(),s)
    bpy.context.view_layer.update();shield.matrix_world=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@Matrix(r['mounts'][shield.name]);q=shield.rotation_quaternion.copy();q.make_compatible(ps or q);ps=q.copy()
    for path,val in [('location',shield.location),('rotation_quaternion',q),('scale',shield.scale)]:put(sk,path,val,t)
    for b in rig.pose.bones:
        q=b.rotation_quaternion.copy();q.make_compatible(prev.get(b.name,q));prev[b.name]=q.copy()
        for path,val in [('location',b.location),('rotation_quaternion',q),('scale',b.scale)]:put(keys,f'pose.bones["{b.name}"].{path}',val,t)
    if t>=72 and t%1==0:
        a,b=bounds(shield),bounds(bpy.data.objects['Varangian_Core_sword_shield_Weapon']);gap=max(max(x[0]-y[1],y[0]-x[1]) for x,y in zip(a,b));assert gap>.05,('Late shield affects sword path',t,gap);limits.append({'frame':t,'sword_shield_AABB_separation_m':gap,'shield_min_z':a[2][0]})
ac.write_keys('Varangian Sword Disease R1 corrected shield rest',rig,keys);ac.write_keys('Disease R1 corrected shield mount',shield,sk)
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=OUT/'Varangian_Sword_Disease_R1_corrected.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
r.update(candidate=out.name,candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),body_candidate=out.name,body_candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),action=rig.animation_data.action.name,late_shield_correction='Reach the safe final shoulder angle by78 instead of90; sword dynamics retained, late actual shield/sword bounds disjoint. Full saved ground/contact audit required.')
(OUT/'late_shield_fit.json').write_text(json.dumps(limits,indent=2));(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('LATE_SHIELD_READY',r['candidate_sha256'],flush=True)
