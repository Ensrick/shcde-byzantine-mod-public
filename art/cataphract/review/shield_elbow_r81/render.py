from pathlib import Path
import bpy,json,sys,hashlib,math,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rows=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(candidate=True):
 p=R/rec['scene'] if candidate else Path(rec['source']);expected=rec['scene_sha256'] if candidate else rec['source_sha256'];assert sha(p)==expected
 bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 if candidate:
  assert rec['source_rig_action_retained_as_data'] in bpy.data.actions, 'Source action datablock not retained'
  for name,key in [('upperarm_l','candidate_upper_basis'),('lowerarm_l','candidate_lower_basis'),('hand_l','candidate_hand_basis')]:
   assert max(abs(rig.pose.bones[name].matrix_basis[i][j]-rec[key][i][j]) for i in range(4) for j in range(4))<2e-6
  assert max(abs(bpy.data.objects['Cataphract_Shield'].matrix_world[i][j]-rec['candidate_shield_world'][i][j]) for i in range(4) for j in range(4))<2e-6
 own={n for v in variants for n in v['all_objects']}
 originals=[o for o in scene.objects if o.type=='MESH' and o.name not in own]
 def fp(o):
  v,t=gk.world_mesh(o);return hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
 before={o.name:fp(o) for o in originals}
 for v in variants:
  for n in v['all_objects']:
   if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
   else:
    o=bpy.data.objects[n];o.hide_render=False;o.hide_set(False)
 bpy.context.view_layer.update();assert before=={o.name:fp(o) for o in originals}
 bpy.data.objects['Cataphract_R70_Arrow_Horse_Front_Flank'].hide_render=True
 rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
 return gk.ensure_camera('R81 Inspection'),before,originals,fp
def render(cam,label,target,direction,ortho,res=(640,720)):
 gk.aim_camera(cam,target,direction,ortho);p=H/(label+'.png');gk.render_png(cam,p,res);rows.append({'path':p.name,'sha256':sha(p),'target':target,'direction':direction,'ortho':ortho,'frame':1});print('## R81 rendered',label,flush=True)
cam,before,originals,fp=load(False)
for n in ['R72_10_00','R72_10_01']:bpy.data.objects[n].hide_render=True
render(cam,'before_arm',(.28,-.49,1.77),(-1,.2,-.1),.9)
cam,before,originals,fp=load(True)
render(cam,'mounted',(0,-.3,1.2),(-.65,1,-.45),3.7,(800,800))
render(cam,'shield_on',(.29,-.50,1.80),(-.8,.9,-.14),1.0)
for n in ['R72_10_00','R72_10_01']:bpy.data.objects[n].hide_render=True
for name,d in [('arm_front',(0,1,-.1)),('arm_outer',(-1,.2,-.1)),('arm_inner',(.6,1,-.25))]:render(cam,name,(.29,-.50,1.80),d,.9)
render(cam,'hand',(.36,-.61,1.69),(-.8,1,-.15),.43)
assert before=={o.name:fp(o) for o in originals},'Original geometry changed during render setup'
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],'reopened_pose_and_shield_match':True,'original_meshes_preserved_during_import_pruning_and_render':True,'native_samples':8,'rows':rows,'scope':'Seven static native images. Round grip retained in cutaways; board/rim hidden only. Original actor geometry/lighting/materials. Not animation or game acceptance.'},indent=2)+'\n',encoding='utf-8')
