"""Native production-material quick proof or complete fixed-camera walking playback."""
from pathlib import Path
import bpy, sys, json, numpy as np, math
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
rec=n.read(H/'scene_receipt.json');assert n.sha(R/rec['scene'])==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene
cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.render.use_motion_blur=False;s.render.use_border=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';print('## R112 native Cycles OptiX review',gpu[0].name,flush=True)
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground'];cam=n.gk.ensure_camera('R112 lance walk fixed review')
mode=sys.argv[-1] if '--' in sys.argv else 'loop';proof=mode=='proof';arm_proof=mode=='arm_proof'
phases=[0] if proof else ([0,64,126] if arm_proof else list(range(0,128,2)));rows=[];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
s.frame_set(0);bpy.context.view_layer.update();w=rig.matrix_world@rig.pose.bones['hand_r'].head;elbow=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;shoulder=rig.matrix_world@rig.pose.bones['upperarm_r'].head
directions={'quarter':(-.65,1,-.35),'right':(1,0,-.18),'rear':(-.7,-.7,-.32)}
if not proof:directions['game']=(-.612372,.612372,-.5)
if arm_proof:directions={}
if proof:directions.update({'front':(0,1,-.22),'left':(-1,0,-.18)})
bank={}
for name,direction in directions.items():
 m=np.array(Vector(direction).normalized().to_track_quat('-Z','Y').to_matrix());lo=np.full(3,np.inf);hi=np.full(3,-np.inf)
 for f in range(0,128,8):
  s.frame_set(f);bpy.context.view_layer.update();v=np.concatenate([n.gk.world_mesh(o)[0] for o in visible]);q=v@m;lo=np.minimum(lo,q.min(0));hi=np.maximum(hi,q.max(0))
 bank[name]={'center':(m@((lo+hi)/2)).tolist(),'direction':direction,'ortho':float(max(hi[0]-lo[0],hi[1]-lo[1])*1.12),'size':(560,680) if proof else (480,560)}
bank['wrist']={'center':list(w),'direction':(1,1,-.10),'ortho':.33,'size':(600,600) if proof else (400,560)}
if proof:
 bank['arm']={'center':list((w+elbow+shoulder)/3),'direction':(1,.6,-.12),'ortho':.9,'size':(620,760)}
 bank['arm_unobstructed']=dict(bank['arm'])
if arm_proof:
 bank={name:{'center':list((w+elbow+shoulder)/3),'direction':direction,'ortho':.92,'size':(620,760)} for name,direction in [('arm_front',(0,1,-.12)),('arm_side',(1,0,-.12)),('arm_quarter',(1,.6,-.12)),('arm_unobstructed',(1,.6,-.12))]}
for view,camera in bank.items():
 hidden=[]
 if view=='arm_unobstructed':
  for o in visible:
   if o.name.startswith('R72_') or 'Cloak' in o.name or 'Clasp' in o.name:hidden.append((o,o.hide_render));o.hide_render=True
 n.gk.aim_camera(cam,camera['center'],camera['direction'],camera['ortho'])
 for f in phases:
  s.frame_set(f);bpy.context.view_layer.update();dest=W/('proof_A' if proof else ('arm_proof_A' if arm_proof else 'loop_A'))/view/f'p{f:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
  n.gk.render_png(cam,dest,camera['size']);rows.append({'view':view,'phase':f,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
  if f%32==0:print('## R112 native rendered',view,f,flush=True)
 for o,hidden_value in hidden:o.hide_render=hidden_value
(H/('proof_receipt_A.json' if proof else ('arm_proof_receipt_A.json' if arm_proof else 'loop_render_receipt_A.json'))).write_text(json.dumps({'candidate_sha256':rec['scene_sha256'],'native_frames':rows,'native_phases':phases,'camera_bank':bank,
 'method':'Native Cycles24/Hoplite lights and production materials, one steel finish. No geometry repair in post. Unsaved unobstructed arm diagnostic separately labeled.'},indent=2)+'\n',encoding='utf8')
