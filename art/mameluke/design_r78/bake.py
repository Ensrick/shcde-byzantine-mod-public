"""Bake separate alert rider/held pole; retain actual complete horse and cloth."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
def ac_sig(ac):return [(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in ac.fcurves]
assert not json.loads((H/'probe.json').read_text(encoding='utf-8'))['failed']
x=a.prepare();s=x['s'];rig=x['rig'];lance=x['lance'];saber=x['saber'];samples=[];checks=[]
meshes={o.name:a.old.c.mesh_hash(o) for o in s.objects if o.type=='MESH'};materials={m.name:a.old.c.material_hash(m) for m in bpy.data.materials};actions={ac.name:ac_sig(ac) for ac in bpy.data.actions}
for z in x['source']:
 a.pose(x,z)
 if z['phase']%2==0:
  r=a.check(x,z,apply=False);checks.append(r)
  if r['failed']:(H/'failed_capture.json').write_text(json.dumps(checks,indent=2),encoding='utf-8');raise AssertionError(r)
 samples.append({'phase':z['phase'],'bones':{n:rig.pose.bones[n].matrix_basis.copy() for n in a.EDIT},'lance':lance.matrix_world.copy(),'saber':saber.matrix_world.copy()})
 if z['phase']%24==0:print('## alert capture',z['phase'],flush=True)
assert max(a.err(samples[0]['bones'][n],samples[-1]['bones'][n]) for n in a.EDIT)<2e-6,'Loop join'
rig.animation_data.action=x['original_actions'][rig.name].copy();rig.animation_data.action.name='Mameluke_R78_Alert_Saber_Rider'
for ob in [lance,saber]:ob.animation_data.action=bpy.data.actions.new('Mameluke_R78_Alert_'+ob.name);ob.rotation_mode='QUATERNION'
for target in samples:
 f=target['phase']+1
 for n,m in target['bones'].items():
  b=rig.pose.bones[n];b.matrix_basis=m;b.keyframe_insert('rotation_euler' if b.rotation_mode=='XYZ' else 'rotation_quaternion',frame=f,group=n)
 for ob,key in [(lance,'lance'),(saber,'saber')]:
  ob.matrix_world=target[key]
  for p in ['location','rotation_quaternion','scale']:ob.keyframe_insert(p,frame=f)
for ac in [rig.animation_data.action,lance.animation_data.action,saber.animation_data.action]:
 for fc in ac.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update();out=a.O/'Mameluke_R78_Alert_Saber_Review.blend';assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.sha(out);bpy.ops.wm.open_mainfile(filepath=str(out));x['s']=bpy.context.scene
for n,key in [('Shared_Humanoid_CC0_Rig','rig'),('AnimalArmature','horse'),('Mameluke_Arabic_Lance_R42','lance'),('Mameluke_Sabre_Roll_Corrected_R10','saber')]:x[key]=bpy.data.objects[n]
rig=x['rig'];saved=[];all_reopen=[]
for z,t in zip(x['source'],samples):
 f=z['phase']+1;x['s'].frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 errors={'phase':z['phase'],'owned_bones':max(a.err(rig.pose.bones[n].matrix_basis,m) for n,m in t['bones'].items()),'protected_bones':max(a.err(rig.pose.bones[n].matrix_basis,m) for n,m in z['bases'].items() if n not in a.EDIT),'horse':max(a.err(x['horse'].pose.bones[n].matrix_basis,m) for n,m in z['horse_bases'].items()),'rider_world':a.err(rig.matrix_world,z['world']),'horse_world':a.err(x['horse'].matrix_world,z['horse_world']),'lance':a.err(x['lance'].matrix_world,t['lance']),'saber':a.err(x['saber'].matrix_world,t['saber'])}
 assert max(v for k,v in errors.items() if k!='phase')<2e-5,errors;all_reopen.append(errors)
 if z['phase']%2==0:
  r=a.check(x,z,apply=False);saved.append(r);assert not r['failed'],r
 if z['phase']%24==0:print('## actual saved alert audit',z['phase'],flush=True)
assert a.signature(rig)==x['anatomy'],'Source bind/length/control altered'
for n,state in x['prop_states'].items():
 ob=bpy.data.objects[n];actual={'parent':ob.parent.name if ob.parent else None,'parent_type':ob.parent_type,'parent_bone':ob.parent_bone,'hide_render':ob.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers]};assert actual==state,('equipped visibility/parent/modifier',n)
for n,h in meshes.items():assert a.old.c.mesh_hash(bpy.data.objects[n])==h,('mesh',n)
for n,h in materials.items():assert a.old.c.material_hash(bpy.data.materials[n])==h,('shader',n)
for n,sig in actions.items():assert ac_sig(bpy.data.actions[n])==sig,('original action',n)
assert a.sha(a.I['source_scene'])==a.I['source_scene_sha256']
(H/'scene_receipt.json').write_text(json.dumps({'scene':str(out),'scene_sha256':digest,'source_scene_sha256':a.I['source_scene_sha256'],'fps':40,'period_seconds':3.6,'frames':[1,145],'capture_equipped_checks':checks,'saved_equipped_checks':saved,'saved_half_phase_comparisons':all_reopen,'original_mesh_count':len(meshes),'original_shader_count':len(materials),'original_action_count':len(actions),'unchanged_fingers':len(x['fingers']),'edited_bones':sorted(a.EDIT),'horse_hips_legs_original_fists_and_constraints_preserved':True,'actual_geometry_scope':'Actual held saber surface versus all visible equipped meshes/floor with calibrated grip exception, native right-arm visible forearm/chest envelope, original both-arm rotation limits. Not complete body/shield self-contact certification.','author_review':'pending','installed':False},indent=2),encoding='utf-8');print('## saved alert review complete',digest,flush=True)
