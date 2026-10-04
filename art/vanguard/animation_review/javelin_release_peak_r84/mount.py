"""Exact held palm socket; independent baked preview flight after release."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Matrix
def attach(rig,jav,socket):
 name='R84_Right_Palm_Javelin_Socket';assert name not in bpy.data.objects
 scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 target=bpy.data.objects.new(name,None);scene.collection.objects.link(target)
 target.empty_display_type='PLAIN_AXES';target.empty_display_size=.035
 target.parent=rig;target.parent_type='BONE';target.parent_bone='hand_r';target.matrix_parent_inverse=Matrix.Identity(4);target.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update()
 desired=rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket
 target.matrix_basis=target.matrix_world.inverted()@desired;bpy.context.view_layer.update()
 constraint=jav.constraints.new('COPY_TRANSFORMS');constraint.name='R84_Held_Javelin_Palm';constraint.target=target;constraint.target_space='WORLD';constraint.owner_space='WORLD';constraint.mix_mode='REPLACE'
 for frame,value in ((1,1.),(58,0.)):
  constraint.influence=value;constraint.keyframe_insert('influence',frame=frame)
 # Keep the release event in the existing Blender 4.4 object-action slot.
 from bpy_extras import anim_utils
 action=jav.animation_data.action;bag=anim_utils.action_get_channelbag_for_slot(action,jav.animation_data.action_slot)
 for curve in bag.fcurves:
  if 'R84_Held_Javelin_Palm' in curve.data_path:
   for p in curve.keyframe_points:p.interpolation='CONSTANT'
 for f in (1,11,22,38,50,57.5):
  scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();palm=rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket
  assert (target.matrix_world.translation-palm.translation).length<1e-5
  assert (jav.matrix_world.translation-palm.translation).length<1e-5,(f,jav.matrix_world.translation,palm.translation)
 scene.frame_set(1);bpy.context.view_layer.update();return target.name
if __name__=='__main__':
 HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(bpy.data.filepath)==m['sha256']
 target=attach(bpy.data.objects[m['rig']],bpy.data.objects['Vanguard_Javelin_Throw'],Matrix(m['overhand_socket_hand_local']))
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=m['scene'],compress=True)
 m.update(sha256=sha(m['scene']),held_attachment={'socket_object':target,'bone':'hand_r','constraint':'R84_Held_Javelin_Palm','release_frame':58,'interpolation':'CONSTANT','preserves_original_palm_socket':True})
 (HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R84 exact held mount saved',m['sha256'],flush=True)
