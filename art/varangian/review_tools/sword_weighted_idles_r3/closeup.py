"""Unaltered R2 shield and actual inner left arm, equipped and cutaway."""
import bpy,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_idles_r3';S=R/'art/varangian/review/sword_adjustment_idles_r2/shield/candidate.blend'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(960,16)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];camera=sc.camera;sc.render.resolution_x=960;sc.render.resolution_y=900
folder=O/'arm_shield_closeup';folder.mkdir(exist_ok=False);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];receipts=[]
for f in [0,26]:
 sc.frame_set(f);turn.rotation_euler.z=0;bpy.context.view_layer.update();fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;focus=(rig.matrix_world@rig.pose.bones['lowerarm_l'].head+rig.matrix_world@rig.pose.bones['hand_l'].head)/2
 for name,direction in [('inner_rear',Vector((-.8,1,.32))),('inner_front',Vector((-.9,-.7,.28)))]:
  camera.location=focus+direction.normalized()*3;camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=.9
  for cutaway in [False,True]:
   changed=[]
   if cutaway:
    for o in bpy.data.objects:
     if o.type=='MESH' and not o.hide_render and o.name not in ['Male_Peasant_Arms','Varangian_Core_sword_shield_Shield','Varangian_Core_sword_shield_Shield__ReviewPaint','Shield_Leather_Forearm_Band','Shield_Band_lower_Rivet','Shield_Band_upper_Rivet']:
      changed.append(o);o.hide_render=True
   bpy.context.view_layer.update();p=folder/f'{name}_{f:03d}_{"cutaway" if cutaway else "equipped"}.png';comp.shot(p);receipts.append({'file':p.name,'frame':f,'view':name,'diagnostic':cutaway,'hidden':[o.name for o in changed],'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
   for o in changed:o.hide_render=False
(H/'CLOSEUP_RECEIPT.json').write_text(json.dumps({'source':str(S.relative_to(R)),'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'renders':receipts,'source_unchanged':True,'equipment_fit':'Baseline diagnostic, not a corrected mount'},indent=2),encoding='utf-8');print('ACTUAL_INNER_ARM_CLOSEUPS_COMPLETE',flush=True)
