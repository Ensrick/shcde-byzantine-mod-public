"""Export authored source neck topology, skin, UVs and bake provenance read-only."""
from pathlib import Path
import bpy,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text());asset=R/'art/shared_humanoid/assets/Superhero_Male_FullBody.gltf';legacy=R/'art/hoplite/shared_spearman/shared_spearman.blend'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=S['scene']);h=bpy.data.objects['CC0_Head_Only'];dst=np.array([p.co[:] for p in h.data.vertices]);
for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):dst[i]=p
old_faces=[tuple(p.vertices) for p in h.data.polygons];old_uvs={uv.name:[list(x.uv) for x in uv.data] for uv in h.data.uv_layers};old_groups=[{h.vertex_groups[q.group].name:q.weight for q in v.groups} for v in h.data.vertices]
bpy.ops.wm.open_mainfile(filepath=str(legacy));s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];oldh=bpy.data.objects['CC0_Head_Only'];oldh.name='Legacy_Retained_Head';before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(asset));fresh=[o for o in bpy.data.objects if o not in before];src=next(o for o in fresh if o.type=='MESH' and o.name.startswith('SuperHero_Male'));me=src.data;raw=np.array([v.co[:] for v in me.vertices]);
src.parent=r;src.matrix_parent_inverse=oldh.matrix_parent_inverse.copy();src.matrix_basis=oldh.matrix_basis.copy()
for m in src.modifiers:
 if m.type=='ARMATURE':m.object=r;m.use_deform_preserve_volume=True
 else:m.show_viewport=False;m.show_render=False
bpy.context.view_layer.update();e=src.evaluated_get(bpy.context.evaluated_depsgraph_get());em=e.to_mesh();co=np.array([r.matrix_world.to_3x3()@v.co for v in em.vertices]);e.to_mesh_clear()
# The original retain_head_only uses BMesh vertex deletion, preserving retained
# vertex order. Verify that order against every actual vertex and polygon/UV.
retained=[i for i,p in enumerate(raw) if p[2]>=1.535];assert len(retained)==len(dst),(len(retained),len(dst));maxerr=float(np.max(np.abs(co[retained]-dst)));assert maxerr<1e-7,maxerr
source_to_existing={i:j for j,i in enumerate(retained)};existing_source_faces=[p for p in me.polygons if all(i in source_to_existing for i in p.vertices)];assert [tuple(source_to_existing[i] for i in p.vertices) for p in existing_source_faces]==old_faces,'Topology order differs'
uv_err={}
for uv in me.uv_layers:
 if uv.name not in old_uvs:continue
 srcuv=np.array([uv.data[l].uv[:] for p in existing_source_faces for l in p.loop_indices]);uv_err[uv.name]=float(np.max(np.abs(srcuv-np.array(old_uvs[uv.name]))));assert uv_err[uv.name]<1e-7,uv_err
bone_groups={b.name for b in r.data.bones};weight_err=max(abs(old_groups[j].get(n,0)-{src.vertex_groups[q.group].name:q.weight for q in me.vertices[i].groups}.get(n,0)) for j,i in enumerate(retained) for n in (set(old_groups[j])|{src.vertex_groups[q.group].name for q in me.vertices[i].groups}) & bone_groups);assert weight_err<1e-7,weight_err
# Include source triangles down to1.45 so the assembly owner can compare bounded
# natural-source depths without inventing a tube or deforming surviving skin.
faces=[p for p in me.polygons if all(raw[i,2]>=1.45 for i in p.vertices) and any(raw[i,2]<1.535 for i in p.vertices)];ids=sorted({i for p in faces for i in p.vertices});vertices=[dict(id=i,original=raw[i].tolist(),baked=co[i].tolist(),weights={src.vertex_groups[q.group].name:q.weight for q in me.vertices[i].groups}) for i in ids]
attrs={}
for a in me.color_attributes:
 vals=[]
 for p in faces:
  idxs=p.loop_indices if a.domain=='CORNER' else p.vertices
  vals.append([list(a.data[i].color) for i in idxs])
 attrs[a.name]=dict(domain=a.domain,data_type=a.data_type,faces=vals)
face_rows=[dict(id=p.index,vertices=list(p.vertices),material=p.material_index,smooth=p.use_smooth,min_source_z=float(raw[list(p.vertices),2].min()),loops=list(p.loop_indices),uv={uv.name:[list(uv.data[l].uv) for l in p.loop_indices] for uv in me.uv_layers}) for p in faces]
payload=dict(schema='original_cc0_neck_append_v1',source_asset=str(asset),source_sha256=sha(asset),source_bin_sha256=sha(asset.with_suffix('.bin')),legacy_scene=str(legacy),legacy_sha256=sha(legacy),r92_source_scene=S['scene'],r92_sha256=S['scene_sha256'],bake=dict(armature_world=np.array(r.matrix_world).tolist(),skin_object_basis=np.array(src.matrix_basis).tolist(),parent_inverse=np.array(src.matrix_parent_inverse).tolist(),rest={b.name:np.array(b.matrix_local).tolist() for b in r.data.bones},pose={b.name:np.array(b.matrix).tolist() for b in r.pose.bones},preserve_volume=True,operation='Native Blender source skin evaluation; raw baked coords use legacy rig world linear transform, without its ground translation. Matches existing uniform-scene head exactly.'),validation=dict(vertex_count=len(dst),face_count=len(old_faces),exact_topology_order=True,max_coordinate_error=maxerr,uv_max_errors=uv_err,max_weight_error=weight_err),existing_to_source=retained,existing_coords=dst.tolist(),vertices=vertices,faces=face_rows,color_attributes=attrs,uv_layers=[uv.name for uv in me.uv_layers],source_floor_available=1.45,scope='Actual authored source faces only. Candidate source floor is chosen by assembly owner. Every existing native vertex/face/UV/weight must remain preserved after append. No native save.')
(H/'original_neck_payload.json').write_text(json.dumps(payload,separators=(',',':')));print('## original complete recovery payload',json.dumps(payload['validation']),len(ids),len(faces),list(attrs),flush=True)
