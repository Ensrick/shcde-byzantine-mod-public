"""Native fixed-camera waist phases, revealing belt/skirt/armor interaction."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
s=bpy.context.scene;cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
source=Path(bpy.data.filepath);media={}
for f in [240,270,300,330]:
    s.frame_set(f);bpy.context.view_layer.update()
    for name,d in [('front',(0,-4,.10)),('side',(4,0,.10))]:
        cam=gk.ensure_camera('R30 waist '+name);target=Vector((0,-.02,.92));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.83
        p=out/f'{name}_{f}.png';gk.render_png(cam,p,(480,560));media[p.name]=hashlib.sha256(p.read_bytes()).hexdigest();print('## R30 waist detail',name,f,flush=True)
(out/'render.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),images=media,scope='Actual model waist phases; native production lighting/team tint. No paint/corrective image editing. Not a completed motion review.'),indent=2))
