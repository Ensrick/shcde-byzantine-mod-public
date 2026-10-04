"""Render saved R15; recover discarded unused baseline materials for comparison."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());candidate=Path(m['candidate']);source=Path(m['source'])
assert sha(candidate)==m['candidate_sha256'] and sha(source)==m['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate));changes=m['material_changes']
missing=sorted({r['before'] for r in changes}-set(bpy.data.materials.keys()))
if missing:
 with bpy.data.libraries.load(str(source),link=False) as (src,dst):
  assert all(n in src.materials for n in missing),missing
  dst.materials=missing
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('R15_Gold_Trim_Review');receipt=[]
views=[('front',(0,1,-.08),(0,-.35,1.82),1.90,(720,820)),('quarter',(.6,1,-.08),(0,-.35,1.82),1.90,(720,820)),('rear',(0,-1,-.08),(0,-.35,1.82),1.90,(720,820)),('side',(1,0,-.08),(0,-.35,1.82),1.90,(720,820)),('mounted',(.6,1,-.08),(0,-.05,1.36),3.40,(800,900))]
for state in ('before','after'):
 for row in changes:bpy.data.objects[row['object']].material_slots[row['slot']].material=bpy.data.materials[row[state]]
 for view,d,target,scale,res in views:
  if state=='before' and view not in ('front','mounted'):continue
  gk.aim_camera(cam,Vector(target),Vector(d).normalized(),scale)
  p=H/'review'/f'{state}_{view}.png';gk.render_png(cam,p,res)
  receipt.append({'state':state,'view':view,'path':str(p),'sha256':sha(p)})
  print('## rendered',state,view,flush=True)
assert sha(candidate)==m['candidate_sha256'],'Review must not modify saved scene'
(H/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'views':receipt},indent=2))
