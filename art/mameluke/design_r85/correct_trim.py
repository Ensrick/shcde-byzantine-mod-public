"""Preserve actual original perimeter shader; no geometry/pose changes."""
from pathlib import Path
import bpy,numpy as np,json,sys,hashlib,shutil
from mathutils import Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
first=json.loads((H/'failed_trim_review/scene_receipt.json').read_text());assert old.sha(first['scene'])==first['scene_sha256']
if not (O/'failed_trim_native_frames').exists():shutil.copytree(O/'review/scale',O/'failed_trim_native_frames')
for row in json.loads((H/'failed_trim_review/media_receipt.json').read_text())['outputs']:
 p=Path(row['file']);q=H/'failed_trim_review'/p.name
 if not q.exists():shutil.copy2(p,q)
def geometry(o):
 h=hashlib.sha256()
 def arr(data,field,count,dtype):
  a=np.empty(count,dtype=dtype);data.foreach_get(field,a);h.update(a.tobytes())
 m=o.data;arr(m.vertices,'co',len(m.vertices)*3,np.float32);arr(m.edges,'vertices',len(m.edges)*2,np.int32);arr(m.loops,'vertex_index',len(m.loops),np.int32);arr(m.polygons,'loop_total',len(m.polygons),np.int32);arr(m.polygons,'material_index',len(m.polygons),np.int32)
 for l in m.uv_layers:h.update(l.name.encode());arr(l.data,'uv',len(l.data)*2,np.float32)
 if m.shape_keys:
  for k in m.shape_keys.key_blocks:h.update(k.name.encode());arr(k.data,'co',len(k.data)*3,np.float32)
 h.update(old.c.digest(dict(groups=[g.name for g in o.vertex_groups],weights=[[(g.group,g.weight) for g in v.groups] for v in m.vertices])).encode())
 return h.hexdigest()
def ac(a):return old.c.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves])
bpy.ops.wm.open_mainfile(filepath=first['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
base_geo={o.name:geometry(o) for o in s.objects if o.type=='MESH'};base_mat={m.name:old.c.material_hash(m) for m in bpy.data.materials};base_actions={a.name:ac(a) for a in bpy.data.actions};base_states={o.name:old.c.state(o) for o in s.objects if o.type in ['MESH','ARMATURE','CURVE']};poses=[]
for f in [1,19,37,55,73]:
 s.frame_set(f);bpy.context.view_layer.update();poses.append(dict(frame=f,rigs={o.name:old.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'},worlds={o.name:[list(r) for r in o.matrix_world] for o in s.objects if o.type in ['MESH','ARMATURE','CURVE']}))
s.frame_set(1);bpy.context.view_layer.update();armor=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8'];src=armor.material_slots[2].material;src.use_fake_user=True
mat=src.copy();mat.name='Mameluke_R85b_Scale_Mail_Original_Gold_Perimeter';armor.material_slots[2].material=mat;nt=mat.node_tree
def math(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for k,v in enumerate([a,b]):
  if isinstance(v,(int,float)):n.inputs[k].default_value=v
  else:nt.links.new(v,n.inputs[k])
 return n.outputs[0]
xy=next(l.to_node for l in nt.links if l.from_node.name=='R85_Original_Torso_UV');U,V=xy.outputs['X'],xy.outputs['Y'];back=math('GREATER_THAN',U,.38)
front_edge=math('MAXIMUM',math('LESS_THAN',U,.049),math('GREATER_THAN',U,.338))
back_edge=math('MAXIMUM',math('LESS_THAN',U,.414),math('GREATER_THAN',U,.666))
edge=math('ADD',front_edge,math('MULTIPLY',back,math('SUBTRACT',back_edge,front_edge)))
edge=math('MAXIMUM',edge,math('MAXIMUM',math('LESS_THAN',V,.680),math('GREATER_THAN',V,.953)))
label=nt.nodes.new('ShaderNodeMath');label.name='R85b_Original_Torso_Perimeter_Preservation';label.operation='MULTIPLY';label.inputs[1].default_value=1;nt.links.new(edge,label.inputs[0])
nt.links.new(label.outputs[0],nt.nodes['R85_Preserve_Gold_Original_Shader'].inputs[0]);mat['perimeter']='Original current OBJECT-slot shader restored at verified cuirass perimeter. Internal original lamellar lacing replaced with the scale field.'
def verify():
 assert {o.name:geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}==base_geo
 for n,h in base_mat.items():assert old.c.material_hash(bpy.data.materials[n])==h,n
 assert {a.name:ac(a) for a in bpy.data.actions}==base_actions
 for z in poses:
  bpy.context.scene.frame_set(z['frame']);bpy.context.view_layer.update();assert {o.name:old.c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}==z['rigs']
  assert {o.name:[list(r) for r in o.matrix_world] for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE','CURVE']}==z['worlds']
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 for n,state in base_states.items():
  now=old.c.state(bpy.data.objects[n]);state=dict(state)
  if n=='Mameluke_Dark_Metal_Lamellar_R8':now.pop('materials');state.pop('materials')
  assert now==state,n
 return dict(meshes_exact=len(base_geo),source_materials_exact=len(base_mat),source_actions_exact=len(base_actions),rig_and_attachment_world_samples=len(poses),only_change='Copied derived scale shader / torso material slot2; actual original perimeter shader selected within scale-assigned faces. No original source or geometry mutation.')
checks=verify();bpy.context.scene.frame_set(1);dest=O/'Mameluke_R85b_Scale_Mail_Preserved_Gold_Trim_Review.blend';assert not dest.exists();bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));reopened=verify()
# Actual production material masks compiled on an isolated UV plane. Original
# failed fac and corrected fac are evaluated by Cycles, not a Python imitation.
probes=[('front_top',.19,.975,1),('front_side',.04,.82,1),('back_top',.54,.975,1),('back_side',.402,.82,1),('front_scale',.19,.82,0),('back_scale',.54,.82,0)];mask_results={}
for tag,matname in [('failed','Mameluke_R85_Nordwar_Scale_Mail'),('corrected','Mameluke_R85b_Scale_Mail_Original_Gold_Perimeter')]:
 bmat=bpy.data.materials[matname].copy();bmat.name='R85_MASK_DIAGNOSTIC_'+tag;bnt=bmat.node_tree;mix=bnt.nodes['R85_Preserve_Gold_Original_Shader'];fac=mix.inputs[0].links[0].from_socket
 em=bnt.nodes.new('ShaderNodeEmission');bnt.links.new(fac,em.inputs['Color']);out=next(n for n in bnt.nodes if n.type=='OUTPUT_MATERIAL');bnt.links.new(em.outputs[0],out.inputs['Surface'])
 scene=bpy.data.scenes.new('R85_Mask_Only_'+tag);bpy.context.window.scene=scene;mesh=bpy.data.meshes.new('UV_Proof');mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);mesh.uv_layers.new()
 for l,uv in zip(mesh.uv_layers.active.data,[(0,0),(1,0),(1,1),(0,1)]):l.uv=uv
 plane=bpy.data.objects.new('Isolated_Original_UV_Plane',mesh);scene.collection.objects.link(plane);mesh.materials.append(bmat)
 cam=bpy.data.objects.new('Mask_Camera',bpy.data.cameras.new('Mask_Camera'));scene.collection.objects.link(cam);cam.location=(0,0,5);cam.data.type='ORTHO';cam.data.ortho_scale=2;scene.camera=cam
 scene.render.engine='CYCLES';scene.cycles.samples=1;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.view_settings.view_transform='Raw';scene.render.resolution_x=256;scene.render.resolution_y=256;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';file=O/f'{tag}_actual_material_mask.png';scene.render.filepath=str(file);bpy.ops.render.render(write_still=True)
 im=bpy.data.images.load(str(file),check_existing=False);pixels=np.array(im.pixels[:]).reshape(256,256,4);mask_results[tag]=[dict(name=n,uv=[u,v],expected=w,actual=float(pixels[int(v*256),int(u*256),0])) for n,u,v,w in probes]
assert any(r['expected']==1 and r['actual']<.01 for r in mask_results['failed']),'RED failed mask not reproduced'
assert all(abs(r['expected']-r['actual'])<.01 for r in mask_results['corrected']),'GREEN actual corrected material mask failed'
(H/'trim_regression.json').write_text(json.dumps(dict(failed_native_sha256=first['scene_sha256'],corrected_native_sha256=old.sha(dest),actual_cycles_material_mask_samples=mask_results,red_lost_perimeter_reproduced=True,green_selected_perimeter_and_scale_interior_pass=True,scope='Actual Cycles compilation of both material fac branches on a UV plane. This isolates shader coverage; native whole-body visual comparison remains required.'),indent=2))
S=dict(first);S.update(scene=str(dest),scene_sha256=old.sha(dest),trim_correction_source=first['scene'],trim_correction_source_sha256=first['scene_sha256'],trim_checks=checks,trim_reopened_checks=reopened,scope='Scale-mail chest/back material on original fitted shell, original perimeter finish restored. Original geometry, joints, poses, attachments, shader networks and actions protected. Internal lamellar lacing replaced by scales. Author native approval pending.')
(H/'corrected_scene_receipt.json').write_text(json.dumps(S,indent=2));print('## R85b corrected torso perimeter and actual Cycles RED/GREEN verified',reopened,flush=True)
