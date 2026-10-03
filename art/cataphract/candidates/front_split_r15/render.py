import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/front_split_r15';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
def draw(label,full=False,quarter=False):
 rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians(45 if quarter else 0);bpy.context.view_layer.update();direction=Vector((0,.99,-.14));rig=bpy.data.objects['AnimalArmature']
 if full:target=Vector((0,-.25,1.35));scale=3.20;size=(700,820)
 else:target=rig.matrix_world@Vector((0,-.86,.88));scale=.76;size=(800,800)
 cam=gk.ensure_camera('Cataphract_R15_Front_Slit_Review');gk.aim_camera(cam,target,direction,scale);path=FR/(label+'.png');gk.render_png(cam,path,size)
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'quarter':quarter,'full':full});print('## split render',label,flush=True)
for prefix,file in [('before',R/rec['source']),('after',R/rec['scene'])]:
 bpy.ops.wm.open_mainfile(filepath=str(file));draw(prefix+'_front_close')
 if prefix=='after':
  draw('after_quarter_close',quarter=True);draw('after_full_front',full=True);draw('after_full_quarter',full=True,quarter=True)
(OUT/'media_receipt.json').write_text(json.dumps({'scene_sha256':rec['sha256'],'source_sha256':rec['source_sha256'],'renderer':'Cycles / hoplite-b / matched cameras','views':views},indent=2))
