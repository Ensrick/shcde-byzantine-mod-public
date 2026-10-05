"""Matched carry/combat views with actual Cycles materials and sprite lights."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
if MODE=='before':
 HERE=ROOT/'before';HERE.mkdir(exist_ok=True);expected=json.loads((ROOT.parent/'carry_r9/translation/manifest.json').read_text())['candidate_sha256']
else:
 HERE=ROOT/MODE;expected=json.loads((HERE/'manifest.json').read_text())['candidate_sha256']
 assert json.loads((HERE/'verification.json').read_text())['candidate_sha256']==expected
assert sha(bpy.data.filepath)==expected
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
frames=HERE/'frames';frames.mkdir(exist_ok=True);cam=gk.ensure_camera('Lord combat stance review')
views={'front':((0,-6,1.15),(0,0,1),2.48,(540,675)),
 'left':((6,0,1.15),(0,0,1),2.48,(540,675)),
 'quarter':((-4,-6,1.50),(0,0,1),2.48,(540,675))}
if MODE!='before':
 views.update({'right':((-6,0,1.15),(0,0,1),2.48,(540,675)),
 'back':((0,6,1.15),(0,0,1),2.48,(540,675)),
 'hands':((0,-4,1.70),(0,-.3,1.30),1.18,(660,550))})
for n,(loc,target,scale,size) in views.items():
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 gk.render_png(cam,frames/(n+'.png'),size);print('## Combat review render',MODE,n,flush=True)
if MODE!='before':
 bpy.data.objects['Lord_R43_Settled_Cape'].hide_render=True
 cam.location=(-5,0,1.35);cam.rotation_euler=(Vector((-.15,-.1,1.30))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.35
 gk.render_png(cam,frames/'arm_unobstructed.png',(660,660));print('## Combat review render',MODE,'arm_unobstructed',flush=True)
 views['arm_unobstructed']=None
(HERE/'render.json').write_text(json.dumps({'scene_sha256':expected,'script_sha256':sha(F),
 'images':{n:sha(frames/(n+'.png')) for n in views},'scene_saved':False,
 'diagnostic':'cloak hidden only in arm_unobstructed; equipped views retain all original materials and equipment'},indent=2))
