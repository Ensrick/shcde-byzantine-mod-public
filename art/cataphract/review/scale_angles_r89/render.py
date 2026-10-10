"""Eight native diagnostic views of unchanged R88; camera-only, no saved model edits."""
from pathlib import Path
import bpy,sys,json,math
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((R/'art/cataphract/review/scale_tone_r88/scene_receipt.json').read_text(encoding='utf-8'));p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
for v in variants:
 for n in v['all_objects']:
  if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=gk.ensure_camera('R89 diagnostic angles');rows=[]
for angle,name in [(0,'front'),(45,'front_left'),(90,'left'),(135,'rear_left'),(180,'rear'),(225,'rear_right'),(270,'right'),(315,'front_right')]:
 a=math.radians(angle);direction=(-math.sin(a),math.cos(a),-.07);target=(0,-.30,1.94)
 gk.aim_camera(cam,target,direction,1.25);f=H/(name+'.png');gk.render_png(cam,f,(600,800));rows.append({'view':name,'angle_degrees':angle,'path':f.name,'sha256':c.sha(f),'target':target,'direction':direction,'ortho':1.25});print('## R89 rendered',name,flush=True)
assert c.sha(p)==rec['scene_sha256']
(H/'render_receipt.json').write_text(json.dumps({'status':'Diagnostic views only; author review open','source_scene':rec['scene'],'source_sha256':rec['scene_sha256'],'method':'Unchanged R88 native scale model/pose/materials, hoplite-b lighting; camera changes only; no native save, sprites or installation','rows':rows},indent=2)+'\n',encoding='utf-8')
