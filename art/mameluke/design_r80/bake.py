"""Persist complete cheer and mapped original horse/cloth; fresh reopen audits."""
from pathlib import Path
import json,sys,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
def ac_sig(ac):return [(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in ac.fcurves]
assert not json.loads((H/'probe.json').read_text())['failed']
x=a.prepare();s=x['s'];rig=x['rig'];weapon=x['lance'];samples=[];checks=[]
meshes={o.name:a.old.c.mesh_hash(o) for o in s.objects if o.type=='MESH'};materials={m.name:a.old.c.material_hash(m) for m in bpy.data.materials};actions={ac.name:ac_sig(ac) for ac in bpy.data.actions}
shape_hashes={o.name:hashlib.sha256(np.array([[v.co[:] for v in b.data] for b in o.data.shape_keys.key_blocks],dtype=np.float32).tobytes()).hexdigest() for o in s.objects if o.type=='MESH' and o.data.shape_keys}
for z in x['source']:
 a.pose(x,z)
 if z['phase']%2==0:
  r=a.check(x,z,apply=False);checks.append(r)
  if r['failed']:(H/'failed_capture.json').write_text(json.dumps(checks,indent=2),encoding='utf-8');raise AssertionError(r)
 samples.append({'phase':z['phase'],'bones':{n:rig.pose.bones[n].matrix_basis.copy() for n in a.EDIT},'lance':weapon.matrix_world.copy()})
 if z['phase']%30==0:print('## cheer capture',z['phase'],flush=True)
assert max(a.err(samples[0]['bones'][n],samples[-1]['bones'][n]) for n in a.EDIT)<2e-6,'Complete recovery join'
# Copy each assigned source action once. Original datablocks/key/handle values
# remain untouched; mapped original horse and frozen cloth retain full motion.
copies={}
def retimed(ac):
 if ac.name not in copies:
  cp=ac.copy();cp.name='Mameluke_R80_'+ac.name
  for fc in cp.fcurves:
   for k in fc.keyframe_points:
    for p in [k.co,k.handle_left,k.handle_right]:p.x=(p.x-1)*1.25+1
  copies[ac.name]=cp
 return copies[ac.name]
for n,ac in x['original_actions'].items():bpy.data.objects[n].animation_data.action=retimed(ac)
for n,ac in x['key_actions'].items():bpy.data.objects[n].data.shape_keys.animation_data.action=retimed(ac)
rig.animation_data.action.name='Mameluke_R80_Cheer_Lance_Rider'
for fc in list(rig.animation_data.action.fcurves):
 if any(fc.data_path.startswith('pose.bones["'+n+'"].rotation_') for n in a.EDIT):rig.animation_data.action.fcurves.remove(fc)
weapon.animation_data.action=bpy.data.actions.new('Mameluke_R80_Cheer_Lance_Palm');weapon.rotation_mode='QUATERNION';previous_weapon=None
for t in samples:
 f=t['phase']+1
 for n,m in t['bones'].items():
  b=rig.pose.bones[n];b.matrix_basis=m;b.keyframe_insert('rotation_euler' if b.rotation_mode=='XYZ' else 'rotation_quaternion',frame=f,group=n)
 weapon.matrix_world=t['lance']
 if previous_weapon is not None:weapon.rotation_quaternion.make_compatible(previous_weapon)
 previous_weapon=weapon.rotation_quaternion.copy()
 for p in ['location','rotation_quaternion','scale']:weapon.keyframe_insert(p,frame=f)
for ac in [rig.animation_data.action,weapon.animation_data.action]:
 for fc in ac.fcurves:
  for k in fc.keyframe_points:
   if ac==weapon.animation_data.action or any(fc.data_path.startswith('pose.bones["'+n+'"].rotation_') for n in a.EDIT):k.interpolation='LINEAR'
s.frame_start=1;s.frame_end=181;s.render.fps=40;a.setframe(s,1);out=a.O/'Mameluke_R80_Cheer_Lance_Review.blend';assert not out.exists();bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));x['s']=bpy.context.scene
for n,key in [('Shared_Humanoid_CC0_Rig','rig'),('AnimalArmature','horse'),('Mameluke_Arabic_Lance_R42','lance'),('Mameluke_Sabre_Roll_Corrected_R10','saber')]:x[key]=bpy.data.objects[n]
rig=x['rig'];saved=[];reopen=[]
for z,t in zip(x['source'],samples):
 a.setframe(x['s'],z['phase']+1)
 errors={'phase':z['phase'],'owned_bones':max(a.err(rig.pose.bones[n].matrix_basis,m) for n,m in t['bones'].items()),'protected_bones':max(a.err(rig.pose.bones[n].matrix_basis,m) for n,m in z['bases'].items() if n not in a.EDIT),'horse':max(a.err(x['horse'].pose.bones[n].matrix_basis,m) for n,m in z['horse_bases'].items()),'rider_world':a.err(rig.matrix_world,z['world']),'horse_world':a.err(x['horse'].matrix_world,z['horse_world']),'lance':a.err(x['lance'].matrix_world,t['lance']),'saber':a.err(x['saber'].matrix_world,z['saber'])}
 assert max(v for k,v in errors.items() if k!='phase')<2e-5,errors;reopen.append(errors)
 if z['phase']%2==0:
  r=a.check(x,z,apply=False);saved.append(r)
  if r['failed']:(H/'failed_reopen.json').write_text(json.dumps(saved,indent=2),encoding='utf-8');raise AssertionError(r)
 if z['phase']%30==0:print('## saved cheer audit',z['phase'],flush=True)
assert a.signature(rig)==x['anatomy']
for n,h in meshes.items():assert a.old.c.mesh_hash(bpy.data.objects[n])==h,('mesh',n)
for n,h in materials.items():assert a.old.c.material_hash(bpy.data.materials[n])==h,('shader',n)
for n,sig in actions.items():assert ac_sig(bpy.data.actions[n])==sig,('original action',n)
for n,h in shape_hashes.items():assert hashlib.sha256(np.array([[v.co[:] for v in b.data] for b in bpy.data.objects[n].data.shape_keys.key_blocks],dtype=np.float32).tobytes()).hexdigest()==h,('shape geometry',n)
for n,state in x['prop_states'].items():
 ob=bpy.data.objects[n];actual={'parent':ob.parent.name if ob.parent else None,'parent_type':ob.parent_type,'parent_bone':ob.parent_bone,'hide_render':ob.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers]};assert actual==state,('equipped visibility/parent/modifier',n)
assert a.sha(a.I['source_scene'])==a.I['source_scene_sha256'] and a.sha(a.I['adaptation_scene'])==a.I['adaptation_scene_sha256']
(H/'scene_receipt.json').write_text(json.dumps({'scene':str(out),'scene_sha256':digest,'source_scene_sha256':a.I['source_scene_sha256'],'fps':40,'period_seconds':4.5,'frames':[1,181],'capture_equipped_checks':checks,'saved_equipped_checks':saved,'saved_half_phase_comparisons':reopen,'original_mesh_count':len(meshes),'original_shader_count':len(materials),'original_action_count':len(actions),'unchanged_fingers':len(x['fingers']),'edited_bones':sorted(a.EDIT),'horse_hips_legs_original_fists_and_constraints_preserved_at_retimed_phases':True,'author_review':'pending','installed':False},indent=2),encoding='utf-8');print('## saved complete cheer ready',digest,flush=True)
