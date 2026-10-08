"""Read-only current lance inventory and original human-authored stab audition."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent; R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_thrust_r65');W.mkdir(parents=True,exist_ok=True)
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
bpy.ops.wm.open_mainfile(filepath=str(R/ref['scene']))
bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
rows=[]
for o in bpy.context.scene.objects:
 if any(s in o.name.lower() for s in ('lance','spear','palm','mace')):
  row={'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'hidden':o.hide_render,'matrix':list(map(list,o.matrix_world)),'basis':list(map(list,o.matrix_basis))}
  if o.type=='MESH':
   q=np.array([list(o.matrix_world@v.co) for v in o.data.vertices]);row['bounds']=[q.min(0).tolist(),q.max(0).tolist()];row['vertices']=len(q)
  rows.append(row)
out={'source':ref,'objects':rows,'arm_setup':json.loads(rig['cataphract_arm_guard_setup']),'bones':{n:{'head':list(rig.matrix_world@rig.pose.bones[n].head),'tail':list(rig.matrix_world@rig.pose.bones[n].tail),'matrix':list(map(list,rig.matrix_world@rig.pose.bones[n].matrix))} for n in ['upperarm_r','lowerarm_r','hand_r','spine_03','pelvis']}}
(H/'inventory.json').write_text(json.dumps(out,indent=2))
print('## inventory',json.dumps(rows),flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
donor=R/'art/reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb'
bpy.ops.import_scene.gltf(filepath=str(donor))
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
action=next(a for a in bpy.data.actions if a.name=='1H_Melee_Attack_Stab')
arm.animation_data_create();arm.animation_data.action=action
for track in arm.animation_data.nla_tracks:track.mute=True
scene=bpy.context.scene
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b')
cam=gk.ensure_camera('R65_Donor_Audition')
for name in ['1H_Sword_Offhand','2H_Sword','Badge_Shield','Rectangle_Shield','Spike_Shield']: 
 if name in bpy.data.objects:bpy.data.objects[name].hide_render=True
frames=np.linspace(action.frame_range[0],action.frame_range[1],17)
samples=[]
for i,f in enumerate(frames):
 scene.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update()
 samples.append({'frame':float(f),'bones':{b.name:{'head':list(arm.matrix_world@b.head),'tail':list(arm.matrix_world@b.tail)} for b in arm.pose.bones}})
 for view,d in [('side',(1,0,-.1)),('quarter',(.7,1,-.2))]:
  gk.aim_camera(cam,Vector((0,0,.95)),d,2.7)
  gk.render_png(cam,W/'donor'/view/f'p{i:03d}.png',(400,400))
(H/'donor_samples.json').write_text(json.dumps({'path':str(donor.relative_to(R)),'sha256':hashlib.sha256(donor.read_bytes()).hexdigest(),'license':'CC0-1.0','action':action.name,'range':list(action.frame_range),'scene_fps':scene.render.fps,'samples':samples},indent=2))
print('## donor audition done',flush=True)
