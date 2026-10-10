"""Compare stable sleeve layer choices on frozen R23, without posing any bones."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);source=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(source)=='2c9563a8f0f5feae3830516c7693c1b439a5099dd18ecedea16167dc458c8882'
def sleeve_faces(o):
 groups={g.index:g.name for g in o.vertex_groups};result=[]
 for p in o.data.polygons:
  if p.material_index!=1:continue
  w=sum(g.weight for i in p.vertices for g in o.data.vertices[i].groups if groups[g.group] in ['upperarm_l','upperarm_r','clavicle_l','clavicle_r'])/len(p.vertices)
  if w>.08:result.append(p.index)
 return result
def mask_faces(o,ids):
 o.data=o.data.copy();attr=o.data.attributes.new('Lord_R24_Redundant_Shoulder','BOOLEAN','FACE')
 for i in ids:attr.data[i].value=True
 group=bpy.data.node_groups.new('Lord R24 stable redundant shoulder trim','GeometryNodeTree');group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 inp=group.nodes.new('NodeGroupInput');outp=group.nodes.new('NodeGroupOutput');a=group.nodes.new('GeometryNodeInputNamedAttribute');a.data_type='BOOLEAN';a.inputs['Name'].default_value=attr.name;d=group.nodes.new('GeometryNodeDeleteGeometry');d.domain='FACE';group.links.new(inp.outputs['Geometry'],d.inputs['Geometry']);group.links.new(a.outputs['Attribute'],d.inputs['Selection']);group.links.new(d.outputs['Geometry'],outp.inputs['Geometry']);mod=o.modifiers.new('R24 stable redundant shoulder trim','NODES');mod.node_group=group
for label in ['A_remove_jacket_sleeves','B_native_continuous_sleeves']:
 bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(257);body=bpy.data.objects['Male_Peasant_Body'];torso=bpy.data.objects['Varangian_Armour_Torso'];native_ids=sleeve_faces(body)
 assert len(native_ids)>100,'Empty original upper sleeves'
 if label.startswith('A'):
  mask_faces(body,native_ids);selected=native_ids
 else:
  torso.data=torso.data.copy();hidden=torso.data.attributes['lord_hidden'];selected=[p.index for p in torso.data.polygons if p.material_index==1 and not hidden.data[p.index].value]
  assert len(selected)>100,'Empty redundant donor sleeves'
  for i in selected:hidden.data[i].value=True
  body.data=body.data.copy();body.data.materials.append(bpy.data.materials['Varangian_Padded_Team']);slot=len(body.data.materials)-1
  for i in native_ids:body.data.polygons[i].material_index=slot
 bpy.context.view_layer.update();scene=out/(label+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(scene),compress=True)
 (out/(label+'.json')).write_text(json.dumps(dict(source=str(source),source_sha256=sha(source),candidate=str(scene),candidate_sha256=sha(scene),selection=selected,native_sleeve_faces=native_ids),indent=2))
 cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
 cam=gk.ensure_camera('R24 shoulder layer comparison');target=Vector((.105,-.02,1.38));cam.location=target+Vector((2.3,-4,.2));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.67;gk.render_png(cam,out/(label+'.png'),(720,720));print('## R24 stable layer comparison',label,len(selected),len(native_ids),flush=True)
