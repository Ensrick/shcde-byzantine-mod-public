"""Restore rear torso coverage, without restoring duplicate old sleeve tubes."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(own),str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import guard,gear_kit as gk,compare_preservation as cp,render_sprites as rs,game_team_tint
source=Path(bpy.data.filepath);fit=json.loads((source.parent/'fit.json').read_text());assert cp.sha_file(source)==fit['candidate_sha256'];reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];body=bpy.data.objects['Male_Peasant_Body'];guard.source_guard(rig,arm,reset)
body.data=body.data.copy();weights=[{body.vertex_groups[g.group].name:g.weight for g in v.groups} for v in body.data.vertices]
print('## R26 inherited jacket modifiers',[(m.name,m.type) for m in body.modifiers],flush=True)
for m in list(body.modifiers):
 if m.type in ['NODES','MASK']:body.modifiers.remove(m)
# R24 already has a face-trim node modifier. Compute source face IDs with
# topology-changing modifiers temporarily disabled, then retain those trims.
states=[(m,m.show_viewport) for m in body.modifiers if m.type!='ARMATURE']
for m,_ in states:m.show_viewport=False
bpy.context.view_layer.update();V,T=gk.world_mesh(body);assert len(V)==len(body.data.vertices)
for m,visible in states:m.show_viewport=visible
bpy.context.view_layer.update()
deleted=[];kept=[]
for p in body.data.polygons:
 # Rear torso only: front is already covered by chest armor. Remove sleeve
 # faces from the original jacket so only the new continuous arm remains.
 arm_weight=sum(sum(v for n,v in weights[i].items() if n.startswith(('upperarm_','lowerarm_','hand_','VG_ANAT_ARM_'))) for i in p.vertices)/len(p.vertices)
 centre=np.mean(V[list(p.vertices)],axis=0);hide=arm_weight>.65 or centre[1]<.025 or centre[2]<1.12
 (deleted if hide else kept).append(p.index)
assert len(kept)>100 and len(deleted)>100,(len(kept),len(deleted))
mask=body.data.attributes.new('R26_only_rear_torso','BOOLEAN','FACE');remove=set(deleted);mask.data.foreach_set('value',[p.index in remove for p in body.data.polygons]);ng=bpy.data.node_groups.new('R26 original rear torso coverage','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');ni=ng.nodes.new('NodeGroupInput');no=ng.nodes.new('NodeGroupOutput');attr=ng.nodes.new('GeometryNodeInputNamedAttribute');attr.data_type='BOOLEAN';attr.inputs['Name'].default_value=mask.name;delete=ng.nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE';ng.links.new(ni.outputs[0],delete.inputs['Geometry']);ng.links.new(attr.outputs['Attribute'],delete.inputs['Selection']);ng.links.new(delete.outputs[0],no.inputs[0]);body.modifiers.new('R26 rear torso only, old sleeves hidden','NODES').node_group=ng;body.hide_render=False;body.hide_set(False)
guard.source_guard(rig,arm,reset);candidate=out/'Lord_R26_Original_Arms_Bound.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);fit.update(source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate));(out/'fit.json').write_text(json.dumps(fit,indent=2));(out/'coverage.json').write_text(json.dumps(dict(candidate_sha256=fit['candidate_sha256'],restored='Original jacket rear torso faces, source mesh/weights/materials unchanged; old sleeves and covered front hidden by static face mask',kept_faces=len(kept),hidden_faces=len(deleted),rendered_materials=[m.name if m else None for m in body.data.materials],author_review_pending=True),indent=2))
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',(0,-4,.1)),('quarter',(3,-4,.1)),('left_side',(4,0,.1))]:
 cam=gk.ensure_camera('R26 covered original arms '+name);target=Vector((0,-.05,1.12));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.23;gk.render_png(cam,out/(name+'.png'),(800,800));print('## R26 covered model view',name,flush=True)
for side in ['l','r']:
 cam=gk.ensure_camera('R26 covered original wrist '+side);from mathutils import Matrix
 target=(rig.matrix_world@rig.pose.bones['hand_'+side].matrix@Matrix(fit['palms'][side]['local'])).translation;cam.location=target+Vector((3,-4,.7) if side=='l' else (-3,-4,.7));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.46;gk.render_png(cam,out/('wrist_'+side+'.png'),(800,800));print('## R26 covered wrist view',side,flush=True)
