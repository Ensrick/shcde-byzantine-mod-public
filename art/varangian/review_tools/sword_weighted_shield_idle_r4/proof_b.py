"""Fixed positive-height equipped cameras for the complete hitch phases."""
import bpy,json,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_weighted_shield_idle_r4'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads((O/'build_receipt_b.json').read_text());C=O/'candidate_b.blend';assert sha(C)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(600,4);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
assert any(d.type=='OPTIX' for d in prefs.devices);sc.cycles.device='GPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.render.resolution_x=600;sc.render.resolution_y=700
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];normal=shield.matrix_world.to_3x3().col[1].normalized();side=shield.matrix_world.to_3x3().col[0].normalized();armfocus=(rig.matrix_world@rig.pose.bones['hand_l'].head+rig.matrix_world@rig.pose.bones['lowerarm_l'].head)/2
direction=-normal*.35+side*.95;direction.z=.22;armdirection=-normal*.45+side*.9;armdirection.z=.3
visibility={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'};folder=O/'proof_b';folder.mkdir(exist_ok=False);records=[]
for frame in [0,18,28,44,66,96]:
 sc.frame_set(frame);bpy.context.view_layer.update()
 for name,d,focus,size in [('equipped_model',direction,Vector((0,0,.88)),2.15),('equipped_arm',armdirection,armfocus,1.15)]:
  assert all(o.hide_render==visibility[o.name] for o in bpy.data.objects if o.type=='MESH');cam=sc.camera;cam.location=focus+d.normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=size;p=folder/f'{name}_{frame:03d}.png';comp.shot(p);records.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frame':frame,'camera_matrix':[list(x) for x in cam.matrix_world]});print('WEIGHTED_PHASE_RENDER',name,frame,flush=True)
(O/'proof_receipt_b.json').write_text(json.dumps({'candidate_sha256':sha(C),'source_sha256':r['source_sha256'],'all_equipped_visibility_unchanged':True,'render_device':'Native Cycles OPTIX, NVIDIA GeForce RTX3080Ti; local process preferences only, source shader/camera appearance retained','views':records},indent=2)+'\n');print('WEIGHTED_PHASES_COMPLETE',flush=True)
