"""Transactional mounted-rest edits: angle bounds PLUS chest clearance.

This profile is for a relaxed mace arm, not an overhead attack or shield arm.
Native constraints additionally block raw legacy-bone transforms. Direct control
edits can still put a shoulder into the torso; run require_safe before exporting.
"""
import bpy,json
from mathutils import Matrix
import controls,guard

SOCKET='Cataphract_Right_Palm_Socket_R1'

def install_socket(rig,mace,mount):
 socket=bpy.data.objects.new(SOCKET,None);bpy.context.scene.collection.objects.link(socket)
 socket.empty_display_type='ARROWS';socket.empty_display_size=.04
 c=socket.constraints.new('COPY_TRANSFORMS');c.name='Follow actual right palm frame'
 c.target=rig;c.subtarget='hand_r';c.owner_space='WORLD';c.target_space='WORLD'
 bpy.context.view_layer.update()
 mace.parent=socket;mace.matrix_parent_inverse=Matrix.Identity(4);mace.matrix_basis=mount
 bpy.context.view_layer.update()
 return socket

def require_safe(rig,setup):
 controls.validate(rig,setup)
 socket=bpy.data.objects.get(SOCKET)
 c=socket.constraints.get('Follow actual right palm frame') if socket else None
 if c is None or c.type!='COPY_TRANSFORMS' or c.mute or c.influence!=1 or c.target!=rig or c.subtarget!='hand_r' or c.owner_space!='WORLD' or c.target_space!='WORLD':
  raise ValueError('Unprotected/missing palm socket')
 if bpy.data.objects['Cataphract_Mace'].parent!=socket:raise ValueError('Detached mace')
 bpy.context.view_layer.update()
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
 if max(abs(a-b) for x,y in zip(hand,socket.matrix_world) for a,b in zip(x,y))>3e-6:
  raise ValueError('Palm socket does not follow actual hand')
 return guard.require(rig)

def set_rest(rig,setup,**request):
 before={n:rig.pose.bones[n].matrix_basis.copy() for n in setup['controls'].values()}
 try:
  controls.set_pose(rig,setup,**request)
  return require_safe(rig,setup)
 except Exception:
  for n,m in before.items():rig.pose.bones[n].matrix_basis=m
  bpy.context.view_layer.update()
  raise
