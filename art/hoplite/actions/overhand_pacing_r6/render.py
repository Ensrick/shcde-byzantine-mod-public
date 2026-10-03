"""Matched Cycles review; CPU avoids repeated OptiX initialization for small images."""
import bpy,sys,json,argparse,os
from pathlib import Path
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
sys.path[:0]=[str(HERE.parent),str(HOP/'sprites'),str(HOP/'gear')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs,sleeve_colour,helmet_metal
p=argparse.ArgumentParser();p.add_argument('--recovery-proof-only',action='store_true');p.add_argument('--contact-only',action='store_true');p.add_argument('--still',action='store_true');p.add_argument('--before',action='store_true');p.add_argument('--pitch',choices=['level','up','down','all'],default='all');p.add_argument('--variant',choices=['low','high','overhand','all'],default='overhand');args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
cfg=json.loads((HOP/'sprites/candidates/sleeve_match/sprite_config.candidate.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(HERE/'out/hoplite_overhand_pacing.blend'));ctx=b1.Ctx();ctx.detach();ctx.turntable.animation_data_clear()
if ctx.ground:ctx.ground.hide_render=True
rs.setup_render(cfg,16);ctx.scene.cycles.device='CPU'
sleeve_colour.apply(cfg.get('sleeve_colour_candidate'));touched,_=rs.mark_team_region(ctx,cfg['team_colour'])
rs.remap_render_materials(cfg.get('render_material_overrides',[]));rs.helmet_material_override(cfg['render'].get('helmet_material_candidate'))
os.environ['HOPLITE_HELMET']='metal';helmet_metal.apply_from_env();albedos=cfg['team_colour'].get('neutral_albedo_by_material',{})
for n in touched:rs.neutralize_team(bpy.data.materials[n],albedos.get(n,cfg['team_colour']['neutral_albedo']))
rs.setup_lights(cfg,cfg['lighting']['preset']);mask=rs.mask_material();vl=bpy.context.view_layer;cam=rs.Camera(cfg).cam
W,H=(560,440) if args.still else (432,352)
variants=('low','high','overhand');pitches=('level','up','down');out=HERE/('out/stills' if args.still else 'out/review');out.mkdir(parents=True,exist_ok=True)
views={'game':(2,Vector((0,-5,2.887))), 'side':(1,Vector((0,-5,0)))}
if args.still:views.update({'front':(3,Vector((0,-5,.8))),'close':(4,Vector((0,-5,1.5))),'unobstructed':(3,Vector((0,-5,.8)))})
indices=[9,30] if args.still else list(range(0,45,2));manifest={'renderer':'Cycles/atlas look','beauty_samples':16,'mask_samples':4,'width':W,'height':H,'duration_ms':1650,'frame_delay_ms':50,'indices':indices,'views':{},'variants':variants,'pitches':pitches,'status':'candidate/not installed'}
manifest.pop('duration_ms');manifest.pop('indices')
manifest['duration_ms_by_variant']={k:725 if k=='overhand' else 1125 for k in variants}
manifest['indices_by_variant']={k:([13,21] if k=='overhand' else [9,30]) if args.still else list(range(0,29 if k=='overhand' else 45,2)) for k in variants}
manifest['indices_by_variant']['overhand']=[13,21] if args.still else sorted({*range(0,29,2),13})
locked=json.loads((HERE.parent/'double_thrust_r3/out/review'/('clip_'+args.pitch+'.json')).read_text(encoding='utf-8')) if args.variant!='all' and not args.still else None
def sample(a,t):b1.ac.play(ctx.rig,a);ctx.scene.frame_set(t);bpy.context.view_layer.update()
def frame(key):
 for passname in ('beauty','mask'):
  vl.material_override=None if passname=='beauty' else mask;ctx.scene.cycles.samples=16 if passname=='beauty' else 4
  rs.set_view(ctx.scene,cfg['render']['view_transform'],cfg['render']['look']) if passname=='beauty' else rs.set_view(ctx.scene,cfg['render']['mask_view_transform'])
  rs.render_to(out/(key+('' if passname=='beauty' else '_mask')+'.png'))
 print('REVIEW_FRAME',key,flush=True)
shield_objs=[o for o in bpy.data.objects if o==ctx.props[b2.SHIELD] or b1._under(o,ctx.props[b2.SHIELD]) or o.name in rs.SHIELD_PARTS]
for view,(facing,offset) in views.items():
 ctx.turntable.rotation_euler.z=b1.facing_turn(facing);orientation=(-offset).normalized().to_track_quat('-Z','Y');right=orientation@Vector((1,0,0));up=orientation@Vector((0,1,0));bounds=[1e6,-1e6,1e6,-1e6]
 for kind in variants:
  for pitch in pitches:
   a=bpy.data.actions[f'Hoplite_Overhand_{pitch}_R6' if kind=='overhand' else f'Hoplite_Double_{kind}_{pitch}_R3']
   for t in range(0,int(a.frame_range[1])+1,4):
    sample(a,t)
    for b in ctx.rig.pose.bones:
     if b.name not in b1.BODY:continue
     for pnt in (ctx.rig.matrix_world@b.head,ctx.rig.matrix_world@b.tail):
      x,y=pnt.dot(right),pnt.dot(up);bounds=[min(bounds[0],x-.24),max(bounds[1],x+.24),min(bounds[2],y-.24),max(bounds[3],y+.24)]
    for name in (b2.SPEAR,b2.SHIELD):
     o=ctx.props[name]
     for v in o.data.vertices:
      pnt=o.matrix_world@v.co;x,y=pnt.dot(right),pnt.dot(up);bounds=[min(bounds[0],x-.08),max(bounds[1],x+.08),min(bounds[2],y-.08),max(bounds[3],y+.08)]
 focus=right*((bounds[0]+bounds[1])/2)+up*((bounds[2]+bounds[3])/2);cam.location=focus+offset;cam.rotation_euler=orientation.to_euler()
 cam.data.ortho_scale=max(bounds[1]-bounds[0],(bounds[3]-bounds[2])*W/H)*1.06;ctx.scene.render.resolution_x=W;ctx.scene.render.resolution_y=H
 if locked:
  focus=Vector(locked['views'][view]['focus']);cam.location=focus+offset;cam.data.ortho_scale=locked['views'][view]['ortho']
 manifest['views'][view]={'facing':facing,'ortho':cam.data.ortho_scale,'focus':list(focus)}
 for o in shield_objs:o.hide_render=view=='unobstructed'
 if args.before:
  assert args.still
  d=json.loads((HERE.parent/'single_thrust_r2/overhand_level.json').read_text(encoding='utf-8'));a=next(iter(d['actions'].values()))
  pose={n:(Quaternion(a['rotation_quaternion'][n][66]),Vector(a['location'][n][66]) if n in a['location'] else Vector()) for n in b1.BODY}
  b1.apply_pose(ctx,pose);frame(f'before_level_{view}_066');continue
 renderpitches=('level',) if args.still else pitches if args.pitch=='all' else (args.pitch,)
 for kind in variants:
  if args.variant!='all' and kind!=args.variant:continue
  for pitch in renderpitches:
   a=bpy.data.actions[f'Hoplite_Overhand_{pitch}_R6' if kind=='overhand' else f'Hoplite_Double_{kind}_{pitch}_R3']
   action_indices=[13,21] if args.still and kind=='overhand' else indices if args.still else list(range(0,int(a.frame_range[1]),2))
   if not args.still and kind=='overhand':action_indices=[13] if args.contact_only else sorted({*action_indices,13})
   if args.recovery_proof_only:action_indices=[20]
   for t in action_indices:
    sample(a,t);key=f'{kind}_{pitch}_{view}_{t:03d}'
    frame(key)
vl.material_override=None
for o in shield_objs:o.hide_render=False
(out/('before.json' if args.before else 'still.json' if args.still else 'clip_'+args.pitch+'.json')).write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
