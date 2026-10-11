"""Matched native material elbow views; no saved-scene or pixel edits."""
import bpy,sys,json,hashlib,os
from pathlib import Path
from mathutils import Vector
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OUT=Path(sys.argv[-1]);OUT.mkdir(parents=True,exist_ok=False)
dependencies=json.loads((REPO/'art/lord/varangian_base/elbow_fit_r32/RENDER_DEPENDENCIES.json').read_text())
for relative,expected in dependencies.items():
    assert hashlib.sha256((REPO/relative).read_bytes()).hexdigest()==expected,(relative,'Pinned preview dependency changed')
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites'),str(REPO/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
SRC=Path(bpy.data.filepath);sha=hashlib.sha256(SRC.read_bytes()).hexdigest()
s=bpy.context.scene;rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
cfg=json.loads((REPO/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=2
cam=gk.ensure_camera('R32 source matched elbow camera');views={}
for f,name,d in [(240,'quarter_left',(3,-4,.10)),(240,'quarter_right',(-3,-4,.10)),(240,'side_left',(4,0,.10)),(240,'side_right',(-4,0,.10)),(284,'phase284_left',(3,-4,.10)),(284,'phase284_right',(-3,-4,.10))]:
    s.frame_set(f);bpy.context.view_layer.update()
    elbows=[rig.matrix_world@rig.pose.bones['lowerarm_'+side].head for side in ['l','r']]
    focus=sum(elbows,Vector())*.5+Vector((0,-.015,.050))
    cam.location=focus+Vector(d);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.86
    path=OUT/(name+'.png');gk.render_png(cam,path,(760,760));views[name]=dict(path=str(path),frame=f,focus=list(focus),direction=d,sha256=hashlib.sha256(path.read_bytes()).hexdigest());print('## elbow view',name,flush=True)
(OUT/'views.json').write_text(json.dumps(dict(status='NATIVE MODEL REVIEW; AUTHOR ACCEPTANCE SEPARATE',native=str(SRC),sha256=sha,views=views,dependencies=dependencies,recipe_sha256=os.environ.get('LORD_R30_RECIPE_HASH'),scope='Actual source/candidate equipped Cycles, existing sprite lighting and red team tint in memory only. Closeups preserve both shoulder-hand chains; no native scene save, raster retouch or sprites.'),indent=2),encoding='utf-8')
assert hashlib.sha256(SRC.read_bytes()).hexdigest()==sha
