"""One source-pinned smaller/lower original helmet fit on both body variants."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
scale_rec=json.loads((R/'art/cataphract/review/full_body_original_helmet_r84/scene_receipt.json').read_text(encoding='utf-8'))
sources={'lamellar':{'scene':'art/cataphract/review/shield_elbow_r81/_work/Cataphract_Shield_Elbow_R81_Static.blend','sha256':'0aa9b3c2f1b3a2b1cbab54b05f1875a5512be22b4e6e2ddbd0751c7cd7a8a9c1'},'scale':{'scene':scale_rec['scene'],'sha256':scale_rec['scene_sha256']}}
changed=['Cataphract_Helmet','Cataphract_Plume'];reports={};local_deltas={}
fit_points=np.load(W/'cavity_fit_points.npz');fit_info=json.loads((H/'cavity_fit_probe.json').read_text(encoding='utf-8'))
for key,ref in sources.items():
 source=R/ref['scene'];assert c.sha(source)==ref['sha256']
 bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};materials={m.name:c.material_hash(m) for m in bpy.data.materials};states={o.name:c.state(o) for o in scene.objects};rig_hash=c.rig_hash(rig)
 head=bpy.data.objects['CC0_Head_Only'];helmet=bpy.data.objects[changed[0]];v,t=gk.world_mesh(head);v=v[np.unique(t)]
 crown=v[v[:,2]>v[:,2].max()-.055];assert len(crown)>30
 pivot=Vector(((crown[:,0].min()+crown[:,0].max())/2,(crown[:,1].min()+crown[:,1].max())/2,float(v[:,2].max()-.055)))
 plume_pivot=Vector((-.004,-.38,2.27));delta=Matrix.Translation(plume_pivot)@Matrix.Diagonal((.92,.92,.55,1))@Matrix.Translation(-plume_pivot)
 torso=bpy.data.objects['Cataphract_R83_Full_Original_Torso' if key=='scale' else 'Cataphract_Varangian_Torso_R1']
 tree=gk.FrameTrees();before={'head_helmet_triangle_pairs':tree.overlap(head,helmet),'torso_helmet_triangle_pairs':tree.overlap(torso,helmet)};part_rows=[]
 for name in changed:
  o=bpy.data.objects[name];assert not o.hide_render
  geometry=o.data;oldcoords=[list(x.co) for x in geometry.vertices];oldkeys={k.name:[list(v.co) for v in k.data] for k in geometry.shape_keys.key_blocks} if geometry.shape_keys else {};world=o.matrix_world.copy();local=world.inverted()@delta@world
  signature={'edges':[list(e.vertices) for e in geometry.edges],'faces':[list(p.vertices) for p in geometry.polygons],'uv':[[list(x.uv) for x in uv.data] for uv in geometry.uv_layers],'weights':[[[g.group,g.weight] for g in v.groups] for v in geometry.vertices],'material_indices':[p.material_index for p in geometry.polygons]}
  o.data=o.data.copy()
  if name=='Cataphract_Helmet':
   original_world,tri=gk.world_mesh(o);assert np.max(np.abs(original_world-fit_points['original']))<1e-6
   for vertex,q in zip(o.data.vertices,fit_points['new']):vertex.co=world.inverted()@Vector(q)
  else:
   for vertex,original in zip(o.data.vertices,oldcoords):vertex.co=local@Vector(original)
   if o.data.shape_keys:
    for shape in o.data.shape_keys.key_blocks:
     for vertex,original in zip(shape.data,oldkeys[shape.name]):vertex.co=local@Vector(original)
  assert signature=={'edges':[list(e.vertices) for e in o.data.edges],'faces':[list(p.vertices) for p in o.data.polygons],'uv':[[list(x.uv) for x in uv.data] for uv in o.data.uv_layers],'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],'material_indices':[p.material_index for p in o.data.polygons]}
  newcoords=np.array([list(v.co) for v in o.data.vertices])
  if name in local_deltas:assert np.max(np.abs(newcoords-local_deltas[name]))<1e-6,(name,'fit differs between body variants')
  else:local_deltas[name]=newcoords.copy()
  part_rows.append({'object':name,'crown_affine_local_delta':[list(row) for row in local],'original_mesh_hash':meshes[name],'new_mesh_hash':c.mesh_hash(o),'original_coords':oldcoords,'original_shape_coords':oldkeys,'topology_uv_weights_material_indices_sha256':c.digest(signature)})
 bpy.context.view_layer.update();tree=gk.FrameTrees();after={'head_helmet_triangle_pairs':tree.overlap(head,helmet),'torso_helmet_triangle_pairs':tree.overlap(torso,helmet)}
 hv,ht=gk.world_mesh(helmet);hv=hv[np.unique(ht)]
 assert after['head_helmet_triangle_pairs']==0,(key,'new head penetration')
 assert after['torso_helmet_triangle_pairs']<=before['torso_helmet_triangle_pairs'],(key,'new torso penetration')
 assert all(c.mesh_hash(bpy.data.objects[n])==x for n,x in meshes.items() if n not in changed)
 assert all(c.material_hash(bpy.data.materials[n])==x for n,x in materials.items());assert c.rig_hash(rig)==rig_hash
 assert all(c.state(bpy.data.objects[n])==x for n,x in states.items())
 for m in bpy.data.materials:m.use_fake_user=True
 for a in bpy.data.actions:a.use_fake_user=True
 dest=W/f'Cataphract_{key.title()}_Smaller_Lower_Helmet_R85D.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 reports[key]={'source_scene':ref['scene'],'source_sha256':ref['sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'fit':fit_info,'plume_pivot_world':list(plume_pivot),'plume_world_delta':[list(row) for row in delta],'parts':part_rows,'head_bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()],'helmet_bounds':[hv.min(axis=0).tolist(),hv.max(axis=0).tolist()],'surface_diagnostics_before':before,'surface_diagnostics_after':after,'original_mesh_hashes':meshes,'original_material_hashes':materials,'original_object_states':states,'original_rig_hash':rig_hash,'scope':'Static fitting only: tapered smaller/lower crown with original mail seating protected; all plume shape keys follow crown. All other geometry, pose, fingers, full body armor, material details and equipment/object transforms untouched. Existing source cape unchanged. Not complete-action or in-game acceptance.'}
 print('## R85',key,'fit saved; contacts',before,after,'bounds',reports[key]['helmet_bounds'],flush=True)
(H/'scene_receipt.json').write_text(json.dumps({'status':'PROPOSED common smaller/lower original helmet on both outfits; visual review pending','author_feedback':'author_correction.json','variants':reports},indent=2)+'\n',encoding='utf-8')
