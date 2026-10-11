"""Unaccepted native fit views; these cannot waive the separate preservation audit."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base'),str(repo/'art/lord/varangian_base/arm_reset_r26'),str(repo/'art/lord/varangian_base/carry_skirt_r28'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk,render_sprites as rs,game_team_tint
from guard import source_guard
from clavicle_guard import check_clavicles
from evidence import write_evidence
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);meta=json.loads((source.parent/'build.json').read_text());assert sha(source)==meta['candidate_sha256']
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
source_guard(bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'],bpy.data.objects['Lord_R26_Original_Quaternius_Arms'],reset);check_clavicles(bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'],profile)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=2
views={};camera=gk.ensure_camera('R30 donor arm fit');focus=Vector((0,-.04,1.12))
for name,d,scale,target in [('front',(0,-4,.1),1.63,focus),('quarter',(3,-4,.1),1.63,focus),('left_side',(4,0,.1),1.63,focus),('rear',(0,4,.1),1.63,focus),('arm_closeup',(3,-4,.2),.95,Vector((.17,-.1,1.2)))]:
 camera.location=target+Vector(d);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;p=out/(name+'.png');gk.render_png(camera,p,(760,800));views[name]=dict(path=str(p),sha256=sha(p));print('## R30 unaccepted model arm view',name,flush=True)
write_evidence(out/'views.json',dict(status='UNACCEPTED FIT PREVIEW; PRESERVATION AUDIT SEPARATE',candidate_sha256=sha(source),native_frame=240,views=views,scope='Actual saved native model, original arm source guard and clavicle guard pass on this frame. No cosmetic raster edits or exported atlas. Review material tint is applied in memory only. No preservation waiver implied.'))
