"""Bounded candidate-only garment clearance key; no limb/hand/approved edits."""
import bpy,json,sys,hashlib,shutil,math
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/tools')];import geometry,anim_cookbook as ac
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt_f.json').read_text());C=O/b['candidate'];assert sha(C)==b['candidate_sha256'];F=O/'failures/build_f';F.mkdir(parents=True,exist_ok=False)
for p in [H/'build_f.py',H/'shape_probe_f.py']+[O/n for n in ['candidate_f.blend','prekey_f.json','build_receipt_f.json','build_f.log','build_f.err','build_f_worker.json','shape_probe_f.json','shape_probe_f.log','shape_probe_f.err','shape_probe_f_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'FAILED_F_CONTACTS_PRESERVED','cause':'Ten complete pre-key phases retain mixed sleeve/chest crossings. Existing corrective scalar1..1.3 does not remove the offending support.','correction_contract':'New candidate-only additive garment key, at most25mm world displacement, at most150 arm-weighted vertices. Exact original mesh/key payload, limbs, fists, weights and props retained. Never edit the failed/source scene. Actual complete saved geometry checked separately.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ob=bpy.data.objects['Varangian_Armour_Torso'];turn=bpy.data.objects['Shared_Humanoid_Height'];assert not any(m.type=='MASK' for m in ob.modifiers);assert not any(m.type=='ARMATURE' and m.use_deform_preserve_volume for m in ob.modifiers);base=ob.data.shape_keys.key_blocks[0];key=ob.shape_key_add(name='Overhead R1 bounded strike sleeve clearance',from_mix=False)
for i,v in enumerate(key.data):v.co=base.data[i].co
key.value=1.;deltas={};records=[];modelw={}
for v in ob.data.vertices:
 groups=[(ob.vertex_groups[g.group].name,g.weight) for g in v.groups if ob.vertex_groups[g.group].name in rig.data.bones and rig.data.bones[ob.vertex_groups[g.group].name].use_deform];total=sum(w for n,w in groups);modelw[v.index]=[(n,w/total) for n,w in groups]
def crossings():
 v,t,w=geometry.surface(ob.name);body=[q for q in t if max(geometry.deform_armweight(w[i],'r')+geometry.deform_armweight(w[i],'l') for i in q)<=.01];e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;ids={i for i,a in enumerate(w) if a.get('upperarm_r',0)+a.get('lowerarm_r',0)>.02 and (v[i]-e).length<.15};tris=[q for q in t if all(geometry.armweight(w[i],'r')>.02 for i in q) and any(i in ids for i in q)];pairs=BVHTree.FromPolygons(v,tris,all_triangles=True).overlap(BVHTree.FromPolygons(v,body,all_triangles=True));return pairs,tris,v
for iteration in range(12):
 count=0
 for f in [34,33,32,31,35,30.5,31.5,32.5,33.5,34.5,35.5]:
  sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;bpy.context.view_layer.update();pairs,tris,world=crossings();count+=len(pairs)
  if not pairs:continue
  ids=sorted({i for a,z in pairs for i in tris[a]});out=(rig.matrix_world.to_3x3()@(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head)).normalized()
  for i in ids:
   m=Matrix(np.sum([w*np.array(rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n,w in modelw[i]],axis=0).tolist());native=rig.matrix_world@m@rig.matrix_world.inverted()@ob.matrix_world;delta=native.to_3x3().inverted()@(out*.002);deltas[i]=deltas.get(i,Vector())+delta;key.data[i].co=base.data[i].co+deltas[i]
  assert len(deltas)<=150,len(deltas);bpy.context.view_layer.update();records.append({'iteration':iteration,'frame':f,'pairs':len(pairs),'changed_vertices':ids})
 if not count:break
else:raise RuntimeError('Bounded sleeve fitting did not clear contact')
# Apply envelope; exact approved look at entry/return, support only strike.
def smooth(u):u=max(0,min(1,u));return u*u*u*(10+u*(-15+6*u))
values=[];maxdisp=0.;rows=[]
for j in range(129):
 f=j/2;value=smooth((f-25)/4)*(1-smooth((f-37)/6));sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;key.value=value;bpy.context.view_layer.update();key.value=0.;bpy.context.view_layer.update();before=geometry.surface(ob.name)[0];key.value=value;bpy.context.view_layer.update();after=geometry.surface(ob.name)[0];disp=max((after[i]-before[i]).length for i in deltas) if deltas else 0;maxdisp=max(maxdisp,disp);assert disp<=.025,disp;g=geometry.elbow_report(rig);rows.append({'frame':f,'key_value':value,'maximum_world_displacement_m':disp,'geometry':g});values.extend([f,value])
assert not any(any(p['disjoint_chest_pairs'] for p in r['geometry']['parts'].values()) for r in rows),'Residual actual garment contacts';ac.play(ob.data.shape_keys,ac.write_keys('Overhead bounded sleeve clearance G',ob.data.shape_keys,{(f'key_blocks["{key.name}"].value',0):values}));sc.frame_set(0);bpy.context.view_layer.update();G=O/'candidate_g.blend';assert not G.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(G),compress=True);report={'state':'BOUNDED_GARMENT_CLEARANCE_SAVED','source_failed_candidate_sha256':b['candidate_sha256'],'candidate_sha256':sha(G),'mesh':ob.name,'new_shape_key':key.name,'support_vertices':len(deltas),'maximum_world_displacement_m':maxdisp,'local_delta':{str(i):list(v) for i,v in deltas.items()},'key_envelope':'0 through25; smooth rise25..29, hold1 through37; smooth return37..43; 0 through64','iterations':records,'rows':rows,'limits':['Sampled actual triangle crossings only; no continuous collision/containment or clinical anatomy claim.','New candidate-only garment key. Original vertices/weights/key payload and limb/hand controls unchanged.']};(O/'fitting_g.json').write_text(json.dumps(report,indent=2)+'\n');b.update(candidate=G.name,candidate_sha256=sha(G),fitting_report='fitting_g.json',new_shape_key=key.name,prekey_source='prekey_f.json');(O/'build_receipt_g.json').write_text(json.dumps(b,indent=2)+'\n');print('BOUNDED_GARMENT_G_SAVED',len(deltas),maxdisp,flush=True)
