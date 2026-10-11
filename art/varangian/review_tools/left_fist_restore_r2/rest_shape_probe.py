"""Render actual earlier native hand, then reset ONLY left fingers for comparison."""
import bpy,json,importlib.util,sys,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_fist_restore_r2'
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
spec=importlib.util.spec_from_file_location('comp',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
record=[]
for label,path in [('native',R/'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'),('reset_fingers_probe',R/'art/varangian/review/left_fist_fit_r1/candidate_b.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
 if label!='native':
  action=rig.animation_data.action.copy();ac.play(rig,action);keys={}
  for p in rig.pose.bones:
   if p.name.endswith('_l') and p.name.startswith(('index','middle','ring','pinky','thumb')):
    for i in range(4):keys[(f'pose.bones["{p.name}"].rotation_quaternion',i)]=[0,1. if i==0 else 0.,90,1. if i==0 else 0.]
  ac.replace_keys(action,keys);s.frame_set(0)
 bpy.context.view_layer.update();arms=bpy.data.objects['Male_Peasant_Arms'];focus=rig.matrix_world@sum((rig.pose.bones['hand_l'].head,rig.pose.bones['middle_02_l'].head,rig.pose.bones['pinky_02_l'].head),Vector())/3
 comp.setup_camera(768,12);s.cycles.device='CPU';comp.rs.set_view(s,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);s.render.resolution_x=768;s.render.resolution_y=720;s.render.use_motion_blur=False
 for obj in bpy.data.objects:
  if obj.type=='MESH' and obj.name not in ['Male_Peasant_Arms','Varangian_Armour_BG']:obj.hide_render=True
 for name,d in [('front',Vector((-.8,-.7,.5))),('back',Vector((.6,1,.4)))]:
  cam=s.camera;cam.location=focus+d.normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.28;f=O/(label+'_'+name+'.png');comp.shot(f);record.append({'label':label,'view':name,'path':f.relative_to(R).as_posix(),'sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest()});print('PROBE_RENDERED',f.name,flush=True)
(H/'REST_SHAPE_PROBE.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
