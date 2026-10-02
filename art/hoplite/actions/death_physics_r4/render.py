"""Cycles multi-angle review, using installed Hoplite atlas render settings."""
import bpy, sys, json, argparse, math
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2];REPO=ART.parent
sys.path[:0]=[str(HERE.parent),str(ART/'hoplite/sprites'),str(ART/'hoplite/gear')]
import b1_common as b1
import b2_common as b2
import b3_common
saved_argv=sys.argv[:];sys.argv=[sys.argv[0]]
import b2_death as d2
sys.argv=saved_argv
import render_sprites as rs
import sleeve_colour,helmet_metal
p=argparse.ArgumentParser();p.add_argument('--kind',choices=['forward','back_arrow'],required=True)
p.add_argument('--still',action='store_true');p.add_argument('--before',action='store_true');p.add_argument('--native',action='store_true');p.add_argument('--diagnostic',action='store_true');p.add_argument('--phase',type=int);p.add_argument('--cpu',action='store_true');args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
BASE=ART/'hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend'
CFG=ART/'hoplite/sprites/candidates/sleeve_match/sprite_config.candidate.json'
cfg=json.loads(CFG.read_text());bpy.ops.wm.open_mainfile(filepath=str(BASE));ctx=b1.Ctx()
fingers={n:q.copy() for n,q in ctx.finger_pose.items()}
ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0;ctx.detach()
b2.attach_spear_to_palm(ctx);ctx.finger_pose=fingers
assert args.kind=='forward', 'Ranged death is protected'
source=(HERE.parent/'death_physics_r3'/('death_'+args.kind+'_phases.json')) if args.before else HERE/('death_'+args.kind+('_phases' if args.native else '')+'.json')
state=json.loads(source.read_text());act=next(a for n,a in state['actions'].items() if ('Phases' in n if args.before else True))
poses=[]
for i,f in enumerate(act['frames']):poses.append({n:(Quaternion(act['rotation_quaternion'][n][i]),Vector(act['location'].get(n,[[0,0,0]]*len(act['frames']))[i])) for n in b1.BODY})
meta=state['meta'];propseq={k:[Matrix([row[i:i+4] for i in range(0,16,4)]) for row in vals] for k,vals in meta['props_armature_space_4x4_row_major'].items()}
if ctx.ground:ctx.ground.hide_render=True
rs.setup_render(cfg,16)
try:
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for device in prefs.devices:device.use=device.type=='OPTIX'
 if any(d.use for d in prefs.devices):ctx.scene.cycles.device='GPU'
except Exception as e:print('GPU fallback',e)
if args.still or args.cpu:ctx.scene.cycles.device='CPU'
sleeve_colour.apply(cfg.get('sleeve_colour_candidate'))
touched,regions=rs.mark_team_region(ctx,cfg['team_colour'])
rs.remap_render_materials(cfg.get('render_material_overrides',[]));rs.helmet_material_override(cfg['render'].get('helmet_material_candidate'))
helmet_metal.apply_from_env()
albedos=cfg['team_colour'].get('neutral_albedo_by_material',{})
for name in touched:rs.neutralize_team(bpy.data.materials[name],albedos.get(name,cfg['team_colour']['neutral_albedo']))
rs.setup_lights(cfg,cfg['lighting']['preset']);mask=rs.mask_material();vl=bpy.context.view_layer
cam=rs.Camera(cfg).cam
if meta.get('arrow'):
 d2.ARROW=meta['arrow'];arrow,_=d2.make_arrow(ctx,poses[0])
out=HERE/'out'/'review'/args.kind/('after_body' if args.diagnostic else 'before' if args.before else 'after_native' if args.native else 'after');out.mkdir(parents=True,exist_ok=True)
if args.phase is not None:
 assert args.still and 0<=args.phase<len(poses)
 out=HERE/'out/review'/args.kind/('knees_before' if args.before else 'knees_body' if args.diagnostic else 'knees');out.mkdir(parents=True,exist_ok=True)
if args.diagnostic:
 roots=[ctx.props[b2.SPEAR],ctx.props[b2.SHIELD]]
 for obj in bpy.data.objects:
  if obj in roots or any(b1._under(obj,root) for root in roots) or obj.name in rs.SHIELD_PARTS:obj.hide_render=True
views={'game':(2,Vector((0,-5,2.887))), 'close':(4,Vector((0,-5,1.5))), 'side':(5,Vector((0,-5,.5)))}
def read_fit(path):
 data=json.loads(path.read_text());a=next(a for n,a in data['actions'].items() if ('Phases' in n if path.parent.name in ('b3','b4_arrow') else True))
 ps=[{n:(Quaternion(a['rotation_quaternion'][n][i]),Vector(a['location'].get(n,[[0,0,0]]*len(a['frames']))[i])) for n in b1.BODY} for i in range(len(a['frames']))]
 ms={k:[Matrix([row[j:j+4] for j in range(0,16,4)]) for row in vals] for k,vals in data['meta']['props_armature_space_4x4_row_major'].items()}
 return ps,ms
fit_sources=[read_fit(HERE/('death_'+args.kind+'_phases.json')),read_fit(HERE.parent/'death_physics_r3'/('death_'+args.kind+'_phases.json'))]
if args.still:indices=[min(len(poses)-1,82)] if not args.before else [23]
else:indices=list(range(len(poses))) if args.before or args.native else list(range(0,83,3))
if args.phase is not None:indices=[args.phase]
manifest=dict(source=str(source),views={},samples=16,renderer='Cycles/atlas settings',team_tint='post-render atlas RGB multiplier',before=args.before,native=args.native,diagnostic_hidden_equipment=args.diagnostic,indices=indices)
for view,(facing,offset) in views.items():
 if not args.still and view=='side':continue
 ctx.turntable.rotation_euler.z=b1.facing_turn(facing)
 # Wide enough for released 2.86-m spear and entire prone figure; fixed per-action view.
 direction=(-offset).normalized();orientation=direction.to_track_quat('-Z','Y');right=orientation@Vector((1,0,0));up=orientation@Vector((0,1,0))
 bounds=[float('inf'),-float('inf'),float('inf'),-float('inf')]
 for fitposes,fitprops in fit_sources:
  for j,pose in enumerate(fitposes):
   b1.apply_pose(ctx,pose)
   # Full skeleton padded for clothes/head, plus exact unskinned equipment bounds.
   points=[ctx.rig.matrix_world@p for b in ctx.rig.pose.bones if b.name in b1.BODY for p in (b.head,b.tail)]
   for pnt in points:
    x,y=pnt.dot(right),pnt.dot(up);bounds=[min(bounds[0],x-.24),max(bounds[1],x+.24),min(bounds[2],y-.24),max(bounds[3],y+.24)]
   for k,name in [('spear',b2.SPEAR),('shield',b2.SHIELD)]:
    if args.diagnostic:continue
    m=ctx.rig.matrix_world@fitprops[k][j]
    for vertex in ctx.props[name].data.vertices:
     pnt=m@vertex.co;x,y=pnt.dot(right),pnt.dot(up);bounds=[min(bounds[0],x-.06),max(bounds[1],x+.06),min(bounds[2],y-.06),max(bounds[3],y+.06)]
 focus=right*((bounds[0]+bounds[1])/2)+up*((bounds[2]+bounds[3])/2)
 cam.location=focus+offset;cam.rotation_euler=orientation.to_euler()
 cam.data.ortho_scale=max(bounds[1]-bounds[0],(bounds[3]-bounds[2])*560/440)*1.04;ctx.scene.render.resolution_x=560;ctx.scene.render.resolution_y=440
 manifest['views'][view]=dict(facing=facing,location=list(cam.location),focus=list(focus),ortho=cam.data.ortho_scale)
 for i in indices:
  b1.apply_pose(ctx,poses[i])
  for k,name in [('spear',b2.SPEAR),('shield',b2.SHIELD)]:ctx.props[name].matrix_world=ctx.rig.matrix_world@propseq[k][i]
  bpy.context.view_layer.update()
  key=f'{view}_{i:03d}'
  for passname in ('beauty','mask'):
   vl.material_override=None if passname=='beauty' else mask
   rs.set_view(ctx.scene,cfg['render']['view_transform'],cfg['render']['look']) if passname=='beauty' else rs.set_view(ctx.scene,cfg['render']['mask_view_transform'])
   try:rs.render_to(out/(key+('' if passname=='beauty' else '_mask')+'.png'))
   except RuntimeError:
    if ctx.scene.cycles.device!='GPU':raise
    ctx.scene.cycles.device='CPU'
    rs.render_to(out/(key+('' if passname=='beauty' else '_mask')+'.png'))
  print('REVIEW_FRAME',args.kind,view,i,flush=True)
vl.material_override=None
(out/'still.json' if args.still else out/'clip.json').write_text(json.dumps(manifest,indent=2))
