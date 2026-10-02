"""Cycles atlas-look review at proposed real time; no export/deployment."""
import bpy,sys,json,argparse,os
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
sys.path[:0]=[str(HERE.parent),str(HOP/'sprites'),str(HOP/'gear')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs,sleeve_colour,helmet_metal
p=argparse.ArgumentParser();p.add_argument('--still',action='store_true');args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
cfg=json.loads((HOP/'sprites/candidates/sleeve_match/sprite_config.candidate.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(HERE/'out/hoplite_single_thrust.blend'));ctx=b1.Ctx();ctx.detach()
ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0
if ctx.ground:ctx.ground.hide_render=True
rs.setup_render(cfg,16)
try:
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 if any(d.use for d in prefs.devices):ctx.scene.cycles.device='GPU'
except Exception as e:print('GPU fallback',e)
if args.still:ctx.scene.cycles.device='CPU'
sleeve_colour.apply(cfg.get('sleeve_colour_candidate'));touched,regions=rs.mark_team_region(ctx,cfg['team_colour'])
rs.remap_render_materials(cfg.get('render_material_overrides',[]));rs.helmet_material_override(cfg['render'].get('helmet_material_candidate'))
os.environ['HOPLITE_HELMET']='metal';helmet_metal.apply_from_env()
albedos=cfg['team_colour'].get('neutral_albedo_by_material',{})
for n in touched:rs.neutralize_team(bpy.data.materials[n],albedos.get(n,cfg['team_colour']['neutral_albedo']))
rs.setup_lights(cfg,cfg['lighting']['preset']);mask=rs.mask_material();vl=bpy.context.view_layer;cam=rs.Camera(cfg).cam
out=HERE/'out/review';out.mkdir(parents=True,exist_ok=True)
views={'game':(2,Vector((0,-5,2.887))),'side':(1,Vector((0,-5,1.0)))}
indices=[30] if args.still else list(range(0,66,2));manifest={'renderer':'Cycles','samples':16,'lighting':cfg['lighting']['preset'],
 'duration_ms':1650,'frame_delay_ms':50,'indices':indices,'status':'proposed animation; not installed','views':{}}
def sample(a,t):ctx.rig.animation_data.action=a;ctx.scene.frame_set(t);bpy.context.view_layer.update()
for view,(facing,offset) in views.items():
 ctx.turntable.rotation_euler.z=b1.facing_turn(facing);orientation=(-offset).normalized().to_track_quat('-Z','Y')
 right=orientation@Vector((1,0,0));up=orientation@Vector((0,1,0));bounds=[1e6,-1e6,1e6,-1e6]
 for pitch in ('Level','Up','Down'):
  a=bpy.data.actions['Hoplite_Single_Thrust_'+pitch+'_R1']
  for t in range(0,67,2):
   sample(a,t)
   points=[ctx.rig.matrix_world@p for b in ctx.rig.pose.bones if b.name in b1.BODY for p in (b.head,b.tail)]
   for pnt in points:
    x,y=pnt.dot(right),pnt.dot(up);bounds=[min(bounds[0],x-.24),max(bounds[1],x+.24),min(bounds[2],y-.24),max(bounds[3],y+.24)]
   for name in (b2.SPEAR,b2.SHIELD):
    obj=ctx.props[name]
    for v in obj.data.vertices:
     pnt=obj.matrix_world@v.co;x,y=pnt.dot(right),pnt.dot(up);bounds=[min(bounds[0],x-.06),max(bounds[1],x+.06),min(bounds[2],y-.06),max(bounds[3],y+.06)]
 focus=right*((bounds[0]+bounds[1])/2)+up*((bounds[2]+bounds[3])/2)
 cam.location=focus+offset;cam.rotation_euler=orientation.to_euler();cam.data.ortho_scale=max(bounds[1]-bounds[0],(bounds[3]-bounds[2])*560/440)*1.04
 ctx.scene.render.resolution_x=560;ctx.scene.render.resolution_y=440
 manifest['views'][view]={'facing':facing,'ortho':cam.data.ortho_scale,'focus':list(focus)}
 for pitch in ('Level','Up','Down'):
  a=bpy.data.actions['Hoplite_Single_Thrust_'+pitch+'_R1']
  for t in indices:
   sample(a,t);key=f'{pitch.lower()}_{view}_{t:03d}'
   for passname in ('beauty','mask'):
    vl.material_override=None if passname=='beauty' else mask
    rs.set_view(ctx.scene,cfg['render']['view_transform'],cfg['render']['look']) if passname=='beauty' else rs.set_view(ctx.scene,cfg['render']['mask_view_transform'])
    rs.render_to(out/(key+('' if passname=='beauty' else '_mask')+'.png'))
   print('REVIEW_FRAME',key,flush=True)
vl.material_override=None
(out/('still.json' if args.still else 'clip.json')).write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
