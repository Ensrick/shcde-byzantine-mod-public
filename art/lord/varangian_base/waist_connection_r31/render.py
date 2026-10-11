"""Bounded complete native walk view; output name ends in the selected view."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);s=bpy.context.scene
view=next(n for n in ['quarter','left_side','rear'] if out.name.endswith('_'+n))
directions=dict(quarter=(3,-4,.10),left_side=(4,0,.10),rear=(-3,4,.10))
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads_mode='FIXED';s.render.threads=2
cam=gk.ensure_camera('R31 '+view);target=Vector((0,-.04,1.02));cam.location=target+Vector(directions[view]);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.05
s.frame_set(240);bpy.context.view_layer.update();gk.render_png(cam,out/(view+'.png'),(640,720))
folder=out/(view+'_walk');folder.mkdir();files={}
for index,frame in enumerate(range(240,360,2)):
    s.frame_set(frame);bpy.context.view_layer.update();p=folder/f'{index:03d}.png';gk.render_png(cam,p,(360,432));files[p.name]=sha(p)
    if index%15==0:print('## R31 full walk',view,index,'/60',flush=True)
(out/'render.json').write_text(json.dumps(dict(source=str(source),source_sha256=sha(source),view=view,still_sha256=sha(out/(view+'.png')),frames=files,native_frames=[240,360],native_fps=60,playback_fps=30,duration_ms=2000,scope='Actual complete saved carry walk, fixed same production lighting, orthographic camera. Cape hidden/preserved during fitting. No raster correction.'),indent=2))
print('## R31 complete view saved',view,flush=True)
