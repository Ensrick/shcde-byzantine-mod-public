"""Move only imported shield to authored grip-channel landmarks."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(H.parent/'design_r15')]
import gear_kit as gk,render_sprites as rs,preservation as pv
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());p=Path(m['candidate']);assert sha(p)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
geometry=pv.geometry_snapshot();poses=pv.poses();worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects if o.name not in m['shield_parts']}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];matrix=rig.matrix_world@rig.pose.bones['hand_l'].matrix
landmarks=json.loads((H/'grip_landmarks.json').read_text());probe=json.loads((H/'probe.json').read_text())
axis=(matrix.to_3x3()@(-Vector(landmarks['channel_axis_hand_local']))).normalized();out=(matrix.to_3x3()@Vector((-.9887530208,0,-.1495576203))).normalized();out=(out-axis*out.dot(axis)).normalized();up=axis;right=up.cross(out).normalized();rotation=Matrix((right,-out,up)).transposed().to_4x4()
grip=Vector(landmarks['channel_center_hand_local']);anchor=matrix@grip;s=.60/.8602079153;fit=Matrix.Translation(anchor)@rotation@Matrix.Scale(s,4)@Matrix.Translation((0,.017,.008))
for row in probe['shield']['objects']:
 o=bpy.data.objects['Mameluke_Original_Round_'+row['name']+'_R16'];o.matrix_world=fit@Matrix(row['world'])
bpy.context.view_layer.update();assert pv.geometry_snapshot()==geometry and pv.poses()==poses
for n,w in worlds.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6,n
expected={n:bpy.data.objects[n].matrix_world.copy() for n in m['shield_parts']};bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);m['candidate_sha256']=sha(p);m['hand_grip_anchor_local']=list(grip);m['hand_grip_channel_axis_local']=landmarks['channel_axis_hand_local'];m['shield_fit_matrix']=list(map(list,fit));m['handle_mount_reference']='Authored UAL2 original closed-finger joint circles, measured in the source hand frame; actual render review still required'
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
for n,w in expected.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6,n
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## refit saved',m['candidate_sha256'],flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,18);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.use_motion_blur=False;cam=gk.ensure_camera('R16_Handle_Proof')
for o in bpy.context.scene.objects:
 if o.type=='MESH' and (o.name.startswith('Cataphract_R') or o.name.startswith('Kenchoo_')):o.hide_render=True
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];center=rig.matrix_world@((rig.pose.bones['hand_l'].head+rig.pose.bones['hand_l'].tail)*.5)
gk.aim_camera(cam,center,Vector((.85,.45,-.1)).normalized(),.65);gk.render_png(cam,H/'review/handle_channel_proof.png',(760,760));print('## handle proof rendered',flush=True)
