"""Export the approved saved Hoplite dig with native cameras, paints and masks."""
import bpy,sys,json,hashlib,math,argparse,types,importlib.util
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;ROOT=H.parents[2];HOP=H.parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=argparse.ArgumentParser();p.add_argument('--pattern',required=True);p.add_argument('--beard',choices=('clean','black'),required=True);p.add_argument('--smoke',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
frozen=json.loads((H/'inputs.json').read_bytes())
for p,h in frozen['inputs'].items():assert sha(ROOT/p)==h,p
out=Path(frozen['external_out'])/('smoke' if a.smoke else 'render')/a.pattern/a.beard/'raw/dig_private';out.mkdir(parents=True,exist_ok=True)
source=ROOT/frozen['approved_dig_scene']['path'];assert sha(source)==frozen['approved_dig_scene']['sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1)
board=bpy.data.objects['Byzantine_Left_Forearm_Shield'];spec=frozen['patterns'][a.pattern];paint=ROOT/spec['scene'];assert sha(paint)==spec['sha256']
if a.pattern!='chi_rho':
 original=[tuple(v.co) for v in board.data.vertices]
 with bpy.data.libraries.load(str(paint),link=False) as (src,dst):dst.objects=['Byzantine_Left_Forearm_Shield']
 donor=dst.objects[0];assert [tuple(v.co) for v in donor.data.vertices]==original,'Shield surface differs from approved smooth board'
 board.data=donor.data
 for key in list(board.keys()):
  if key.startswith('hoplite_'):del board[key]
 for key in donor.keys():board[key]=donor[key]
 bpy.data.objects.remove(donor,do_unlink=True)
board.hide_render=False;board['sprite_shield']=1
sys.path[:0]=[str(HOP/'sprites'),str(HOP/'gear'),str(HOP/'actions'),str(HOP/'sleeve_join_r1')];sys.dont_write_bytecode=True
import render_sprites as rs,helmet_metal,sleeve_colour_r2
cfg=json.loads((paint.parent/'sprite_config.candidate.json').read_bytes())
# The native R48 recipe uses the complete six-region sleeve-matched field config.
base=json.loads((HOP/'sprites/candidates/sleeve_match/sprite_config.candidate.json').read_bytes());base['team_colour']['regions']=[r for r in base['team_colour']['regions'] if r['object']!='Byzantine_Left_Forearm_Shield']+[r for r in cfg['team_colour']['regions'] if r['object']=='Byzantine_Left_Forearm_Shield'];cfg=base
decal=mod('_r50_decal',HOP/'shield_icon_candidate'/('round2' if a.pattern=='chi_rho' else 'patterns_round4')/'decal.py');old_neutral=rs.neutralize_team
def neutral(mat,albedo):
 if mat.name!=decal.MATERIAL:return old_neutral(mat,albedo)
 nt=mat.node_tree;bsdf=nt.nodes['Principled BSDF'];nt.links.new(nt.nodes['team_colour_texture'].outputs['Color'],bsdf.inputs['Base Color']);result=old_neutral(mat,albedo);mix=nt.nodes['Downloaded_Gold_Paint' if a.pattern=='chi_rho' else 'Reference_Pattern_Paint'];field=bsdf.inputs['Base Color'].links[0].from_socket
 if a.pattern=='scalloped_star':shade=nt.nodes['Field_Band_Shade'];nt.links.new(field,shade.inputs[1]);field=shade.outputs[0]
 nt.links.new(field,mix.inputs[1]);nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);return result
rs.neutralize_team=neutral;old_mask=rs.mask_material
def mask_material():
 mat=old_mask();nt=mat.node_tree;comb=next(n for n in nt.nodes if n.type=='COMBINE_COLOR');team=comb.inputs['Red'].links[0].from_socket;_,alpha=decal.nodes(nt,bpy.data.images[decal.IMAGE]);attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='OBJECT';attr.attribute_name='hoplite_chi_rho' if a.pattern=='chi_rho' else 'hoplite_reference_pattern';flag=nt.nodes.new('ShaderNodeMath');flag.operation='MULTIPLY';nt.links.new(alpha,flag.inputs[0]);nt.links.new(attr.outputs['Fac'],flag.inputs[1]);inv=nt.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;nt.links.new(flag.outputs[0],inv.inputs[1]);field=nt.nodes.new('ShaderNodeMath');field.operation='MULTIPLY';nt.links.new(team,field.inputs[0]);nt.links.new(inv.outputs[0],field.inputs[1]);nt.links.new(field.outputs[0],comb.inputs['Red']);return mat
rs.mask_material=mask_material;sleeve_colour_r2.apply(cfg.get('sleeve_colour_candidate'));touched,regions=rs.mark_team_region(None,cfg['team_colour']);rs.remap_render_materials(cfg.get('render_material_overrides',[]));rs.helmet_material_override(cfg['render'].get('helmet_material_candidate'));import os;os.environ['HOPLITE_HELMET']='metal';helmet_metal.apply_from_env()
for name in touched:rs.neutralize_team(bpy.data.materials[name],cfg['team_colour'].get('neutral_albedo_by_material',{}).get(name,cfg['team_colour']['neutral_albedo']))
for o in bpy.data.objects:
 if o.name in ('Ground','R13_Review_Ground') or 'spear' in o.name.lower() or o.name.startswith(('IK_','grip_')):o.hide_render=True
bpy.data.objects['Hoplite_CC0_Black_Beard'].hide_render=a.beard=='clean'
rs.setup_render(cfg,64);lights=rs.setup_lights(cfg,cfg['lighting']['preset']);cam=rs.Camera(cfg);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
assert any(d.use for d in prefs.devices);scene.cycles.device='GPU';scene.render.dither_intensity=0;scene.render.use_persistent_data=True
tt=bpy.data.objects.new('R50_Export_Turntable',None);scene.collection.objects.link(tt)
for o in list(scene.objects):
 if o!=tt and o.parent is None and o.type not in ('CAMERA','LIGHT'):o.parent=tt;o.matrix_parent_inverse=Matrix.Identity(4)
path=ROOT/'runtime/preview/tools/render_unit_sprites.py';g=types.ModuleType('_r50_geometry');g.__file__=str(path);exec(compile(path.read_text().split('\ndef main():')[0],str(path),'exec'),g.__dict__);geo=g.Geometry(cfg,cam,('Ground','R13_Review_Ground'));mask=rs.mask_material();records=[]
def pose(index,facing):
 frame=1+384*index/59;scene.frame_set(math.floor(frame),subframe=frame%1);tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();return frame
for index in ((0,29,59) if a.smoke else range(60)):
 for facing in range(8):
  frame=pose(index,facing);key=f'dig_private_p{index+1:02}_f{facing}';r={'key':key,'block':'dig_private','phase':index+1,'facing':facing,'slot':f'body_pikeman_dig-{index*8+facing}','source':{'source':frozen['approved_dig_scene']['path'],'sha256':frozen['approved_dig_scene']['sha256'],'action':'Hoplite_Approved_R47_Dig','pattern':a.pattern,'pattern_sha256':spec['sha256']},'native_source_frame':frame};r.update(geo.frame(key,out));r.update(image=key+'.png',raw_mask=key+'_raw_m.png',shadow=key+'.shadow.npz');records.append(r)
for is_mask,field in ((False,'image'),(True,'raw_mask')):
 bpy.context.view_layer.material_override=mask if is_mask else None;scene.view_settings.view_transform=cfg['render']['mask_view_transform'] if is_mask else cfg['render']['view_transform'];scene.view_settings.look='None'
 for n,r in enumerate(records):
  pose(r['phase']-1,r['facing']);scene.render.filepath=str(out/r[field]);bpy.ops.render.render(write_still=True)
  if n%32==0:print('R50_DIG_RENDER',a.pattern,a.beard,field,n+1,len(records),flush=True)
bpy.context.view_layer.material_override=None;assert sha(source)==frozen['approved_dig_scene']['sha256']
man={'schema':'hoplite_sprites_raw/1','base':str(source),'base_sha256':sha(source),'unit':'Hoplite','file':'body_pikeman_dig','group':'dig_private','camera':cam.info(),'render':cfg['render'],'shadow':cfg['shadow'],'mask':cfg['mask'],'lighting':lights,'atlas_pixels_per_unit':64,'readability':{'shaft_scale':1},'frames':records,'pattern':a.pattern,'beard':a.beard,'renderer_sha256':sha(Path(__file__)),'smoke':a.smoke,'source_motion_unchanged':True};(out/'frames.json').write_text(json.dumps(man,indent=1)+'\n',encoding='utf-8');print('R50_DIG_COMPLETE',a.pattern,a.beard,len(records),flush=True)
