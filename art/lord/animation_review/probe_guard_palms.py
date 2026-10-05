"""Read-only actual donor-glove views for guard socket calibration."""
from pathlib import Path
HELPERS=Path(__file__).parents[1]/'model_edits/hammered_helmet_r37.py'
exec(compile(HELPERS.read_text().split("if MODE=='build':")[0],str(HELPERS),'exec'))
OUT=ART/'lord/animation_review/guard_r1';OUT.mkdir(exist_ok=True)
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord actual glove calibration')
glove=bpy.data.objects['Lord_Nordwar_Glove_R'];co,tr=gk.world_mesh(glove)
center=Vector(co.mean(0))
for o in bpy.data.objects:
 if o.type=='MESH':o.hide_render=o!=glove
views={'palm_front':(Vector((0,-3,0)),center),
       'palm_back':(Vector((0,3,0)),center),
       'palm_side':(Vector((-3,0,0)),center)}
for view,(delta,target) in views.items():
 cam.location=target+delta
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=.34
 gk.render_png(cam,OUT/(view+'.png'),(520,520))
 print('## Glove calibration',view,flush=True)
