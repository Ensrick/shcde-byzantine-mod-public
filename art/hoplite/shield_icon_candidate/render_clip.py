"""Atlas material review with per-pixel emblem exclusion from player tint."""
import importlib.util,sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('chi_rho_atlas',HERE.parent/'review/tools/atlas_clip.py');clip=importlib.util.module_from_spec(spec);spec.loader.exec_module(clip)
SELECTION='--selection-proof' in sys.argv;DETAIL='--shield-close' in sys.argv
for flag in ('--selection-proof','--shield-close'):
 if flag in sys.argv:sys.argv.remove(flag)
MATERIAL='Hoplite_Shield_Chi_Rho_Paint';IVORY=(.82,.75,.55,1.)
orig_neutral=clip.rs.neutralize_team
def neutral(mat,albedo):
 if mat.name!=MATERIAL:return orig_neutral(mat,albedo)
 nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];tex=nt.nodes['team_colour_texture'];nt.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
 report=orig_neutral(mat,albedo);grey=bsdf.inputs['Base Color'].links[0].from_socket;mix=nt.nodes['Chi_Rho_Pale_Paint'];nt.links.new(grey,mix.inputs['Color1']);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color'])
 report['emblem']='Pale paint restored after neutralizing field; pixel mask excludes emblem';return report
clip.rs.neutralize_team=neutral
orig_mask=clip.rs.mask_material
def mask():
 mat=orig_mask();nt=mat.node_tree;comb=next(n for n in nt.nodes if n.type=='COMBINE_COLOR');team=comb.inputs['Red'].links[0].from_socket
 obj=bpy.data.objects[clip.b2.SHIELD]
 if not obj.get('hoplite_chi_rho'):return mat
 attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='OBJECT';attr.attribute_name='hoplite_chi_rho'
 uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap';tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images['Hoplite_Chi_Rho_Paint_Mask'];tex.extension='CLIP';nt.links.new(uv.outputs['UV'],tex.inputs['Vector'])
 emblem=nt.nodes.new('ShaderNodeMath');emblem.operation='MULTIPLY';nt.links.new(tex.outputs['Color'],emblem.inputs[0]);nt.links.new(attr.outputs['Fac'],emblem.inputs[1])
 inv=nt.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;nt.links.new(emblem.outputs[0],inv.inputs[1])
 field=nt.nodes.new('ShaderNodeMath');field.operation='MULTIPLY';nt.links.new(team,field.inputs[0]);nt.links.new(inv.outputs[0],field.inputs[1]);nt.links.new(field.outputs[0],comb.inputs['Red'])
 return mat
clip.rs.mask_material=mask
orig_render=clip.rs.render_to;STATE={}
def render(path):
 obj=bpy.data.objects[clip.b2.SHIELD];scene=bpy.context.scene
 if SELECTION and 'selected' not in STATE:
  mat=bpy.data.materials.new('DIAGNOSTIC_Shield_Paint_Selection');mat.use_nodes=True;bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Base Color'].default_value=(.02,.85,.09,1);obj.material_slots[0].material=mat;STATE['selected']=sum(p.material_index==0 for p in obj.data.polygons);assert STATE['selected']==384
 if DETAIL:
  cam=scene.camera;focus=obj.matrix_world @ Vector((0,0,0));cam.location=focus+obj.matrix_world.to_3x3().normalized() @ Vector((0,-2,.08));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.28;scene.render.resolution_x=640;scene.render.resolution_y=800
 return orig_render(path)
clip.rs.render_to=render
clip.main()
out=Path(sys.argv[sys.argv.index('--out')+1]);p=out/'clip.json';report=json.loads(p.read_text(encoding='utf-8'));report['shield_pattern']={'pattern':'chi_rho','emblem_color':'pale ivory','mask':'R team channel excludes painted emblem via original UVs; G shield / B spear unchanged','selection_faces':STATE.get('selected'),'detail_camera':DETAIL};p.write_bytes(json.dumps(report,indent=2).encode())
