"""Render the frozen candidate, restoring baseline material only for comparison."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
new=bpy.data.objects[m['active_helmet']];original=bpy.data.objects[m['old_helmet']];skin=bpy.data.objects['CC0_Head_Only']
skin_after=skin.material_slots[0].material;skin_before_name='Mameluke_Quaternius_Dark_Skin_R11'
# Blender drops the now-unused baseline material during save. Load only that
# original datablock for before/after rendering; the candidate remains untouched.
if skin_before_name not in bpy.data.materials:
 source=Path(m['source']);assert sha(source)==m['source_sha256']
 with bpy.data.libraries.load(str(source),link=False) as (data_from,data_to):
  assert skin_before_name in data_from.materials;data_to.materials=[skin_before_name]
skin_before=bpy.data.materials[skin_before_name]
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_R12_Helmet_Review');receipt=[]
views=[('front',(0,1,-.06)),('side',(1,0,-.06)),('rear',(0,-1,-.06)),('quarter',(.6,1,-.06))]
for state in ('before','after'):
 original.hide_render=state!='before';new.hide_render=state!='after';skin.material_slots[0].material=skin_before if state=='before' else skin_after
 for view,d in views:
  if state=='before' and view not in ('front','side'):continue
  gk.aim_camera(cam,Vector((.01,-.33,2.25)),Vector(d).normalized(),.69)
  p=H/'review'/f'{state}_{view}.png';gk.render_png(cam,p,(650,700));receipt.append({'state':state,'view':view,'path':str(p),'sha256':sha(p)});print('## rendered',state,view,flush=True)
(H/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'views':receipt},indent=2))
