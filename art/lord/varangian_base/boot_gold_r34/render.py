"""Fixed-camera boot-gold carry; PNG frames are MP4 intermediates."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).resolve().parent
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
deps=json.loads((own/'RENDER_DEPENDENCIES.json').read_text())
for n,h in deps.items():assert sha(repo/n)==h,('Render dependency changed',n)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
source=Path(bpy.data.filepath);build=json.loads(Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/build.json').read_text());assert sha(source)==build['candidate_sha256']
s=bpy.context.scene;view=out.name.rsplit('__',1)[-1]
directions={'quarter':(3,-4,.1),'right_quarter':(-3,-4,.1),'left_side':(4,0,.1)};assert view in directions
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
for n,r in json.loads((own/'PLAN.json').read_text())['objects'].items():assert [{'link':q.link,'material':q.material.name if q.material else None} for q in bpy.data.objects[n].material_slots]==r['candidate_slots'],'Team tint overwrote boot gold'
s.cycles.use_denoising=True;s.cycles.use_animated_seed=False;s.cycles.seed=0;s.render.film_transparent=False;s.render.threads_mode='FIXED';s.render.threads=2
cam=gk.ensure_camera('R34 '+view);target=Vector((0,-.04,1.02));cam.location=target+Vector(directions[view]);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.05
s.frame_set(240);bpy.context.view_layer.update();s.cycles.samples=64;gk.render_png(cam,out/(view+'.png'),(640,720));s.cycles.samples=16
folder=out/(view+'_walk');folder.mkdir();files={}
for index,frame in enumerate(range(240,360,2)):
    s.frame_set(frame);bpy.context.view_layer.update();p=folder/f'{index:03d}.png';gk.render_png(cam,p,(360,432));files[p.name]=sha(p)
    if index%15==0:print('## R34 complete carry',view,index,'/60',flush=True)
(out/'render.json').write_text(json.dumps({'source':str(source),'source_sha256':sha(source),'view':view,'dependencies':deps,'still_sha256':sha(out/(view+'.png')),'frames':files,'native_frames':[240,360],'native_fps':60,'playback_fps':30,'duration_ms':2000,'cycles_samples':16,'fixed_seed':0,'scope':'Complete unchanged carry, private boot gold material under production lights and red team tint. Cape remains hidden for fitting. No pixel retouch/sprite export.'},indent=2),encoding='utf-8')
print('## R34 view completed',view,flush=True)
