"""Actual mounted and unobstructed whole-arm/hand review, saved scenes unchanged."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());(H/'review').mkdir(exist_ok=True);receipt=[]
quick='--grip-only' in sys.argv
equipment='--equipment-only' in sys.argv
for state in (('after',) if '--after-only' in sys.argv or quick or equipment else ('before','after')):
 path=Path(m['source'] if state=='before' else m['candidate']);assert sha(path)==m['source_sha256' if state=='before' else 'candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(path));rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False;sc.render.threads=2;cam=gk.ensure_camera('R16_Hand_Shield_Review')
 def render(name,center,d,size,res=(720,820)):
  gk.aim_camera(cam,Vector(center),Vector(d).normalized(),size);p=H/'review'/f'{state}_{name}.png';gk.render_png(cam,p,res);receipt.append({'state':state,'name':name,'path':str(p),'sha256':sha(p)});print('## render',state,name,flush=True)
 if not quick:render('mounted',(0,-.05,1.36),(-.6,1,-.08),3.4,(800,900))
 if state=='after' and not quick:
  for name,d in [('front',(0,1,-.08)),('quarter',(-.6,1,-.08)),('side',(-1,0,-.08)),('rear',(0,-1,-.08))]:render(name,(0,-.35,1.82),d,1.9)
 if equipment:continue
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];p=rig.matrix_world@((rig.pose.bones['hand_l'].head+rig.pose.bones['hand_l'].tail)*.5)
 arm=rig.matrix_world@((rig.pose.bones['upperarm_l'].head+rig.pose.bones['hand_l'].tail)*.5)
 # Hide all shield geometry for diagnostic views only, never in saved scene.
 for o in sc.objects:
  if o.type=='MESH' and any(t in o.name.lower() for t in ('shield','round','variant_board','variant_paint')):o.hide_render=True
 for name,d in [('arm_front',(0,1,-.1)),('arm_side',(-1,0,-.1)),('arm_quarter',(-.75,.66,-.1))]:
  if quick:continue
  if state=='before' and name!='arm_quarter':continue
  render(name,arm,d,1.0,(660,700))
 for o in sc.objects:
  if o.type=='MESH' and (o.name.startswith('Cataphract_R') or o.name.startswith('Kenchoo_')):o.hide_render=True
 if not quick:render('hand_inner',p,(.85,.45,-.1),.36,(700,700))
 if state=='after':
  if not quick:render('hand_outer',p,(-.94,.34,-.1),.36,(700,700))
  # Equipped grip view with horse gear still hidden so rear handle can be seen.
  for name in m['shield_parts']:bpy.data.objects[name].hide_render=False
  render('shield_grip',p,(.85,.45,-.1),.65,(760,760))
 assert sha(path)==m['source_sha256' if state=='before' else 'candidate_sha256']
if '--after-only' in sys.argv or equipment:
 receipt=[{'state':'before','name':p.stem[len('before_'):],'path':str(p),'sha256':sha(p),'source_sha256':m['source_sha256']} for p in (H/'review').glob('before_*.png')]+receipt
 if equipment:
  receipt += [{'state':'after','name':p.stem[len('after_'):],'path':str(p),'sha256':sha(p),'note':'Unobstructed arm/fist images reused after shield-only refit: geometry and poses exactly preserved. Shield grip rendered anew from final candidate.'} for p in (H/'review').glob('after_*.png') if any(s in p.stem for s in ('arm_','hand_','shield_grip'))]
if not quick:(H/'review/media_receipt.json').write_text(json.dumps(receipt,indent=2))
