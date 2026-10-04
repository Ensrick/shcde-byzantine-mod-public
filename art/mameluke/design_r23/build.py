"""Darken only the active fitted waist sash, from frozen R22."""
import bpy,json,hashlib,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
base=json.loads((H.parent/'design_r22/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));ob=bpy.data.objects['Mameluke_Fitted_Tapered_Sash_R4'];old=ob.material_slots[0].material
assert not ob.hide_render and len(ob.data.vertices)==4752 and len(ob.data.polygons)==4608
# First prove the existing visible region without altering the checkpoint.
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
proof=old.copy();proof.name='Temporary R23 sash selection';nt=proof.node_tree;em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(.02,1,.02,1);out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');nt.links.new(em.outputs[0],out.inputs['Surface']);ob.material_slots[0].material=proof
cam=gk.ensure_camera('Mameluke_R23_Sash_Proof');gk.aim_camera(cam,Vector((0,-.35,1.82)),Vector((-.6,1,-.08)).normalized(),1.9);review=H/'review';review.mkdir(exist_ok=True);gk.render_png(cam,review/'sash_selection.png',(600,700))
# Reload before applying the bounded material edit; no review edits persist.
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;ob=bpy.data.objects['Mameluke_Fitted_Tapered_Sash_R4']
old=ob.material_slots[0].material;mat=old.copy();mat.name='Mameluke_Deeper_Woven_Sash_Team_R23';nt=mat.node_tree;grain=nt.nodes['Mix (Legacy)'];original_blend=grain.blend_type
bs=nt.nodes['Principled BSDF'];previous=bs.inputs['Base Color'].links[0].from_socket
depth=nt.nodes.new('ShaderNodeMixRGB');depth.name='Sash team depth R23';depth.label='Darker sash: 68% linear albedo';depth.blend_type='MULTIPLY';depth.inputs[0].default_value=1;depth.inputs[2].default_value=(.68,.68,.68,1);nt.links.new(previous,depth.inputs[1]);nt.links.new(depth.outputs[0],bs.inputs['Base Color'])
ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r23/Mameluke_Deeper_Team_Sash_R23.blend');dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'source':str(src),'source_sha256':base['candidate_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'changed_object':ob.name,'original_material':old.name,'changed_material':mat.name,'selected_vertices':4752,'selected_faces':4608,'original_grain_node':'Mix (Legacy)','grain_blend_before':original_blend,'grain_blend_after':grain.blend_type,'depth_node':depth.name,'linear_depth_multiplier':.68,'team_color_node':'SHCDE_Team_Color','scope':'Active sash material only. Fixed depth multiplier darkens every team tint. Original fabric grain, geometry, folds, UVs, bump, roughness and other equipment unchanged.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));assert sha(src)==base['candidate_sha256'];print('## R23 saved',m['candidate_sha256'],flush=True)
