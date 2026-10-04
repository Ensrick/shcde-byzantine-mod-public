"""Bend the complete nasal guard, including its integrated shell rim."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H.parent/'design_r12/manifest.json').read_text());source=Path(m['candidate']);assert sha(source)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
probe=json.loads((H/'probe.json').read_text());assert probe['source_sha256']==m['candidate_sha256']
F=Matrix(probe['head_frame']);Fi=F.inverted();old=bpy.data.objects[m['active_helmet']];reference=bpy.data.objects[m['old_helmet']]
selected=probe['selected_vertices'];chosen=set(selected);assert len(selected)>3006
worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
poses=lambda:{o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
pose=poses()
def fp(o):
 return hashlib.sha256(json.dumps([[v.co[:] for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons],[[u.uv[:] for u in l.data] for l in o.data.uv_layers],[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices]]).encode()).hexdigest()
geometry={o.name:fp(o) for o in bpy.context.scene.objects if o.type=='MESH'}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
head=gk.world_bvh(bpy.data.objects['CC0_Head_Only'])
polys=[list(p.vertices) for p in old.data.polygons if set(p.vertices)<=chosen];assert len(polys)>0
def diagnostic(obj):
 coords=[obj.matrix_world@v.co for v in obj.data.vertices];clearances=[]
 for i in selected:
  q=Fi@coords[i]
  if abs(q.x)>.026 or not .025<q.z<.09:continue
  hit,normal,index,dist=head.ray_cast(F@Vector((q.x,-.30,q.z)),F.to_3x3()@Vector((0,1,0)),.4)
  if hit is not None:clearances.append((Fi@hit).y-q.y)
 assert len(clearances)>100
 return {'selected_head_triangle_pairs':len(head.overlap(BVHTree.FromPolygons(coords,polys,all_triangles=False))),'nose_band_ray_samples':len(clearances),'min_signed_forward_clearance_m':min(clearances)}
before=diagnostic(old)
new=old.copy();new.data=old.data.copy();new.name='Mameluke_Complete_Nasal_Outward_Bend_R13';bpy.context.scene.collection.objects.link(new)
inverse=new.matrix_world.inverted();baseline=np.array([v.co[:] for v in old.data.vertices]);deltas=[]
# Restore the guard's unbent source coordinates within the declared region,
# then apply one broad bend to strip, rim and hardware together. This avoids
# stacking R12's nose-shaped local bulge under a second bend.
for i in selected:new.data.vertices[i].co=reference.data.vertices[i].co
source_guard=np.array([v.co[:] for v in new.data.vertices])
def smooth(t):t=max(0.,min(1.,t));return t*t*(3-2*t)
def apply_bend(amount):
 changes=[]
 for i in selected:
  v=new.data.vertices[i];local=Fi@(new.matrix_world@Vector(source_guard[i]))
  height=smooth((.148-local.z)/.100)
  # Blend the integrated rim's lateral boundary into the untouched eye opening.
  lateral=smooth((.036-abs(local.x))/.009)
  delta=amount*height*lateral;local.y-=delta
  v.co=inverse@(F@local);changes.append(delta)
 new.data.update();bpy.context.view_layer.update();return changes
for amount in (.028,.032,.036):
 deltas=apply_bend(amount);after=diagnostic(new)
 if after['min_signed_forward_clearance_m']>=.006:break
assert after['min_signed_forward_clearance_m']>=.006,after
assert after['selected_head_triangle_pairs']==0,after
outside=[i for i in range(len(new.data.vertices)) if i not in chosen]
assert np.array_equal(baseline[outside],np.array([new.data.vertices[i].co[:] for i in outside]))
assert [[u.uv[:] for u in l.data] for l in new.data.uv_layers]==[[u.uv[:] for u in l.data] for l in old.data.uv_layers]
new.hide_render=False;new.hide_set(False);old.hide_render=True;old.hide_set(True);new['anatomy_role']='Complete nasal guard including integrated nose rim';new['nasal_region_vertices']=len(selected)
def verify():
 for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
 for name,v in geometry.items():assert fp(bpy.data.objects[name])==v,name
 for name,v in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]==v,name
 assert poses()==pose
verify();assert gk.matrix_error(new.matrix_world,old.matrix_world)<1e-6
(H/'_work').mkdir(exist_ok=True);candidate=H/'_work/Mameluke_Complete_Nasal_Outward_Bend_R13.blend';newname=new.name;oldname=old.name;newcoords=np.array([v.co[:] for v in new.data.vertices])
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();verify();new=bpy.data.objects[newname];old=bpy.data.objects[oldname]
assert np.array_equal(newcoords,np.array([v.co[:] for v in new.data.vertices])) and not new.hide_render and old.hide_render
manifest={'source':str(source),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,'active_helmet':newname,'old_helmet':oldname,'selected_vertices':selected,'selected_count':len(selected),'selected_faces':len(polys),'bend_max_m':max(deltas),'bend_parameter_m':amount,'before':before,'after':after,'helmet_size_and_position_unchanged':True,'non_nasal_coordinates_unchanged':True,'skin_beard_sabre_materials_preserved':True,'original_mesh_uv_weights_preserved':len(geometry),'original_world_transforms_preserved':len(worlds),'rig_poses_preserved':True,'all_original_material_bindings_preserved':len(bindings),'author_review':'pending','coverage':'Static geometry, signed nose clearance, preservation and multi-angle rendering; no animation, sprites or game deployment'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved full nasal bend',json.dumps({k:v for k,v in manifest.items() if k!='selected_vertices'}),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('R13_Complete_Nasal_Review');receipt=[]
for state in ('before','after'):
 old.hide_render=state!='before';new.hide_render=state!='after'
 for view,d in [('front',(0,1,-.06)),('side',(1,0,-.06)),('true_side',tuple(F.col[0].xyz)),('quarter',(.6,1,-.06))]:
  if state=='before' and view not in ('front','true_side'):continue
  gk.aim_camera(cam,Vector((.01,-.33,2.25)),Vector(d).normalized(),.69);p=H/'review'/f'{state}_{view}.png';gk.render_png(cam,p,(650,700));receipt.append({'state':state,'view':view,'path':str(p),'sha256':sha(p)});print('## rendered',state,view,flush=True)
(H/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':candidate_sha,'views':receipt},indent=2))
