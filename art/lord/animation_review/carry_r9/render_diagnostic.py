"""Unobstructed shoulder-to-hand views; cloak hidden only for these renders."""
from pathlib import Path
D=Path(__file__).resolve();p=D.parent/'render.py';__file__=str(p)
exec(compile(p.read_text().split("views={'front'")[0],str(p),'exec'))
F=D;__file__=str(F)
cloak=bpy.data.objects['Lord_R43_Settled_Cape'];cloak.hide_render=True
views={'arm_front':((0,-5,1.35),(0,-.1,1.28),1.18,(660,660)),
 'arm_side':((-5,0,1.35),(-.15,-.1,1.28),1.18,(660,660))}
for n,(loc,target,scale,size) in views.items():
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 gk.render_png(cam,frames/(n+'.png'),size);print('## Carry unobstructed render',MODE,n,flush=True)
(HERE/'diagnostic_render.json').write_text(json.dumps({'scene_sha256':expected,'script_sha256':sha(F),
 'images':{n:sha(frames/(n+'.png')) for n in views},'hidden_for_render_only':[cloak.name],'scene_saved':False},indent=2))
