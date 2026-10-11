"""Wider fixed-camera review from the saved scene, not a refit."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,compare_preservation as cp,render_sprites as rs,game_team_tint
source=Path(bpy.data.filepath);receipt=json.loads((source.parent/'candidate.json').read_text());assert cp.sha_file(source)==receipt['candidate_sha256'];s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
views={}
for name,d in [('front',(0,-4,.1)),('quarter',(3,-4,.1)),('left_side',(4,0,.1))]:
 cam=gk.ensure_camera('R27 saved carry '+name);target=Vector((-.075,-.05,1.10));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.48;gk.render_png(cam,out/(name+'.png'),(800,800));views[name]=cp.sha_file(out/(name+'.png'));print('## R27 saved wider view',name,flush=True)
cam=gk.ensure_camera('R27 saved waist');target=Vector((0,-.06,.98));cam.location=target+Vector((0,-4,.35));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.65;gk.render_png(cam,out/'waist.png',(800,800));views['waist']=cp.sha_file(out/'waist.png')
(out/'render.json').write_text(json.dumps(dict(source=str(source),source_sha256=cp.sha_file(source),frame=240,views=views,renderer='Cycles,8 samples,denoised,800x800, fixed orthographic cameras',scope='Actual model, cape hidden for arm/waist review. Static pose only.'),indent=2))
