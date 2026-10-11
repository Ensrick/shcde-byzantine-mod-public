"""A red actual cloak/armor pairs; source-coupled chest trial without geometry edits."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_weighted_shield_idle_r4';H=Path(__file__).resolve().parent;sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads((O/'build_receipt_a.json').read_text());S=R/r['source'];C=O/r['candidate'];assert sha(C)==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};donor=json.loads((R/'art/varangian/review/danish_relaxed_idle_r1/donor_samples.json').read_text());start=donor['rows'][0]['pose'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cloak=bpy.data.objects['Walk R2 cloak | Shoulder wrap'];torso=bpy.data.objects['Varangian_Armour_Torso'];sc.frame_set(0);bpy.context.view_layer.update();mount=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()@cloak.matrix_world;rows=[]
def sf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear();return v,t
def pairs():
 cv,ct=sf(cloak);tv,tt=sf(torso);p=BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(BVHTree.FromPolygons(tv,tt,all_triangles=True));return {'pairs':len(p),'cloth_tri_centers':[list(sum((cv[j] for j in ct[i]),Vector())/3) for i,k in p[:12]],'torso_tri_centers':[list(sum((tv[j] for j in tt[k]),Vector())/3) for i,k in p[:12]]}
def smooth(f,ks):
 for (a,x),(b,y) in zip(ks,ks[1:]):
  if a<=f<=b:t=(f-a)/(b-a);return x+(y-x)*t*t*(3-2*t)
 return 0
def body(f):
 t=f*75/96
 for a,b in zip(donor['rows'],donor['rows'][1:]):
  if a['frame']<=t<=b['frame']:
   q=Quaternion(a['pose']['spine_01']['q']).slerp(Quaternion(b['pose']['spine_01']['q']),(t-a['frame'])/(b['frame']-a['frame']));return Quaternion().slerp(Quaternion(start['spine_01']['q']).inverted()@q,.65)
 return Quaternion()
def rot(n,axis,deg):
 p=rig.pose.bones[n];bpy.context.view_layer.update();p.rotation_quaternion=p.rotation_quaternion@Quaternion(p.matrix.to_3x3().inverted()@Vector(axis),math.radians(deg))
for f in [0,14.5,18,24,28,36,44,60,66,78,96]:
 sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();red=pairs();support=smooth(f,[(0,0),(8,0),(15,.20),(26,1),(42,.9),(60,.35),(78,0),(96,0)])
 for n in ['spine_01','spine_02','spine_03']:rig.pose.bones[n].matrix_basis=base[n]
 rig.pose.bones['spine_01'].rotation_quaternion=rig.pose.bones['spine_01'].rotation_quaternion@body(f);rot('spine_01',(0,1,0),2.3*support);rot('spine_01',(0,0,1),1.5*support);bpy.context.view_layer.update();cloak.matrix_world=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@mount;bpy.context.view_layer.update();trial=pairs();rows.append({'frame':f,'A_red':red,'coupled_chest_trial':trial});print('BODY_CONTACT_TRIAL',f,red['pairs'],trial['pairs'],flush=True)
(O/'body_diagnostic_a.json').write_text(json.dumps({'candidate_sha256':sha(C),'rows':rows,'no_saved_candidate_edits':True,'hypothesis':'Multiple spine deltas change armored surface relative to rigid chest cloak. Move upper chest as one source-contiguous chain driven at spine01; native shapes/weights/mounts unchanged. Trial cannot substitute for complete B contact check.'},indent=2)+'\n')
