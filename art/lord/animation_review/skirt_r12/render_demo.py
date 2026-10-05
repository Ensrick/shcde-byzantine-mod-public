"""Small saved-binding demonstration; not a new production animation."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;sys.path.insert(0,str(ROOT));import motion_checks as motion
meta=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
checks=json.loads((HERE/'verification.json').read_text());assert checks['candidate_sha256']==meta['candidate_sha256'] and checks['motion_helper_sha256']==sha(ROOT/'motion_checks.py')
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,10);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
frames=HERE/'demo';frames.mkdir(exist_ok=True);cam=gk.ensure_camera('Lord skirt attachment test')
cam.location=(-3,-5,1.0);cam.rotation_euler=(Vector((0,0,.57))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.50
cal,feet,anchors=motion.setup(rig);records=[]
# Render evaluation reapplies the active action. Key each probe into a private
# in-memory action copy, never into the saved source/production action.
temporary=rig.animation_data.action.copy();temporary.name='R12 temporary skirt-follow render probe';ac.play(rig,temporary)
skirt=bpy.data.objects[meta['object']];base,_=gk.world_mesh(skirt)
leg_names=[part+'_'+side for side in 'lr' for part in ['thigh','calf','foot']]
for i in range(8):
 amount=math.sin(2*math.pi*i/8);flex=motion.pose(rig,cal,feet,anchors,amount,choose_elbow,axes,gk,bindings)
 for name in leg_names:
  for prop in ['location','rotation_quaternion','scale']:rig.pose.bones[name].keyframe_insert(prop,frame=96)
 bpy.context.view_layer.update();before,_=gk.world_mesh(skirt)
 assert len(gk.world_bvh(skirt).overlap(gk.world_bvh(bpy.data.objects['Male_Peasant_Legs'])))==0
 path=frames/(str(i).zfill(2)+'.png');gk.render_png(cam,path,(480,560));after,_=gk.world_mesh(skirt)
 error=float(np.max(np.abs(before-after)));assert error<2e-6,('render changed the evaluated skirt pose',i,error)
 records.append({'file':path.name,'sha256':sha(path),'amount':amount,'knees_deg':flex,'render_surface_error_m':error,'skirt_max_travel_m':float(np.max(np.linalg.norm(after-base,axis=1)))})
 print('## Skirt attachment demo',i,flush=True)
assert len(set(item['sha256'] for item in records))>=5
assert max(item['skirt_max_travel_m'] for item in records)>.004
assert all(acts()[name]==h for name,h in meta['protected']['actions'].items())
assert sha(bpy.data.filepath)==meta['candidate_sha256']
(HERE/'demo_render.json').write_text(json.dumps({'candidate_sha256':meta['candidate_sha256'],'script_sha256':sha(F),'motion_helper_sha256':sha(ROOT/'motion_checks.py'),'frames':records,
 'scene_saved':False,'meaning':'small complete-leg movement probe of native skirt following; not a walk, idle or attack'},indent=2))
