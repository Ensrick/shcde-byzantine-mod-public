"""Matched native Cycles boot proof and rear still, no native writes."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).resolve().parent
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
deps=json.loads((own/'RENDER_DEPENDENCIES.json').read_text())
for n,h in deps.items():assert sha(repo/n)==h
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
build=json.loads(Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/build.json').read_text());cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());images={}
for label,path,hashkey in [('before',build['source'],'source_sha256'),('after',build['candidate'],'candidate_sha256')]:
    assert sha(path)==build[hashkey]
    bpy.ops.wm.open_mainfile(filepath=path,load_ui=False,use_scripts=False)
    s=bpy.context.scene;rs.setup_render(cfg,64);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.seed=0;s.cycles.use_animated_seed=False;s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads_mode='FIXED';s.render.threads=2;s.frame_set(240);bpy.context.view_layer.update()
    cam=gk.ensure_camera('R34 matched boots');target=Vector((.015,-.06,.25));cam.location=target+Vector((3,-4,.1));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.84
    p=out/('boots_'+label+'.png');gk.render_png(cam,p,(640,640));images[p.name]=sha(p)
    if label=='after':
        target=Vector((0,-.04,1.02));cam.location=target+Vector((3,4,.1));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.05;p=out/'rear.png';gk.render_png(cam,p,(640,720));images[p.name]=sha(p)
(out/'render.json').write_text(json.dumps({'source':build['source'],'source_sha256':build['source_sha256'],'candidate':build['candidate'],'candidate_sha256':build['candidate_sha256'],'frame':240,'images':images,'lights':deps,'cycles_samples':64,'native_saves':0,'scope':'Before-after close boots and full rear at fixed production lights/tint; actual original native surfaces, no raster retouch'},indent=2),encoding='utf-8')
print('## R34 matched boots and rear proof complete',flush=True)
