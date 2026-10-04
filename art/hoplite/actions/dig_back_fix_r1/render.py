"""Full matched native-phase Cycles review and standalone equipped candidate scene."""
import bpy,sys,json,os,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];HOP=REPO/'art/hoplite'
sys.path[:0]=[str(HERE.parent),str(HOP/'sprites'),str(HOP/'gear'),str(REPO/'runtime/preview/tools')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs,sleeve_colour,helmet_metal
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2)
# Exact installed export polish for shovel/soil, and fixed-color pattern mask.
old_dig=rs.DigExtras
def dig(ctx,meta,poses):
 result=old_dig(ctx,meta,poses)
 for name in ('B2_Shovel_Wood','B2_Shovel_Iron','B2_Soil'):
  mat=bpy.data.materials[name];color=list(mat.diffuse_color);gain=.42 if name.endswith('Iron') else .55
  mat.use_nodes=True;bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Base Color'].default_value=tuple(v*gain for v in color[:3])+(color[3],);bsdf.inputs['Roughness'].default_value=.9;bsdf.inputs['Metallic'].default_value=0
 return result
rs.DigExtras=dig
spec=importlib.util.spec_from_file_location('dig_review_decal',HOP/'shield_icon_candidate/patterns_round1/decal.py');decal=importlib.util.module_from_spec(spec);spec.loader.exec_module(decal)
old_neutral=rs.neutralize_team
def neutral(mat,albedo):
 if mat.name!='Hoplite_Shield_Reference_Pattern':return old_neutral(mat,albedo)
 nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];nt.links.new(nt.nodes['team_colour_texture'].outputs['Color'],bsdf.inputs['Base Color']);result=old_neutral(mat,albedo)
 mix=nt.nodes['Reference_Pattern_Paint'];field=bsdf.inputs['Base Color'].links[0].from_socket;shade=nt.nodes['Field_Band_Shade'];nt.links.new(field,shade.inputs[1]);nt.links.new(shade.outputs[0],mix.inputs[1]);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);return result
rs.neutralize_team=neutral
old_mask=rs.mask_material
def pattern_mask():
 mat=old_mask();nt=mat.node_tree;comb=next(n for n in nt.nodes if n.type=='COMBINE_COLOR');team=comb.inputs['Red'].links[0].from_socket
 color,alpha=decal.nodes(nt,bpy.data.images['Hoplite_Shield_Reference_Artwork']);attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='OBJECT';attr.attribute_name='hoplite_reference_pattern'
 flag=nt.nodes.new('ShaderNodeMath');flag.operation='MULTIPLY';nt.links.new(alpha,flag.inputs[0]);nt.links.new(attr.outputs['Fac'],flag.inputs[1])
 inv=nt.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;nt.links.new(flag.outputs[0],inv.inputs[1]);field=nt.nodes.new('ShaderNodeMath');field.operation='MULTIPLY';nt.links.new(team,field.inputs[0]);nt.links.new(inv.outputs[0],field.inputs[1]);nt.links.new(field.outputs[0],comb.inputs['Red']);return mat
rs.mask_material=pattern_mask
cfg=json.loads((HOP/'game_ready_r1/sprite_config.json').read_text());ctx=b1.Ctx();ctx.detach();ctx.turntable.animation_data_clear()
b2.attach_spear_to_palm(ctx)
if ctx.ground:ctx.ground.hide_render=True
rs.setup_render(cfg,12);ctx.scene.cycles.device='CPU';ctx.scene.render.threads_mode='FIXED';ctx.scene.render.threads=2
sleeve_colour.apply(cfg.get('sleeve_colour_candidate'));touched,_=rs.mark_team_region(ctx,cfg['team_colour']);rs.remap_render_materials(cfg.get('render_material_overrides',[]));rs.helmet_material_override(cfg['render'].get('helmet_material_candidate'))
os.environ['HOPLITE_HELMET']='metal';helmet_metal.apply_from_env();albedos=cfg['team_colour'].get('neutral_albedo_by_material',{})
for n in touched:rs.neutralize_team(bpy.data.materials[n],albedos.get(n,cfg['team_colour']['neutral_albedo']))
rs.setup_lights(cfg,cfg['lighting']['preset']);mask=rs.mask_material();vl=bpy.context.view_layer;cam=rs.Camera(cfg).cam
ctx.scene.render.resolution_x=384;ctx.scene.render.resolution_y=384
out=HERE/'out/review';out.mkdir(parents=True,exist_ok=True);record={'renderer':'Cycles/actual sprite config/CPU/12 beauty samples','timing':'15 native phases, 100ms each; fill reversed','views':{},'sources':{},'status':'candidate/not installed'}
for variant in ('before','candidate'):
 cfg['blocks']['dig_private']={'source':'b4_dig/dig.json' if variant=='before' else 'dig_back_fix_r1/dig.json','action':'Hoplite_B4_Dig_Phases' if variant=='before' else 'SharedHuman_Dig_R1_Phases','extras':'dig'}
 poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses);record['sources'][variant]=meta
 for view,(facing,offset) in {'game':(2,Vector((0,-5,2.887))), 'side':(1,Vector((0,-5,0))), 'rear':(7,Vector((0,-5,.8)))}.items():
  ctx.turntable.rotation_euler.z=b1.facing_turn(facing);focus=Vector((0,-.1,1.04));cam.location=focus+offset;cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.10
  record['views'][view]={'facing':facing,'camera':[list(r) for r in cam.matrix_world],'ortho_scale':3.10}
  for phase,pose in poses.items():
   for n,values in full.get('left_digit_pose_wxyz_per_phase',{}).items():ctx.finger_pose[n]=Quaternion(values[phase-1])
   b1.apply_pose(ctx,pose);extra(phase)
   for passname in ('beauty','mask'):
    vl.material_override=None if passname=='beauty' else mask;ctx.scene.cycles.samples=12 if passname=='beauty' else 2
    rs.set_view(ctx.scene,cfg['render']['view_transform'],cfg['render']['look']) if passname=='beauty' else rs.set_view(ctx.scene,cfg['render']['mask_view_transform'])
    rs.render_to(out/f'{variant}_{view}_p{phase:02d}_{passname}.png')
   print('DIG_FRAME',variant,view,phase,flush=True)
 extra.restore()
 # Delete only objects created by this adapter before constructing the next copy.
 if variant=='before':
  for obj in extra.made:bpy.data.objects.remove(obj,do_unlink=True)
vl.material_override=None;rs.set_view(ctx.scene,cfg['render']['view_transform'],cfg['render']['look']);ctx.turntable.rotation_euler.z=0
# Save a full independently playable phase bank, with all prop/finger tracks.
act=bpy.data.actions.new('SharedHuman_Dig_R1_Phases');ctx.rig.animation_data_create();ctx.rig.animation_data.action=act
for phase,pose in poses.items():
 ctx.scene.frame_set(phase)
 for n,values in full.get('left_digit_pose_wxyz_per_phase',{}).items():ctx.finger_pose[n]=Quaternion(values[phase-1])
 b1.apply_pose(ctx,pose);extra(phase)
 ctx.rig.animation_data.action=act
 for n in (*b1.BODY,*b1.FINGERS):
  pb=ctx.rig.pose.bones[n];pb.keyframe_insert('rotation_quaternion',frame=phase,group=n);pb.keyframe_insert('location',frame=phase,group=n)
 for obj in extra.hook.mats:
  obj.keyframe_insert('location',frame=phase);obj.keyframe_insert('rotation_euler' if obj.rotation_mode!='QUATERNION' else 'rotation_quaternion',frame=phase);obj.keyframe_insert('scale',frame=phase)
 for obj in extra.hook.visible:obj.keyframe_insert('hide_render',frame=phase)
for a in [act,*[o.animation_data.action for o in extra.hook.mats if o.animation_data]]:
 a.use_fake_user=True
 for fc in a.fcurves:
  for k in fc.keyframe_points:k.interpolation='CONSTANT'
ctx.scene.render.fps=10;ctx.scene.frame_start=1;ctx.scene.frame_end=15;ctx.scene.frame_set(1)
ctx.scene['phase_bank_contract']='15 x100ms native holds. Reverse phases for fill. Body shared; shield is fixed spine_03 socket; prop tracks must accompany the body.'
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'out/hoplite_dig_back_fix_r1.blend'))
(out/'render_receipt.json').write_text(json.dumps(record,indent=2)+'\n')
