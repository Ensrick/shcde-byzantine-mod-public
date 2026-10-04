"""Source-relative helmet fit in the real head frame; no mesh/pose edits."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((HERE.parent/'design_r5/manifest.json').read_text());p=Path(m['candidate'])
assert sha(p)==m['candidate_sha256']=='8f3594dbef1bd6be0f8232fcdea7e982a713810a068335694393e91658a36b85'
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
measure=json.loads((HERE.parent/'design_r6/measurements.json').read_text());F=Matrix(measure['anatomical_head_frame']);region=measure['scalp_region']
lo,hi=(Vector(x) for x in region['bounds']);eye=Vector(region['eye_center'])
width=hi.x-lo.x+.032;depth=hi.y-lo.y+.026
helmet_measure=measure['Mameluke_Seljuk_Eagle_Helmet'];hlo,hhi=(Vector(x) for x in helmet_measure['bounds'])
original=bpy.data.objects['Mameluke_Seljuk_Eagle_Helmet'];original_name=original.name
original_world,_=gk.world_mesh(original)
# Mail flares at its bottom. Fit the crown/brow band, not its widest skirt.
band=original_world[(original_world[:,2]>2.11)&(original_world[:,2]<2.20)]
band_width=float(np.ptp(band[:,0]));assert len(band)>1000
uniform_scale=.88
scales=Vector((uniform_scale,)*3)
original_mesh=original.data;original_co=np.array([v.co[:] for v in original.data.vertices])
old_matrices={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
old_poses={o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
new=original.copy();new.name='Mameluke_Seljuk_Helmet_Uniform_Head_Fit_R7';bpy.context.scene.collection.objects.link(new)
# Recorded source eye-window/brow anchor, separate from the mesh's full bounds
# (mail skirt and point are not the skull). Original material/mesh retained.
source_anchor=Vector((0,-.331,2.15))
target_anchor=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2+.014,eye.z+.018))
new.matrix_world=F @ Matrix.Translation(target_anchor) @ Matrix.Diagonal((*scales,1)) @ Matrix.Translation(-source_anchor) @ original.matrix_world
new.hide_render=False;new.hide_set(False);original.hide_render=True;original.hide_set(True);bpy.context.view_layer.update()
for name,world in old_matrices.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,world)<1e-6,name
assert new.data==original_mesh and np.array_equal(original_co,np.array([v.co[:] for v in new.data.vertices]))
head=gk.world_bvh(bpy.data.objects['CC0_Head_Only'])
contacts=len(head.overlap(gk.world_bvh(new)))
co,_=gk.world_mesh(new);inv=np.array(F.inverted());local=co@inv[:3,:3].T+inv[:3,3]
(HERE/'_work').mkdir(exist_ok=True);candidate=HERE/'_work/Mameluke_Uniform_Helmet_R7.blend'
new_name=new.name
relative=new.matrix_world.to_3x3() @ original.matrix_world.to_3x3().inverted()
singular_values=np.linalg.svd(np.array(relative),compute_uv=False)
assert np.max(np.abs(singular_values-uniform_scale))<1e-6
assert np.linalg.det(np.array(relative))>0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
new=bpy.data.objects[new_name];original=bpy.data.objects[original_name]
assert new.data==original.data and not new.hide_render and original.hide_render
for name,world in old_matrices.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,world)<1e-6,name
assert old_poses=={o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
manifest={'source':str(p),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,
          'active_helmet':new.name,'original_helmet':original.name,'selected_scalp_vertices':region['vertices'],
          'source_crown_brow_band_vertices':len(band),'source_crown_brow_band_width_m':band_width,
          'source_width_depth_height_m':list(hhi-hlo),'new_head_frame_width_depth_height_m':list(local.max(0)-local.min(0)),
          'uniform_scale':uniform_scale,'proportion_check_singular_values':singular_values.tolist(),'scales_width_depth_height':list(scales),'source_brow_anchor_world':list(source_anchor),'target_anchor_head_frame':list(target_anchor),
          'original_object_transforms_preserved':len(old_matrices),'helmet_mesh_uv_materials_shared_unchanged':True,'rig_poses_preserved':True,
          'original_head_helmet_triangle_pairs':measure['original_helmet_head_triangle_pairs'],'new_head_helmet_triangle_pairs':contacts,
          'coverage':'Saved static helmet fit and front/side/rear/quarter review. Contact counts are diagnostic, not a full animation or eye-clearance certificate.',
          'author_review':'pending','installed':False}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved smaller helmet',json.dumps(manifest),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b')
# Compare with the last rejected R6 fit, retaining its mesh/texture data.
previous=original.copy();previous.name='R6_Rejected_Proportion_Comparison';bpy.context.scene.collection.objects.link(previous)
r6=json.loads((HERE.parent/'design_r6/manifest.json').read_text())
r6_s=Vector(r6['scales_width_depth_height']);r6_a=Vector(r6['target_anchor_head_frame'])
previous.matrix_world=F @ Matrix.Translation(r6_a) @ Matrix.Diagonal((*r6_s,1)) @ Matrix.Translation(-source_anchor) @ original.matrix_world
previous.hide_set(False);original.hide_render=True
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_Head_Fit_Review');receipt=[]
for state,views in [('before',[('front',(0,1,-.08)),('side',(-1,0,-.08))]),
                    ('after',[('front',(0,1,-.08)),('side',(-1,0,-.08)),('rear',(0,-1,-.08)),('quarter',(-.6,1,-.08))])]:
    previous.hide_render=state!='before';new.hide_render=state!='after';original.hide_render=True
    for view,d in views:
        gk.aim_camera(cam,Vector((0,-.33,2.20)),Vector(d).normalized(),.80)
        path=HERE/'review'/f'helmet_{state}_{view}.png'
        if state!='before' or not path.exists():gk.render_png(cam,path,(650,700))
        receipt.append({'state':state,'view':view,'path':str(path),'sha256':sha(path)});print('## rendered',state,view,flush=True)
(HERE/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':candidate_sha,'views':receipt},indent=2))
