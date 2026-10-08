from pathlib import Path
import bpy,json,sys,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text());p=W/rec['scene'];assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
cam=gk.ensure_camera('R68_Drape_Close');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for f in [73,193]:
 scene.frame_set(f);bpy.context.view_layer.update();center=(rig.matrix_world@rig.pose.bones['spine_02'].matrix).translation
 for name,d in {'game':(-.65,1,-.577350269),'right':(1,0,-.38),'opposite':(-.7,-.7,-.38)}.items():
  gk.aim_camera(cam,center,d,3.0);gk.render_png(cam,W/'drape_close'/name/f'p{f:03d}.png',(720,720))
print('## final drape probes rendered from saved native input',flush=True)
