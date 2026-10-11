"""Upper-back crossings: isolate nod versus torso drive at actual red phases."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_weighted_shield_idle_r4';r=json.loads((O/'build_receipt_a.json').read_text());S=R/r['source'];C=O/r['candidate'];sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);base={b.name:b.matrix_basis.copy() for b in bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones};bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cloak=bpy.data.objects['Walk R2 cloak | Shoulder wrap'];torso=bpy.data.objects['Varangian_Armour_Torso'];rows=[]
def sf(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];weights=[{o.vertex_groups[g.group].name:g.weight for g in p.groups} for p in m.vertices];e.to_mesh_clear();return v,t,weights
def pairs():
 cv,ct,cw=sf(cloak);tv,tt,tw=sf(torso);p=BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(BVHTree.FromPolygons(tv,tt,all_triangles=True));return {'pairs':len(p),'actual_crossed_armor_weights':[[tw[j] for j in tt[k]] for i,k in p[:8]]}
def smooth(f,ks):
 for (a,x),(b,y) in zip(ks,ks[1:]):
  if a<=f<=b:t=(f-a)/(b-a);return x+(y-x)*t*t*(3-2*t)
 return 0
def rot(n,axis,deg):
 p=rig.pose.bones[n];bpy.context.view_layer.update();p.rotation_quaternion=p.rotation_quaternion@Quaternion(p.matrix.to_3x3().inverted()@Vector(axis),math.radians(deg))
for f in [14.5,18,24,28,36,44]:
 sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();red=pairs();g=smooth(f,[(0,0),(10,0),(22,1),(40,1),(58,0),(96,0)]);original={n:rig.pose.bones[n].matrix_basis.copy() for n in ['neck_01','Head']};rot('Head',(1,0,0),-5*g);bpy.context.view_layer.update();no_nod=pairs()
 for n,m in original.items():rig.pose.bones[n].matrix_basis=m
 for n in ['neck_01','Head']:rig.pose.bones[n].matrix_basis=base[n]
 bpy.context.view_layer.update();fixed_neck=pairs();rows.append({'frame':f,'A_red':red,'remove_only_authored_nod':no_nod,'restore_neck_and_head_source':fixed_neck});print('NECK_CONTACT_TRIAL',f,red['pairs'],no_nod['pairs'],fixed_neck['pairs'],flush=True)
(O/'head_diagnostic_a.json').write_text(json.dumps({'candidate_sha256':sha(C),'rows':rows,'hypothesis':'Crossing lies at rear neckline; torso-only trial leaves it unchanged. Isolate head nod and actual crossed armor weights. No candidate/source saved.'},indent=2)+'\n')
