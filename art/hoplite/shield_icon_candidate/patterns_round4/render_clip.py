"""Actual atlas rendering: reconstructed vector patterns, unchanged team field."""
import sys,importlib.util,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[1];sys.path.insert(0,str(HERE))
from decal import *
spec=importlib.util.spec_from_file_location('reference_atlas',HOPLITE/'review/tools/atlas_clip.py');clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)
DETAIL='--shield-close' in sys.argv
if DETAIL:sys.argv.remove('--shield-close')
original_neutral=clip.rs.neutralize_team
def neutral(mat,albedo):
 if mat.name!=MATERIAL:return original_neutral(mat,albedo)
 nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];nt.links.new(nt.nodes['team_colour_texture'].outputs['Color'],bsdf.inputs['Base Color']);report=original_neutral(mat,albedo);mix=nt.nodes['Reference_Pattern_Paint'];nt.links.new(bsdf.inputs['Base Color'].links[0].from_socket,mix.inputs[1]);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);return report
clip.rs.neutralize_team=neutral
original_mask=clip.rs.mask_material
def mask():
 mat=original_mask();obj=bpy.data.objects[clip.b2.SHIELD]
 if not obj.get('hoplite_reference_pattern'):return mat
 nt=mat.node_tree;comb=next(n for n in nt.nodes if n.type=='COMBINE_COLOR');team=comb.inputs['Red'].links[0].from_socket
 color,alpha=nodes(nt,bpy.data.images[IMAGE]);attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='OBJECT';attr.attribute_name='hoplite_reference_pattern'
 flag=nt.nodes.new('ShaderNodeMath');flag.operation='MULTIPLY';nt.links.new(alpha,flag.inputs[0]);nt.links.new(attr.outputs['Fac'],flag.inputs[1])
 inv=nt.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;nt.links.new(flag.outputs[0],inv.inputs[1]);field=nt.nodes.new('ShaderNodeMath');field.operation='MULTIPLY';nt.links.new(team,field.inputs[0]);nt.links.new(inv.outputs[0],field.inputs[1]);nt.links.new(field.outputs[0],comb.inputs['Red']);return mat
clip.rs.mask_material=mask
original_render=clip.rs.render_to
original_setup=clip.rs.setup_render
def setup(cfg,samples):
 original_setup(cfg,samples)
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for device in prefs.devices:device.use=device.type=='OPTIX'
 bpy.context.scene.cycles.device='GPU'
clip.rs.setup_render=setup
def render(path):
 if DETAIL:
  obj=bpy.data.objects[clip.b2.SHIELD];scene=bpy.context.scene;cam=scene.camera;focus=obj.matrix_world @ Vector((0,0,0));cam.location=focus+obj.matrix_world.to_3x3().normalized() @ Vector((0,-2,.08));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.28;scene.render.resolution_x=640;scene.render.resolution_y=800
 return original_render(path)
clip.rs.render_to=render
clip.main()
out=Path(sys.argv[sys.argv.index('--out')+1]);p=out/'clip.json';r=json.loads(p.read_text(encoding='utf-8'));r['shield_pattern']={'pattern':bpy.data.objects[clip.b2.SHIELD].get('shield_pattern','plain'),'team_mask':'Identical artwork alpha excludes motifs/borders from team tint','detail_camera':DETAIL};p.write_bytes(json.dumps(r,indent=2).encode('utf-8'))
