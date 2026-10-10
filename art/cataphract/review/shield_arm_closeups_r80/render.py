"""Read-only closeups of the exact opening pose shown in R72's gallery."""
from pathlib import Path
import bpy,sys,json,hashlib,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
receipt=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())
source=Path(receipt['scene']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==receipt['scene_sha256'];W.mkdir(parents=True,exist_ok=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rows=[]
grip_only='--grip-only' in sys.argv
choices=[('round','sentinel_round/flower_border')] if grip_only else [('round','sentinel_round/flower_border'),('kite','almond_kite/chevrons_white')]
for shape,key in choices:
 bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 own={n for v in receipt['variants'] for n in v['all_objects']}
 originals=[o for o in scene.objects if o.type=='MESH' and o.name not in own]
 def fp(o):
  v,t=gk.world_mesh(o);return hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
 before={o.name:fp(o) for o in originals}
 for v in receipt['variants']:
  for n in v['all_objects']:
   if v['key']!=key:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
   else:
    ob=bpy.data.objects[n];ob.hide_render=False;ob.hide_set(False)
 bpy.context.view_layer.update()
 assert before=={o.name:fp(o) for o in originals}
 arrow=bpy.data.objects['Cataphract_R70_Arrow_Horse_Front_Flank'];arrow.hide_render=True
 rs.setup_render(cfg,8 if grip_only else 16);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
 cam=gk.ensure_camera('R80 Arm Inspection Camera')
 shield=next(v for v in receipt['variants'] if v['key']==key)
 views=[('front',(-.7,1,-.12),(.25,-.62,1.72),.85,False),
        ('outer_side',(-1,.1,-.05),(.25,-.5,1.74),.85,False),
        ('behind',(-.8,-1,-.12),(.25,-.5,1.74),.85,False),
        ('arm_cutaway',(-1,.4,-.1),(.25,-.48,1.75),.8,True),
        ('hand_cutaway',(-.8,1,-.2),(.31,-.62,1.555),.32,True)]
 if grip_only:
  views=[('grip_hand',(.4,1,-.6),(.31,-.65,1.56),.48,True),('grip_arm',(.4,1,-.6),(.25,-.5,1.74),.9,True)]
 for name,direction,target,scale,cutaway in views:
  for n in shield['parts']:bpy.data.objects[n].hide_render=cutaway and not (grip_only and n=='R72_10_02')
  bpy.context.view_layer.update()
  assert before=={o.name:fp(o) for o in originals},'Original geometry changed during view setup'
  gk.aim_camera(cam,target,direction,scale)
  dest=H/(shape+'_'+name+'.png');gk.render_png(cam,dest,(720,800))
  rows.append({'path':dest.name,'sha256':sha(dest),'shield':key,'frame':1,'cutaway_shield_hidden':cutaway,'grip_retained_in_cutaway':grip_only,'arrow_hidden':True,'original_evaluated_meshes_unchanged':True,'camera_direction':direction,'camera_target':target})
  print('## R80 rendered',dest.name,flush=True)
(H/('grip_receipt.json' if grip_only else 'render_receipt.json')).write_text(json.dumps({'source_scene':str(source),'source_sha256':receipt['scene_sha256'],'scope':'Static opening pose identical to R72 shown gallery. Cameras and visibility only, no saved scene edits. Not animation or anatomical acceptance.','native_samples':8 if grip_only else 16,'rows':rows},indent=2)+'\n')
