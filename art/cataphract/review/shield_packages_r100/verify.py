"""Fresh append, original native geometry/UV/normal/shader checks, standalone views."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib,math
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'/'verify_c';W.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
from load import append_variant
cat=json.loads((H/'catalog.json').read_text(encoding='utf8'));assert sha(R/cat['source'])==cat['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/cat['source']));bpy.context.scene.frame_set(0);bpy.context.view_layer.update();carrier=bpy.data.objects['Cataphract_Shield'];dg=bpy.context.evaluated_depsgraph_get();templates={}
for v in cat['entries']:
 for n,item in v['mesh_checks'].items():
  src=bpy.data.objects[item['source_part']];e=src.evaluated_get(dg);mesh=e.to_mesh(preserve_all_data_layers=True,depsgraph=dg);local=carrier.matrix_world.inverted()@e.matrix_world
  normals=np.array([n.vector[:] for n in mesh.corner_normals]);normals=normals.copy()
  templates[(v['key'],n)]={'team_properties':[{k:slot.material.get(k) for k in ['team_colour','team_color_region','team_mask_preserve_alpha','team_colour_tint_node']} if slot.material else None for slot in src.material_slots],'normals':normals,'uv':{l.name:np.array([x.uv[:] for x in l.data]) for l in mesh.uv_layers}};e.to_mesh_clear()
checks=[];renders=[]
for index,v in enumerate(cat['entries']):
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
 carrier=bpy.data.objects.new('Current_Carrier_Test',None);s.collection.objects.link(carrier)
 carrier.matrix_world=Matrix.Translation((.7,-.3,.8))@Matrix.Rotation(.34,4,'Z');instance=append_variant(v['key'],carrier);root=instance['anchor'];parts=instance['parts'];assert len(bpy.data.objects)==len(parts)+2;assert not bpy.data.armatures and not bpy.data.actions
 assert all(not o.modifiers and not o.constraints and not o.animation_data for o in parts+[root]);maxnormal=0.;maxattach=0.
 for ob,name in zip(parts,v['parts']):
  assert c.mesh_hash(ob)==v['mesh_checks'][name]['mesh_hash'];assert ob.parent==root
  template=templates[(v['key'],name)];assert [{k:slot.material.get(k) for k in ['team_colour','team_color_region','team_mask_preserve_alpha','team_colour_tint_node']} if slot.material else None for slot in ob.material_slots]==template['team_properties'];normals=np.array([n.vector[:] for n in ob.data.corner_normals]);err=float(np.abs(normals-template['normals']).max());assert err<5e-5,(v['key'],name,err);maxnormal=max(maxnormal,err)
  for layer in ob.data.uv_layers:assert np.array_equal(np.array([x.uv[:] for x in layer.data]),template['uv'][layer.name])
  assert all(slot.link=='DATA' and slot.material==ob.data.materials[i] for i,slot in enumerate(ob.material_slots))
  actual,tri=gk.world_mesh(ob);local=np.array([vert.co[:] for vert in ob.data.vertices]);expected=(np.column_stack([local,np.ones(len(local))])@np.array(carrier.matrix_world@ob.matrix_basis).T)[:,:3];err=float(np.abs(actual-expected).max());assert err<1e-6;maxattach=max(maxattach,err)
 for n,digest in v['materials'].items():assert c.material_hash(bpy.data.materials[n])==digest,n
 assert all(n.object==root for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_COORD' and n.object is not None)
 second=bpy.data.objects.new('Second_Test_Carrier',None);s.collection.objects.link(second);again=append_variant(v['key'],second);assert again['anchor']!=root and again['anchor'].parent==second;assert len(bpy.data.objects)==2*(len(parts)+2)
 for ob in again['parts']:ob.hide_render=True
 # Render one unchanged source finish only; fixed scale across sixteen shields.
 carrier.matrix_world=Matrix.Identity(4);bpy.context.view_layer.update();coords=np.vstack([gk.world_mesh(ob)[0] for ob in parts]);center=Vector(((coords.min(axis=0)+coords.max(axis=0))/2).tolist())
 s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=False;s.cycles.seed=0;s.render.threads=2
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
 for device in prefs.devices:device.use=device in gpu
 s.cycles.device='GPU';s.render.resolution_x=320;s.render.resolution_y=384;s.render.resolution_percentage=100;s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.view_settings.view_transform='Standard';s.view_settings.look='None'
 world=bpy.data.worlds.new('Review_world');s.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
 for j,(position,energy,size) in enumerate([((-2,-3,4),220,2),((3,-2,1),120,3),((0,3,3),180,2)]):
  data=bpy.data.lights.new('Review_light_'+str(j),'AREA');data.energy=energy;data.shape='DISK';data.size=size;ob=bpy.data.objects.new(data.name,data);s.collection.objects.link(ob);ob.location=center+Vector(position);ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
 data=bpy.data.cameras.new('Review_camera');camera=bpy.data.objects.new('Review_camera',data);s.collection.objects.link(camera);s.camera=camera;data.type='ORTHO';data.ortho_scale=1.35
 for view,offset in [('front',(0,-4,.1)),('quarter',(2,-4,.8)),('back',(1,4,.3))]:
  camera.location=center+Vector(offset);camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();dest=W/f'{index:02d}_{view}.png';assert not dest.exists();s.render.filepath=str(dest);bpy.ops.render.render(write_still=True);renders.append({'key':v['key'],'view':view,'path':dest.relative_to(R).as_posix(),'sha256':sha(dest)})
 checks.append({'key':v['key'],'fresh_and_duplicate_append_without_actor_or_action':True,'evaluated_geometry_uv_shader_signatures_match':True,'maximum_corner_normal_error':maxnormal,'maximum_rigid_carrier_attachment_error_m':maxattach,'visible_parts':len(parts),'limits':'Fresh isolated gear test only; no current rider clearance/contact or all-action variant integration.'})
 print('## R100 fresh gear verified/views',v['key'],flush=True)
assert sha(R/cat['source'])==cat['source_sha256']
(H/'verify_receipt.json').write_text(json.dumps({'checks':checks,'renders':renders,'coverage':'Sixteen fresh and duplicate-name appends, native source normal/UV/shader/data integrity, nonidentity carrier transform and standalone front/quarter/back views. No actor or runtime integration.'},indent=2)+'\n',encoding='utf8')
