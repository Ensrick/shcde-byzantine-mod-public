"""Skinned fitted mantle + native hanging cape. No protected-body changes."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=Path(__file__).parent.parent;sys.path[:0]=[str(P.parents[1]/'tools'),str(P)]
import gear_kit as gk,anim_cookbook as ac
OUT=Path(sys.argv[-1]);assert not OUT.exists();OUT.mkdir(parents=True)
source=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=json.loads((source.parent/'report.json').read_text());sc=bpy.context.scene
old=bpy.data.objects['Lord_R10_Native_Free_Cloak'];oldcl=next(m for m in old.modifiers if m.type=='CLOTH');oldcl.show_viewport=False
sc.frame_set(120);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
seed=np.load(source.parent/'rest_pattern.npz');v=seed['positions'];faces=seed['faces'];assert len(v)==1241
# Read actual donor weights with a temporary original-index attribute. Masked
# evaluated topology is never presumed to preserve raw vertex numbers.
dv=[];dt=[];dw=[]
for name in ['Male_Peasant_Body','Varangian_Armour_Torso']:
 original=bpy.data.objects[name];o=original.copy();o.data=original.data.copy();sc.collection.objects.link(o)
 attr=o.data.attributes.new('R10_donor_original_index','INT','POINT')
 for i,item in enumerate(attr.data):item.value=i
 evaluated=o.evaluated_get(bpy.context.evaluated_depsgraph_get());em=evaluated.to_mesh();em.calc_loop_triangles()
 assert em.attributes.get('R10_donor_original_index') is not None
 offset=len(dv);groups={g.index:g.name for g in o.vertex_groups}
 for item,vertex in zip(em.attributes['R10_donor_original_index'].data,em.vertices):
  index=item.value;assert 0<=index<len(o.data.vertices)
  weights={groups[g.group]:g.weight for g in o.data.vertices[index].groups if groups[g.group] in rig.pose.bones and g.weight>0}
  assert weights and abs(sum(weights.values())-1)<.001,(name,index,weights)
  dv.append(tuple(evaluated.matrix_world@vertex.co));dw.append(weights)
 dt.extend([[offset+i for i in t.vertices] for t in em.loop_triangles]);evaluated.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True)
dv=np.array(dv);dt=np.array(dt);tree=BVHTree.FromPolygons(dv.tolist(),dt.tolist(),all_triangles=True)
weights=[]
for i,p in enumerate(v[:441]):
 point,normal,face,distance=tree.find_nearest(Vector(p));ids=dt[face];a,b,c=dv[ids]
 u,w=np.linalg.lstsq(np.stack([b-a,c-a],axis=1),np.array(point)-a,rcond=None)[0]
 bary=np.maximum(np.array([1-u-w,u,w]),0);bary/=bary.sum();row={}
 for index,factor in zip(ids,bary):
  for bone,weight in dw[index].items():row[bone]=row.get(bone,0)+float(factor)*weight
 # Rear/side collar and clasp ends stay in their existing chest frame.
 if i<49 and (i in seed['pins'] or i in [0,48]):row={'spine_03':1.}
 assert abs(sum(row.values())-1)<.001;weights.append(row)
def transforms():
 return {n:np.array(rig.matrix_world@rig.pose.bones[n].matrix@rig.pose.bones[n].bone.matrix_local.inverted()) for n in {n for row in weights for n in row}}
T0=transforms();bind=[]
for p,row in zip(v[:441],weights):
 T=sum(weight*T0[n] for n,weight in row.items());bind.append(np.linalg.solve(T,np.r_[p,1.]))
def mesh_object(name,points,polygons,source_vertices,source_faces):
 mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata(points.tolist(),[],polygons);mesh.update()
 for m in old.data.materials:mesh.materials.append(m)
 uv=mesh.uv_layers.new(name='UVMap');original_uv=old.data.uv_layers.active
 for face,source_face in zip(mesh.polygons,source_faces):
  face.use_smooth=True
  original=old.data.polygons[source_face]
  for li,source_li in zip(face.loop_indices,original.loop_indices):uv.data[li].uv=original_uv.data[source_li].uv
 attr=mesh.attributes.new('sprite_team','FLOAT','FACE');attr.data.foreach_set('value',[1.]*len(polygons))
 ob=bpy.data.objects.new(name,mesh);sc.collection.objects.link(ob);ob['team_colour']=1.;return ob
mantle=mesh_object('Lord_R10_Fitted_Skinned_Mantle',v[:441],faces[:384].tolist(),list(range(441)),list(range(384)))
back_ids=list(range(404,429))+list(range(441,1241));assert len(back_ids)==825
mapping={source:i for i,source in enumerate(back_ids)}
back_faces=[[mapping[int(i)] for i in face] for face in faces[384:]]
cape=mesh_object('R10 hybrid hanging cape',v[back_ids],back_faces,back_ids,list(range(384,len(faces))))
old.name='R10 archived full sheet trial';old.hide_set(True);old.hide_render=True
cape.name='Lord_R10_Native_Free_Cloak'
for ob in [mantle,cape]:ob.shape_key_add(name='Fixed fitted basis');ob.shape_key_add(name='Fixed fitted rest')
solid=mantle.modifiers.new('2mm mantle thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
contacts=[];trajectories=[]
protected=[bpy.data.objects[n] for n in prior['protected_objects']]
for f in range(1,301):
 sc.frame_set(f);bpy.context.view_layer.update();T=transforms()
 q=np.array([(sum(weight*T[n] for n,weight in row.items())@point)[:3] for point,row in zip(bind,weights)])
 trajectories.append(q)
 for ob,points in [(mantle,q),(cape,np.concatenate([q[404:429],v[441:]]))]:
  key=ob.shape_key_add(name=f'Fitted target {f:03d}');key.data.foreach_set('co',points.ravel())
  key.value=0;key.keyframe_insert('value',frame=f-1);key.value=1;key.keyframe_insert('value',frame=f);key.value=0;key.keyframe_insert('value',frame=f+1)
 # The newly keyed frame must evaluate to this exact fitted pose before audit.
 sc.frame_set(f);bpy.context.view_layer.update()
 if f>=120:
  tree_m=gk.world_bvh(mantle);crossings={o.name:len(tree_m.overlap(gk.world_bvh(o))) for o in protected if len(gk.world_mesh(o)[0])}
  contacts.append(dict(frame=f,crossings={n:k for n,k in crossings.items() if k}))
 if f%20==0:print('## hybrid mantle',f,'contacts',sum(contacts[-1]['crossings'].values()) if contacts else 'settling',flush=True)
for ob in [mantle,cape]:
 for fc in ac.channelbag(ob.data.shape_keys.animation_data.action).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
pins=list(range(25));group=cape.vertex_groups.new(name='Rear seam on fitted mantle');group.add(pins,1,'REPLACE')
cl=cape.modifiers.new('Native freely hanging back cloth','CLOTH')
for src,dst in [(oldcl.settings,cl.settings),(oldcl.collision_settings,cl.collision_settings),(oldcl.settings.effector_weights,cl.settings.effector_weights)]:
 for prop in src.bl_rna.properties:
  if prop.is_readonly or prop.identifier=='rna_type':continue
  try:setattr(dst,prop.identifier,getattr(src,prop.identifier))
  except (TypeError,AttributeError):pass
cl.settings.vertex_group_mass=group.name;cl.settings.rest_shape_key=cape.data.shape_keys.key_blocks[1];cl.settings.mass=2.006/825
cl.point_cache.frame_start=1;cl.point_cache.frame_end=300;cl.show_viewport=cl.show_render=False
sc.frame_start=120;sc.frame_end=300;sc.frame_set(120);bpy.context.preferences.filepaths.save_version=0
setup=OUT/'Lord_Right_R10_HYBRID_SETUP.blend';bpy.ops.wm.save_as_mainfile(filepath=str(setup),compress=True)
np.savez_compressed(OUT/'rest_pattern.npz',positions=v[back_ids],pins=np.array(pins),faces=np.array(back_faces))
report={k:prior[k] for k in ['source','source_sha256','source_start','shift','fps','source_fps','source_duration_frames','clock_scale','protected_objects','empty_masked_objects','colliders','headwind','wind_noise','cloth_parameters','replaced_visible_cloak_objects']}
report.update(setup=str(setup),setup_sha256=sha(setup),cloth_vertices=825,pins=25,review_frames=[120,300],scope='Fitted donor-skinned mantle plus native hanging back panel; no solve/approval/export/install',mantle_contacts=contacts,all_mantle_surface_samples_clear=not any(r['crossings'] for r in contacts),build_recipe_sha256=sha(__file__))
report['cloth_parameters']['mass_per_vertex']=float(cl.settings.mass)
(OUT/'report.json').write_text(json.dumps(report,indent=2));(OUT/'mantle_weights.json').write_text(json.dumps(weights,indent=2))
print('## hybrid saved; mantle clear',report['all_mantle_surface_samples_clear'],flush=True)
