"""Lower the approved helmet slightly and deepen the original skin tint."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H.parent/'design_r13/manifest.json').read_text());source=Path(m['candidate']);assert sha(source)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
F=Matrix(json.loads((H.parent/'design_r13/probe.json').read_text())['head_frame']);Fi=F.inverted()
old=bpy.data.objects[m['active_helmet']];skin=bpy.data.objects['CC0_Head_Only'];oldmat=skin.material_slots[0].material
worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
poses=lambda:{o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
pose=poses()
def geometry_snapshot():
 cache={};result={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  key=o.data.as_pointer()
  if key not in cache:
   mesh=o.data;h=hashlib.sha256()
   co=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',co);h.update(co.tobytes())
   loops=np.empty(len(mesh.loops),dtype=np.int32);mesh.loops.foreach_get('vertex_index',loops);h.update(loops.tobytes())
   faces=np.empty(len(mesh.polygons)*2,dtype=np.int32)
   starts=np.empty(len(mesh.polygons),dtype=np.int32);totals=starts.copy();mesh.polygons.foreach_get('loop_start',starts);mesh.polygons.foreach_get('loop_total',totals);h.update(starts.tobytes());h.update(totals.tobytes())
   for layer in mesh.uv_layers:
    uv=np.empty(len(layer.data)*2,dtype=np.float32);layer.data.foreach_get('uv',uv);h.update(layer.name.encode());h.update(uv.tobytes())
   h.update(json.dumps([[(g.group,g.weight) for g in v.groups] for v in mesh.vertices]).encode());cache[key]=h.hexdigest()
  result[o.name]={'mesh':cache[key],'groups':[g.name for g in o.vertex_groups]}
 return result
geometry=geometry_snapshot()
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH' and o!=skin}
selected=m['selected_vertices'];chosen=set(selected);polys=[list(p.vertices) for p in old.data.polygons if set(p.vertices)<=chosen]
head=gk.world_bvh(skin);eyes=gk.world_bvh(bpy.data.objects['CC0_Eyes'])
def fit_checks(obj):
 coords=[obj.matrix_world@v.co for v in obj.data.vertices];distances=[]
 for i in selected:
  q=Fi@coords[i]
  if abs(q.x)>.026 or not .025<q.z<.09:continue
  hit,normal,index,dist=head.ray_cast(F@Vector((q.x,-.30,q.z)),F.to_3x3()@Vector((0,1,0)),.4)
  if hit is not None:distances.append((Fi@hit).y-q.y)
 assert len(distances)>100
 return {'nasal_head_triangle_pairs':len(head.overlap(BVHTree.FromPolygons(coords,polys,all_triangles=False))),'nose_ray_samples':len(distances),'min_signed_forward_clearance_m':min(distances),'helmet_eye_triangle_pairs':len(eyes.overlap(gk.world_bvh(obj)))}
before=fit_checks(old)
new=old.copy();new.name='Mameluke_Lower_Helmet_R14';bpy.context.scene.collection.objects.link(new)
delta_local=Vector((0,0,-.008));delta_world=F.to_3x3()@delta_local
new.matrix_world=old.matrix_world.copy();new.matrix_world.translation+=delta_world
new.hide_render=False;new.hide_set(False);old.hide_render=True;old.hide_set(True);bpy.context.view_layer.update()
assert new.data==old.data
after=fit_checks(new);assert after['nasal_head_triangle_pairs']==0 and after['min_signed_forward_clearance_m']>=.006,after
assert after['helmet_eye_triangle_pairs']<=before['helmet_eye_triangle_pairs'],after
mat=oldmat.copy();mat.name='Mameluke_Deeper_Brown_Skin_R14'
tint=mat.node_tree.nodes.get('Source skin modest darkening R12');assert tint and tint.blend_type=='MULTIPLY'
previous_tint=list(tint.inputs[2].default_value);new_tint=(.46,.40,.36,1)
tint.inputs[2].default_value=new_tint;skin.material_slots[0].link='OBJECT';skin.material_slots[0].material=mat
def verify():
 for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
 current=geometry_snapshot();assert {name:current[name] for name in geometry}==geometry
 for name,v in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]==v,name
 assert poses()==pose
verify();assert np.max(np.abs(np.array(new.matrix_world.to_3x3())-np.array(old.matrix_world.to_3x3())))<1e-7
(H/'_work').mkdir(exist_ok=True);candidate=H/'_work/Mameluke_Lower_Helmet_Deeper_Skin_R14.blend';newname=new.name;oldname=old.name;newworld=new.matrix_world.copy();skinmat_name=mat.name
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();verify();new=bpy.data.objects[newname];old=bpy.data.objects[oldname];skin=bpy.data.objects['CC0_Head_Only'];mat=skin.material_slots[0].material
assert new.data==old.data and gk.matrix_error(new.matrix_world,newworld)<1e-6 and not new.hide_render and old.hide_render
tint=mat.node_tree.nodes['Source skin modest darkening R12'];assert max(abs(float(a)-b) for a,b in zip(tint.inputs[2].default_value,new_tint))<1e-7
manifest={'source':str(source),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,'active_helmet':newname,'old_helmet':oldname,'helmet_translation_head_local_m':list(delta_local),'helmet_translation_world_m':list(delta_world),'helmet_size_and_mesh_shared_unchanged':True,'nasal_r13_bend_preserved':True,'skin_tint_before':previous_tint,'skin_tint_after':list(new_tint),'before':before,'after':after,'original_mesh_uv_weights_preserved':len(geometry),'original_world_transforms_preserved':len(worlds),'rig_poses_preserved':True,'other_material_bindings_preserved':len(bindings),'coverage':'Static saved-scene preservation, nose/eye checks and multi-angle Cycles review; no animation, sprites or game deployment','author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved lower helmet and darker skin',json.dumps(manifest),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_R14_Review');receipt=[]
for state in ('before','after'):
 old.hide_render=state!='before';new.hide_render=state!='after';tint.inputs[2].default_value=previous_tint if state=='before' else new_tint
 for view,d in [('front',(0,1,-.06)),('true_side',tuple(F.col[0].xyz)),('rear',(0,-1,-.06)),('quarter',(.6,1,-.06))]:
  if state=='before' and view not in ('front','true_side'):continue
  gk.aim_camera(cam,Vector((.01,-.33,2.25)),Vector(d).normalized(),.69);p=H/'review'/f'{state}_{view}.png';gk.render_png(cam,p,(650,700));receipt.append({'state':state,'view':view,'path':str(p),'sha256':sha(p)});print('## rendered',state,view,flush=True)
(H/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':candidate_sha,'views':receipt},indent=2))
