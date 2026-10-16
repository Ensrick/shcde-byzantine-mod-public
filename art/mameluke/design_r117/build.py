"""Current approved outfit on original complete death/cheer source rig."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r117');I=json.loads((H/'inventory.json').read_text());S=json.loads((H/'sources.json').read_text());CURRENT='Mameluke_R111_Current_Outfit_Melee_Rig'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def mesh_digest(ob):
 h=hashlib.sha256();m=ob.data;a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a);h.update(a.tobytes());a=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',a);h.update(a.tobytes())
 for uv in m.uv_layers:
  a=np.empty(len(uv.data)*2,np.float32);uv.data.foreach_get('uv',a);h.update(a.tobytes())
 for v in m.vertices:h.update(str([(ob.vertex_groups[g.group].name,g.weight) for g in v.groups]).encode())
 return h.hexdigest()
def frame(f):bpy.context.scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
def build(style,kind):
 src=S[kind];assert sha(src['scene'])==src['sha256'];cur=I[style]['source'];assert sha(cur['scene'])==cur['sha256'];bpy.ops.wm.open_mainfile(filepath=src['scene']);frame(1);source=bpy.data.objects['Shared_Humanoid_CC0_Rig'];originals={o for o in bpy.context.scene.objects};old_visible={o.name for o in originals if o.type=='MESH' and not o.hide_render};raw_bones={b.name:np.array(b.matrix_local) for b in source.data.bones}
 roles=tuple(r['name'] for r in I[style]['visible'] if CURRENT in r['armatures'] or (r['parent']==CURRENT and r['bone']=='Head'));assert len(roles)>=10
 material_roles=tuple(r['name'] for r in I[style]['visible'] if r['name'] in {o.name for o in originals})
 requested=tuple(dict.fromkeys(roles+material_roles))
 with bpy.data.libraries.load(cur['scene'],link=False) as (a,b):b.objects=list(requested)
 all_loaded={role:ob for role,ob in zip(requested,b.objects)};loaded={role:all_loaded[role] for role in roles}
 assert all(isinstance(role,str) and role for role in loaded)
 for ob in loaded.values():assert ob is not None;bpy.context.scene.collection.objects.link(ob)
 current_rig=next((o.parent for o in loaded.values() if o.parent and o.parent.type=='ARMATURE'),None);assert current_rig and len(current_rig.data.bones)==71
 for name,bone in current_rig.data.bones.items():assert name in raw_bones and float(np.abs(np.array(bone.matrix_local)-raw_bones[name]).max())<2e-6,name
 # The source75 rig retains its original left helpers. Rebinding the unchanged
 # skin uses its actual evaluated deform bones; do not assign source Euler
 # curves to the differently parented current71 rig.
 actor=source.copy();actor.data=source.data.copy();actor.name=f'R117_{style}_{kind}_Current_Outfit_Actor';bpy.context.scene.collection.objects.link(actor)
 if actor.animation_data and actor.animation_data.action:actor.animation_data.action=actor.animation_data.action.copy();actor.animation_data.action.name=f'R117_{style}_{kind}_Complete_Source_Action'
 delta=np.array(current_rig.pose.bones['neck_01'].location)-np.array(source.pose.bones['neck_01'].location);action=actor.animation_data.action if actor.animation_data else None;changed_axes=set()
 if action:
  for curve in action.fcurves:
   if curve.data_path=='pose.bones["neck_01"].location':
    amount=float(delta[curve.array_index]);changed_axes.add(curve.array_index)
    for key in curve.keyframe_points:key.co.y+=amount;key.handle_left.y+=amount;key.handle_right.y+=amount
 for axis in range(3):
  if axis not in changed_axes:actor.pose.bones['neck_01'].location[axis]+=float(delta[axis])
 before={role:mesh_digest(ob) for role,ob in loaded.items()};mapping={};hidden=[]
 for ob in originals:
  if ob.name not in old_visible:continue
  deforms=any(m.type=='ARMATURE' and m.object==source for m in ob.modifiers)
  if deforms or ob.name in ['Mameluke_Lower_Helmet_R14','Mameluke_Folded_Helmet_Rim_Wrap_R24']:
   ob.hide_render=True;hidden.append(ob.name)
 for role,ob in loaded.items():
  ob.name=f'R117_{style}_{role}'
  if ob.parent==current_rig:ob.parent=actor
  for m in ob.modifiers:
   if m.type=='ARMATURE' and m.object==current_rig:m.object=actor
  if ob.animation_data:ob.animation_data_clear()
  ob.hide_render=False;ob.hide_set(False);mapping[role]=ob.name
 palette=[]
 for role in material_roles:
  target=next(o for o in originals if o.name==role);donor=all_loaded[role]
  if target.name in hidden:continue
  assert len(target.material_slots)==len(donor.material_slots),(role,'current palette slot mismatch')
  for j,slot in enumerate(donor.material_slots):target.material_slots[j].link='OBJECT';target.material_slots[j].material=slot.material
  palette.append({'source_role':role,'target':target.name,'actual_material_slots':[s.material.name if s.material else None for s in target.material_slots]})
 actor.hide_render=True;current_rig.hide_render=True;rows=[]
 stop=src['frames'][1];phases=np.linspace(1,stop,25 if kind.startswith('cheer') else 33)
 for f in phases:
  frame(float(f));errors={b.name:float(np.abs(np.array(b.matrix)-np.array(source.pose.bones[b.name].matrix)).max()) for b in actor.pose.bones if b.name not in {'neck_01','Head'}};fingers=[b.name for b in actor.pose.bones if b.name.startswith(('index_','middle_','ring_','pinky_','thumb_'))];assert len(fingers)==40
  finger=max(float(np.abs(np.array(actor.pose.bones[n].matrix_basis)-np.array(source.pose.bones[n].matrix_basis)).max()) for n in fingers);assert max(errors.values())<2e-5 and finger<2e-6,(style,kind,float(f),max(errors.values()),finger)
  assert all(bpy.data.objects[n].hide_render for n in hidden);rows.append({'frame':float(f),'original_non_head_pose_error':max(errors.values()),'forty_finger_basis_error':finger})
 assert all(mesh_digest(loaded[role])==value for role,value in before.items());frame(1)
 setup={'style':style,'kind':kind,'source':src,'appearance':cur,'actor':actor.name,'body':mapping,'hidden_old_body':hidden,'current_palette':palette,'neck_fitting_offset':delta.tolist(),'frames':src['frames'],'fps':src['fps'],'scope':'Current unchanged body/helmet meshes on copied complete original75 source action. Original source rig/props/horse/drop/blood/arrow trajectories retained with current actual material-slot bindings. New native review; no export/game.'};bpy.context.scene['Mameluke_R117_Setup']=json.dumps(setup)
 folder=O/'native_current_palette';folder.mkdir(parents=True,exist_ok=True);dest=folder/f'Mameluke_R117_{style}_{kind}.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest));receipt={**setup,'scene':str(dest),'sha256':sha(dest),'body_fingerprints':before,'native_pose_readbacks':rows,'author_review':'pending','installed':False};(H/f'{style}_{kind}_native_palette.json').write_text(json.dumps(receipt,indent=2)+'\n');print('## built',style,kind,len(rows),'native poses',flush=True)
if __name__=='__main__':
 style,kind=sys.argv[sys.argv.index('--')+1].split(':');build(style,kind)
