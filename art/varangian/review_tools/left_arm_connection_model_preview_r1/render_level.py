import bpy,json,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_model_preview_r1';C=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend';manifest=json.loads((C.parent/'manifest_e.json').read_text())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(C)==manifest['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];visibility={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'};assert not any('Actual left arm diagnostic' in n for n in visibility)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(960,8);sc.cycles.device='CPU';comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.render.resolution_x=960;sc.render.resolution_y=900;sc.render.use_motion_blur=False

sc.render.resolution_y=1000;folder=O/'native_level';folder.mkdir(exist_ok=False);normal=board.matrix_world.to_3x3().col[1].normalized();side=board.matrix_world.to_3x3().col[0].normalized();up=board.matrix_world.to_3x3().col[2].normalized();wrist=rig.matrix_world@rig.pose.bones['hand_l'].head;elbow=rig.matrix_world@rig.pose.bones['lowerarm_l'].head;focus=(wrist+elbow)/2;records=[]
def level(direction):
 xy=Vector((direction.x,direction.y,0)).normalized();return xy+Vector((0,0,.5))
views=[('front_quarter',Vector((1.,-1.,.7)),Vector((0,0,.88)),2.15),('shield_side',level(-normal*.35+side*.95),Vector((0,0,.88)),2.15),('rear_quarter',level(-normal*.75-side*.65),Vector((0,0,.88)),2.15),('equipped_arm',level(-normal*.45+side*.9),focus,.95)]
assert all(d.z>0 for name,d,focus,size in views)
print('MODEL_CAMERA_VECTORS',json.dumps({'shield_normal':list(normal),'shield_side':list(side),'wrist':list(wrist),'elbow':list(elbow)}),flush=True)
for name,d,focus,size in views:
 assert all(o.hide_render==visibility[o.name] for o in bpy.data.objects if o.type=='MESH');cam=sc.camera;cam.location=focus+d.normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=size;bpy.context.view_layer.update();p=folder/(name+'.png');comp.shot(p);records.append({'view':name,'file':p.relative_to(R).as_posix(),'sha256':sha(p),'candidate_sha256':manifest['candidate_sha256'],'scope':'All original equipped source visibility retained; only camera framing changed. Closeup crops full scene; no diagnostics or hidden torso/cloak.'});print('FULL_MODEL_RENDERED',name,flush=True)
assert sha(C)==manifest['candidate_sha256'];(O/'MEDIA_RECEIPT_LEVEL.json').write_text(json.dumps({'source':C.relative_to(R).as_posix(),'source_sha256':sha(C),'frame':0,'views':records,'appearance_visibility_unchanged':visibility,'limits':'Static full-model preview. No pose/geometry/attachment edit or new motion/game approval.'},indent=2)+chr(10));print('MODEL_PREVIEWS_COMPLETE',flush=True)
