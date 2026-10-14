"""Bounded candidate-only garment clearance key; no limb/hand/approved edits."""
import bpy,json,sys,hashlib,shutil,math
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/tools')];import geometry,anim_cookbook as ac
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt_m.json').read_text());C=O/b['candidate'];assert sha(C)==b['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ob=bpy.data.objects['Varangian_Armour_Torso'];turn=bpy.data.objects['Shared_Humanoid_Height'];assert not any(m.type=='MASK' for m in ob.modifiers);assert not any(m.type=='ARMATURE' and m.use_deform_preserve_volume for m in ob.modifiers);base=ob.data.shape_keys.key_blocks[0];key=ob.data.shape_keys.key_blocks[b['new_shape_key']];initial=json.loads((O/b['fitting_report']).read_text());deltas={int(i):Vector(v) for i,v in initial['local_delta'].items()};key.value=1.;records=[];modelw={}
for v in ob.data.vertices:
 groups=[(ob.vertex_groups[g.group].name,g.weight) for g in v.groups if ob.vertex_groups[g.group].name in rig.data.bones and rig.data.bones[ob.vertex_groups[g.group].name].use_deform];total=sum(w for n,w in groups);modelw[v.index]=[(n,w/total) for n,w in groups]
def crossings():
 v,t,w=geometry.surface(ob.name);body=[q for q in t if max(geometry.deform_armweight(w[i],'r')+geometry.deform_armweight(w[i],'l') for i in q)<=.01];e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;ids={i for i,a in enumerate(w) if a.get('upperarm_r',0)+a.get('lowerarm_r',0)>.02 and (v[i]-e).length<.15};tris=[q for q in t if all(geometry.armweight(w[i],'r')>.02 for i in q) and any(i in ids for i in q)];pairs=BVHTree.FromPolygons(v,tris,all_triangles=True).overlap(BVHTree.FromPolygons(v,body,all_triangles=True));return pairs,tris,v,body
for iteration in range(40):
 count=0
 for f in [34,33,32,31,35,30.5,31.5,32.5,33.5,34.5,35.5]:
  sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;bpy.context.view_layer.update();pairs,tris,world,body=crossings();count+=len(pairs)
  if not pairs:continue
  ids=sorted({i for a,z in pairs for i in tris[a]});out=(rig.matrix_world.to_3x3()@(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head)).normalized();directions={i:Vector() for i in ids}
  for a,z in pairs:
   q=body[z];normal=(world[q[1]]-world[q[0]]).cross(world[q[2]]-world[q[0]]).normalized()
   if normal.dot(out)<0:normal=-normal
   for i in tris[a]:directions[i]+=normal
  for i in ids:
   m=Matrix(np.sum([w*np.array(rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n,w in modelw[i]],axis=0).tolist());native=rig.matrix_world@m@rig.matrix_world.inverted()@ob.matrix_world;delta=native.to_3x3().inverted()@(directions[i].normalized()*.0005);deltas[i]=deltas.get(i,Vector())+delta;key.data[i].co=base.data[i].co+deltas[i]
  assert len(deltas)<=150,len(deltas);bpy.context.view_layer.update();records.append({'iteration':iteration,'frame':f,'pairs':len(pairs),'changed_vertices':ids})
 print('SURFACE_NORMAL_FIT',iteration,count,len(deltas),flush=True)
 if not count:break
else:raise RuntimeError('Bounded sleeve fitting did not clear contact')
# Apply envelope; exact approved look at entry/return, support only strike.
def smooth(u):u=max(0,min(1,u));return u*u*u*(10+u*(-15+6*u))
values=[];maxdisp=0.;rows=[]
for j in range(129):
 f=j/2;value=smooth((f-25)/4)*(1-smooth((f-37)/6));sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;key.value=value;bpy.context.view_layer.update();key.value=0.;bpy.context.view_layer.update();before=geometry.surface(ob.name)[0];key.value=value;bpy.context.view_layer.update();after=geometry.surface(ob.name)[0];disp=max((after[i]-before[i]).length for i in deltas) if deltas else 0;maxdisp=max(maxdisp,disp);assert disp<=.025,disp;g=geometry.elbow_report(rig);rows.append({'frame':f,'key_value':value,'maximum_world_displacement_m':disp,'geometry':g});values.extend([f,value])
assert not any(any(p['disjoint_chest_pairs'] for p in r['geometry']['parts'].values()) for r in rows),'Residual actual garment contacts';ac.play(ob.data.shape_keys,ac.write_keys('Overhead bounded sleeve clearance G',ob.data.shape_keys,{(f'key_blocks["{key.name}"].value',0):values}));sc.frame_set(0);bpy.context.view_layer.update();G=O/'candidate_n.blend';assert not G.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(G),compress=True);report={'state':'BOUNDED_GARMENT_CLEARANCE_SAVED','source_failed_candidate_sha256':b['candidate_sha256'],'candidate_sha256':sha(G),'mesh':ob.name,'new_shape_key':key.name,'support_vertices':len(deltas),'maximum_world_displacement_m':maxdisp,'local_delta':{str(i):list(v) for i,v in deltas.items()},'key_envelope':'0 through25; smooth rise25..29, hold1 through37; smooth return37..43; 0 through64','iterations':records,'rows':rows,'limits':['Sampled actual triangle crossings only; no continuous collision/containment or clinical anatomy claim.','New candidate-only garment key. Original vertices/weights/key payload and limb/hand controls unchanged.']};(O/'fitting_n.json').write_text(json.dumps(report,indent=2)+'\n');b.update(candidate=G.name,candidate_sha256=sha(G),fitting_report='fitting_n.json',new_shape_key=key.name,prekey_source='prekey_m.json');(O/'build_receipt_n.json').write_text(json.dumps(b,indent=2)+'\n');print('BOUNDED_GARMENT_G_SAVED',len(deltas),maxdisp,flush=True)
