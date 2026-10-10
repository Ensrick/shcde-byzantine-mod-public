"""Independent rear view of already-audited candidate; no scene save or mutation."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
candidate=Path(bpy.data.filepath);sha=hashlib.sha256(candidate.read_bytes()).hexdigest();assert sha=='8c0221ba856f0ce71d53eb33532099bb0debb223e0cff44fc4c4fa69ddcd7fc6'
folder=Path('C:/CodexArtBackups/lord-varangian/idle_cloak_r18/rear_parallel_v4/rear_left');folder.mkdir(parents=True,exist_ok=False)
scene=bpy.context.scene;cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.render.film_transparent=False;scene.render.threads=2
cam=gk.ensure_camera('Lord_R18_rear_left');target=Vector((0,.035,1.04));cam.location=target+Vector((3,4,.16));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18
for i,f in enumerate(range(660,841,2)):
 scene.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,folder/f'frame_{i:03d}.png',(520,560))
 if i%15==0:print('## R18 parallel rear view',i,'/90',flush=True)
(folder/'receipt.json').write_text(json.dumps(dict(source_frames=list(range(660,841,2)),fps=30,samples=4,dimensions=[520,560],candidate_sha256=sha,scope='Independent full rear render of audited position-closed idle; same fixed camera/config/clock as main review.'),indent=2));print('## R18 rear view complete',flush=True)
