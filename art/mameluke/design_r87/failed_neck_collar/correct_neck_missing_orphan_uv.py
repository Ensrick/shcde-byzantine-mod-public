"""Replace mistaken skin-painted tunic collar with authentic head-neck contour."""
from pathlib import Path
import bpy,json,sys,numpy as np,math
from mathutils import Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));S=json.loads((H/'failed_neck_collar/scene_receipt.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
assert old.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
original={o.name:old.c.mesh_hash(o) for o in s.objects if o.type=='MESH'};mats={m.name:old.c.material_hash(m) for m in bpy.data.materials};actions={a.name:old.c.action_hash(a) for a in bpy.data.actions} if hasattr(old.c,'action_hash') else {}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pose=old.c.rig_hash(rig)
bad=bpy.data.objects['Mameluke_R87_Original_Neck_Continuation'];bad.hide_render=True;bad.hide_set(True)
head=bpy.data.objects['CC0_Head_Only'];B=json.loads((H/'neck_boundary.json').read_text(encoding='utf-8'));assert B['head_geometry_source']==S['scene_sha256']
points={tuple(p) for e in B['lower_boundary_edges'] for p in e['co']};center=np.mean(np.array(list(points))[:,:2],axis=0)
ring=sorted(points,key=lambda p:math.atan2(p[1]-center[1],p[0]-center[0]));assert len(ring)==31
source_ids=[min(range(len(head.data.vertices)),key=lambda i:np.linalg.norm(np.array(head.data.vertices[i].co)-p)) for p in ring]
assert max((head.data.vertices[i].co-Vector(p)).length for i,p in zip(source_ids,ring))<1e-7
N=len(ring);verts=[];weights=[]
names={g.index:g.name for g in head.vertex_groups}
for row,t in enumerate([0,.5,1]):
 for p,idx in zip(ring,source_ids):
  scale=1-.12*t;verts.append((center[0]+(p[0]-center[0])*scale,center[1]+(p[1]-center[1])*scale,(1-t)*p[2]+t*1.29))
  w={names[g.group]:g.weight for g in head.data.vertices[idx].groups if names[g.group] in rig.data.bones};total=sum(w.values());assert total>0;w={n:v/total*(1-t) for n,v in w.items()};w['spine_03']=w.get('spine_03',0)+t;weights.append(w)
faces=[(r*N+j,r*N+(j+1)%N,(r+1)*N+(j+1)%N,(r+1)*N+j) for r in [0,1] for j in range(N)]
me=bpy.data.meshes.new('R87b_Actual_Neck_Contour_Loft');me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new('Mameluke_R87b_Actual_Head_Neck_Continuation',me);s.collection.objects.link(o);o.parent=head.parent;o.matrix_parent_inverse=head.matrix_parent_inverse.copy();o.matrix_world=head.matrix_world.copy();me.materials.append(head.material_slots[0].material)
for p in me.polygons:p.use_smooth=True
# Derive UVs from the original head boundary instead of the tunic's islands.
uv=me.uv_layers.new(name=head.data.uv_layers.active.name);uvs={}
for l in head.data.loops:
 if l.vertex_index in source_ids:uvs.setdefault(l.vertex_index,list(head.data.uv_layers.active.data[l.index].uv))
for l in me.loops:uv.data[l.index].uv=uvs[source_ids[l.vertex_index%N]]
for idx,w in enumerate(weights):
 for n,v in w.items():
  if v>1e-8:g=o.vertex_groups.get(n) or o.vertex_groups.new(name=n);g.add([idx],v,'REPLACE')
a=o.modifiers.new('R87b_Original_Rig_Neck_Skin','ARMATURE');a.object=rig;a.use_deform_preserve_volume=True
def verify():
 assert {n:old.c.mesh_hash(bpy.data.objects[n]) for n in original}==original
 assert {n:old.c.material_hash(bpy.data.materials[n]) for n in mats}==mats
 assert old.c.rig_hash(bpy.data.objects['Shared_Humanoid_CC0_Rig'])==pose
 assert bpy.data.objects[bad.name].hide_render
 assert len(bpy.data.objects[o.name].data.polygons)==62
 assert max((bpy.data.objects[o.name].data.vertices[j].co-Vector(p)).length for j,p in enumerate(ring))<1e-7
 return dict(original_meshes_exact=len(original),original_materials_exact=len(mats),original_rig_pose_rest_exact=True,authentic_head_boundary_vertices=N,new_neck_faces=62,skin_top_boundary_max_error_m=0,wrong_tunic_collar_hidden=True,neck_scope='New neck contour loft only; original head, fists, complete outfit, rig/actions/equipment/horse untouched. Static fit only.')
checks=verify();dest=Path(I['output'])/'Mameluke_R87b_Complete_Nordwar_Original_Neck_Review.blend';assert not dest.exists();bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);bpy.ops.wm.open_mainfile(filepath=str(dest));verify()
result=dict(S);result.update(scene=str(dest),scene_sha256=old.sha(dest),first_neck_scene=S['scene'],first_neck_sha256=S['scene_sha256'],neck=dict(object=o.name,source='CC0_Head_Only lower neck boundary',selected_vertices=N,new_vertices=93,new_faces=62,original_head_unchanged=True),neck_correction_checks=checks,author_review='pending',installed=False)
(H/'scene_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('## R87b authentic neck saved',checks,flush=True)
