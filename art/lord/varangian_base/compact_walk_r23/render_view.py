"""Render an independent camera batch from the already audited saved walk."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);view='side' if 'side' in out.name else 'quarter';audit=json.loads(Path('C:/CodexArtBackups/lord-varangian/compact_walk_r23/review_v1/audit.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==audit['candidate_sha256']
s=bpy.context.scene;cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
d=Vector((4,0,.14)) if view=='side' else Vector((3,-4,.14));cam=gk.ensure_camera('R23 complete walk '+view);target=Vector((0,.035,1.04));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18
for i,f in enumerate(range(240,360,2)):
 s.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,out/f'frame_{i:03d}.png',(520,560))
 if i%20==0:print('## R23 independent render',view,i,'/60',flush=True)
(out/'receipt.json').write_text(json.dumps(dict(candidate_sha256=audit['candidate_sha256'],view=view,frames=list(range(240,360,2)),fps=30,samples=4,dimensions=[520,560]),indent=2));print('## R23 independent complete view',view,flush=True)
