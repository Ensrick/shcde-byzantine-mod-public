"""Verify actual historical source bake before suggesting authored neck recovery."""
from pathlib import Path
import bpy,json,numpy as np,hashlib
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text());asset=R/'art/shared_humanoid/assets/Superhero_Male_FullBody.gltf';legacy=R/'art/hoplite/shared_spearman/shared_spearman.blend';uniform=R/'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=S['scene']);h=bpy.data.objects['CC0_Head_Only'];dst=np.array([p.co[:] for p in h.data.vertices]);
for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):dst[i]=p
used=sorted({i for p in h.data.polygons for i in p.vertices});raw_faces=[list(p.vertices) for p in h.data.polygons]
bpy.ops.wm.open_mainfile(filepath=str(uniform));uh=bpy.data.objects['CC0_Head_Only'];uv=np.array([p.co[:] for p in uh.data.vertices]);uniform_err=float(np.max(np.abs(uv-dst))) if uv.shape==dst.shape else None
bpy.ops.wm.open_mainfile(filepath=str(legacy));s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];oldh=bpy.data.objects['CC0_Head_Only'];oldh.name='Existing_Legacy_Head';before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(asset));fresh=[o for o in bpy.data.objects if o not in before];src=next(o for o in fresh if o.type=='MESH' and o.name.startswith('SuperHero_Male'))
# Reproduce shared_humanoid/build_shared bind_to_rig, then the exact armature-only
# freeze used by uniform_scale/build_candidate. No mesh or native file is saved.
src.parent=r;src.matrix_parent_inverse=oldh.matrix_parent_inverse.copy();src.matrix_basis=oldh.matrix_basis.copy()
for m in src.modifiers:
 if m.type=='ARMATURE':m.object=r;m.use_deform_preserve_volume=True
 else:m.show_viewport=False;m.show_render=False
bpy.context.view_layer.update();e=src.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();co=np.array([r.matrix_world.to_3x3()@v.co for v in me.vertices]);e.to_mesh_clear();k=KDTree(len(co))
for i,p in enumerate(co):k.insert(p,i)
k.balance();pairs=[(i,k.find(dst[i])[1],k.find(dst[i])[2]) for i in used];err=np.array([p[2] for p in pairs]);weights=[{src.vertex_groups[q.group].name:q.weight for q in p.groups} for p in src.data.vertices];coords_source=np.array([p.co[:] for p in src.data.vertices]);newids=[i for i,p in enumerate(coords_source) if 1.47<p[2]<1.535];newfaces=[p.index for p in src.data.polygons if any(i in newids for i in p.vertices) and all(coords_source[i,2]>1.46 for i in p.vertices)];newfaceids=sorted({i for p in src.data.polygons if p.index in newfaces for i in p.vertices})
out=dict(source_asset=str(asset),source_sha256=sha(asset),source_bin_sha256=sha(asset.with_suffix('.bin')),legacy_scene=str(legacy),legacy_sha256=sha(legacy),uniform_scene=str(uniform),uniform_sha256=sha(uniform),uniform_existing_head_max_coordinate_error=uniform_err,source_map='Actual source fullbody skinned by original unbaked shared_spearman standing rig, then legacy rig world linear scale baked exactly as uniform_scale builder.',recovery_correspondence=dict(count=len(pairs),min=float(err.min()),median=float(np.median(err)),max=float(err.max()),within_2um=int(np.sum(err<2e-6)),within_10um=int(np.sum(err<1e-5))),matches=pairs,neck_source_selection=dict(criterion='Actual original imported source bind Z1.47..1.535; polygons wholly above1.46; candidate region only, not all committed',new_vertices_count=len(newids),candidate_faces_count=len(newfaces),vertices=[dict(id=i,raw_original=coords_source[i].tolist(),raw_baked=co[i].tolist(),weights=weights[i]) for i in newfaceids],faces=[dict(id=p.index,vertices=list(p.vertices),material=p.material_index) for p in src.data.polygons if p.index in newfaces]),scope='Read-only recovery diagnostic; no native save or face mutation. Verify correspondence fully before integration.')
(H/'authored_neck_recovery_v2.json').write_text(json.dumps(out,indent=2));print('## source recovery',json.dumps({k:v for k,v in out.items() if k not in ['matches','neck_source_selection']}),flush=True);print('## source neck selection counts',len(newids),len(newfaces),len(newfaceids),flush=True)
