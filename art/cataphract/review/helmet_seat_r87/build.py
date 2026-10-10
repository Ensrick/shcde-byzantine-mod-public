"""Original helmet as head: similarity transform only, no crown or plume reshape."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
scale_rec=json.loads((R/'art/cataphract/review/full_body_original_helmet_r84/scene_receipt.json').read_text(encoding='utf-8'))
sources={'lamellar':{'scene':'art/cataphract/review/shield_elbow_r81/_work/Cataphract_Shield_Elbow_R81_Static.blend','sha256':'0aa9b3c2f1b3a2b1cbab54b05f1875a5512be22b4e6e2ddbd0751c7cd7a8a9c1'},'scale':{'scene':scale_rec['scene'],'sha256':scale_rec['scene_sha256']}}
changed=['Cataphract_Helmet','Cataphract_Plume'];reports={};local_deltas={}
pivot=Vector((-.002,-.38,2.24));size=.85;lower=.075;back=.02
delta=Matrix.Translation((0,back,-lower))@Matrix.Translation(pivot)@Matrix.Scale(size,4)@Matrix.Translation(-pivot)
def similarity(original,current):
 original=np.asarray(original);current=np.asarray(current);a=original-original[0];b=current-current[0]
 old=np.linalg.norm(a,axis=1);new=np.linalg.norm(b,axis=1);good=old>1e-6;ratio=new[good]/old[good]
 error=float(np.max(np.abs(ratio-size)));absolute=float(np.max(np.abs(new-old*size)))
 # Blender coordinates are float32. Use absolute distance error, not a relative
 # ratio on tiny submillimeter crest vertices; 2 micrometers is the hard bound.
 assert absolute<2e-6,('Non-proportional shape',absolute)
 # Full centered Gram comparison also rejects angle/shear changes.
 err=float(np.max(np.abs((b@b.T)-(a@a.T)*size**2)));assert err<1e-6,('Angles distorted',err)
 return {'radial_ratio_error_max':error,'radial_distance_error_max_m':absolute,'absolute_tolerance_m':2e-6,'gram_error_max':err,'samples':len(original),'scale':size}
for key,ref in sources.items():
 source=R/ref['scene'];assert c.sha(source)==ref['sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};materials={m.name:c.material_hash(m) for m in bpy.data.materials};states={o.name:c.state(o) for o in scene.objects};rig_hash=c.rig_hash(rig)
 head=bpy.data.objects['CC0_Head_Only'];helmet=bpy.data.objects[changed[0]];torso=bpy.data.objects['Cataphract_R83_Full_Original_Torso' if key=='scale' else 'Cataphract_Varangian_Torso_R1']
 tree=gk.FrameTrees();before={'hidden_head_helmet_pairs':tree.overlap(head,helmet),'mail_torso_pairs':tree.overlap(torso,helmet)};part_rows=[]
 for name in changed:
  o=bpy.data.objects[name];assert not o.hide_render
  oldcoords=[list(v.co) for v in o.data.vertices];oldkeys={k.name:[list(v.co) for v in k.data] for k in o.data.shape_keys.key_blocks} if o.data.shape_keys else {}
  keyvalues={k.name:k.value for k in o.data.shape_keys.key_blocks} if o.data.shape_keys else {}
  world=o.matrix_world.copy();local=world.inverted()@delta@world;o.data=o.data.copy()
  for vertex,original in zip(o.data.vertices,oldcoords):vertex.co=local@Vector(original)
  if o.data.shape_keys:
   for shape in o.data.shape_keys.key_blocks:
    for vertex,original in zip(shape.data,oldkeys[shape.name]):vertex.co=local@Vector(original)
  newcoords=np.array([list(v.co) for v in o.data.vertices]);oldworld=[list(world@Vector(v)) for v in oldcoords];newworld=[list(world@v.co) for v in o.data.vertices]
  proof=similarity(oldworld,newworld);keyproof={}
  if o.data.shape_keys:
   assert keyvalues=={k.name:k.value for k in o.data.shape_keys.key_blocks}
   for shape in o.data.shape_keys.key_blocks:keyproof[shape.name]=similarity([list(world@Vector(v)) for v in oldkeys[shape.name]],[list(world@v.co) for v in shape.data])
  if name in local_deltas:assert np.max(np.abs(newcoords-local_deltas[name]))<1e-6
  else:local_deltas[name]=newcoords.copy()
  signature={'edges':[list(e.vertices) for e in o.data.edges],'faces':[list(p.vertices) for p in o.data.polygons],'uv':[[list(v.uv) for v in u.data] for u in o.data.uv_layers],'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],'materials':[p.material_index for p in o.data.polygons]}
  part_rows.append({'object':name,'original_mesh_hash':meshes[name],'new_mesh_hash':c.mesh_hash(o),'original_coords':oldcoords,'original_shape_coords':oldkeys,'shape_key_values':keyvalues,'world_similarity':proof,'shape_key_similarity':keyproof,'topology_uv_weights_material_indices_sha256':c.digest(signature)})
 head.hide_render=True;head.hide_set(True);bpy.context.view_layer.update();tree=gk.FrameTrees();after={'hidden_head_helmet_pairs':tree.overlap(head,helmet),'mail_torso_pairs':tree.overlap(torso,helmet)}
 assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in meshes.items() if n not in changed)
 assert all(c.material_hash(bpy.data.materials[n])==v for n,v in materials.items());assert c.rig_hash(rig)==rig_hash
 assert all(c.state(bpy.data.objects[n])==v for n,v in states.items() if n!='CC0_Head_Only')
 for m in bpy.data.materials:m.use_fake_user=True
 for a in bpy.data.actions:a.use_fake_user=True
 dest=W/f'Cataphract_{key.title()}_Original_Proportions_Helmet_R87.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 reports[key]={'source_scene':ref['scene'],'source_sha256':ref['sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'uniform_scale':size,'lower_m':lower,'pivot_world':list(pivot),'world_delta':[list(v) for v in delta],'parts':part_rows,'hidden_original_head':'CC0_Head_Only','head_geometry_preserved':True,'surface_diagnostics_before':before,'surface_diagnostics_after':after,'original_mesh_hashes':meshes,'original_material_hashes':materials,'original_object_states':states,'original_rig_hash':rig_hash,'scope':'Uniform85% similarity and75mm downward placement, original design/plume shapes preserved; original head hidden per author. Static preview only, original source motion/cape untouched, no export/install/author acceptance.'};print('## R87 saved',key,before,after,flush=True)
(H/'scene_receipt.json').write_text(json.dumps({'status':'PROPOSED original proportions, original head hidden per author','variants':reports},indent=2)+'\n',encoding='utf-8')
