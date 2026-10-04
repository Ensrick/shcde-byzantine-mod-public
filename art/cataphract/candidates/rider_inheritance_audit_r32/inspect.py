"""Read-only current rider / Mameluke donor audit and actual close-up renders."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/rider_inheritance_audit_r32';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
donor=Path('C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r1/_source/cataphract_frozen.blend')
current=R/'art/cataphract/review/shield_four_discs_r25/_work/cataphract_long_kite_four_discs_r25.blend'
names=['Cataphract_Varangian_Gloved_Hands_R2','Byzantine_Mail_Gorget','Byzantine_Mail_Front_Slit_Liner','Cataphract_Varangian_Torso_R1']
def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];records={}
 for name in names:
  o=bpy.data.objects.get(name)
  if o:records[name]={'mesh':c.mesh_hash(o),'state':c.state(o),'matrix_world':c.matrix(o.matrix_world)}
 return {'file':str(path),'sha256':c.sha(path),'objects':records,'rig':c.rig_hash(rig),'left_digit_bases':{b.name:c.matrix(b.matrix_basis) for b in rig.pose.bones if b.name.endswith('_l') and b.name.startswith(('hand','index','middle','ring','pinky','thumb'))}}
before=snapshot(donor);after=snapshot(current)
same={name:before['objects'].get(name)==after['objects'].get(name) for name in names}
(OUT/'identity.json').write_text(json.dumps({'same_named_objects':same,'rig_pose_and_rest_equal':before['rig']==after['rig'],'left_hand_digit_pose_equal':before['left_digit_bases']==after['left_digit_bases'],'donor':before,'current':after},indent=2));print('## rider identity',same,'same rig',before['rig']==after['rig'],flush=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hands=bpy.data.objects[names[0]]
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2
cam=gk.ensure_camera('Rider_Inheritance_Audit_R32');views=[]
def render(label,center,direction,size):
 gk.aim_camera(cam,Vector(center),direction,size);path=OUT/(label+'.png');gk.render_png(cam,path,(760,760));views.append({'label':label,'path':str(path.relative_to(R)),'sha256':c.sha(path)});print('## rider close-up',label,flush=True)
# Full glove/forearm at current posed left hand; shield hidden ONLY here to
# expose the actual hand. No hand, bone, material or garment edits.
hand_center=rig.matrix_world@rig.pose.bones['hand_l'].head
shield_names=[o.name for o in bpy.context.scene.objects if any(k in o.name.lower() for k in ['shield','four_discs','long_kite']) and o.type=='MESH' and not o.hide_render]
for name in shield_names:bpy.data.objects[name].hide_render=True
if '--collar-only' not in sys.argv:
 for direction,label in [((-.94,.34,-.1),'left_hand_outer'),((.85,.45,-.1),'left_hand_inner')]:render(label,hand_center,direction,.43)
else:
 for label in ['left_hand_outer','left_hand_inner']:
  path=OUT/(label+'.png');views.append({'label':label,'path':str(path.relative_to(R)),'sha256':c.sha(path),'diagnostic_limit':'Original hand close-ups retain old shield paint; board hidden and hand visible.'})
for name in shield_names:bpy.data.objects[name].hide_render=False
head=rig.matrix_world@rig.pose.bones['Head'].head
neck=head+Vector((0,0,-.04))
for direction,label in [((0,.99,-.12),'collar_front'),((-.75,.66,-.12),'collar_quarter')]:render(label,neck,direction,.62)
(OUT/'audit.json').write_text(json.dumps({'mameluke_frozen_donor':before,'current_shield_review_rider':after,'same_named_objects':same,'rig_pose_and_rest_equal':before['rig']==after['rig'],'left_hand_digit_pose_equal':before['left_digit_bases']==after['left_digit_bases'],'views':views,'coverage':'Read-only inheritance identity and close-up appearance; not anatomical certification. Shield hidden only for hand inspection; no source saves or game changes.'},indent=2))
print('## inherited rider same objects',same,'same rig',before['rig']==after['rig'],flush=True)
