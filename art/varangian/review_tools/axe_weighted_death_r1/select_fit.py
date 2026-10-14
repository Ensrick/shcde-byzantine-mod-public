"""Combine collision-clear fitted board with the independent floor-only axe drop.

The shield's numeric impact-turn flag needs actual visual assessment. It cannot
by itself establish that this path is worse than the approved quick board roll.
"""
import bpy,sys
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
source=O/'failures/shield_anticipation/body_shield.blend';p=read('axe_physics.json');assert not (O/'fit_candidate.blend').exists();bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;turn=bpy.data.objects[TURN];axe=bpy.data.objects[AXE];axe.animation_data_clear();axe.parent=turn;axe.parent_type='OBJECT';axe.parent_bone='';axe.matrix_parent_inverse=Matrix.Identity(4);axe.rotation_mode='QUATERNION';keys={};prev=None
for row in p['rows']:
 l,q,s=(turn.matrix_world.inverted()@Matrix(row['matrix'])).decompose();q.make_compatible(prev or q);prev=q.copy()
 for path,values in [('location',l),('rotation_quaternion',q),('scale',s)]:
  for j,v in enumerate(values):keys.setdefault((path,j),[]).extend([row['frame'],float(v)])
ac.write_keys('Independent native free axe drop - fitted board variant',axe,keys);sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'fit_candidate.blend'),compress=True)
write('fit_receipt.json',{'candidate':'fit_candidate.blend','candidate_sha256':sha(O/'fit_candidate.blend'),'board_input':source.relative_to(R).as_posix(),'board_input_sha256':sha(source),'axe_physics_receipt_sha256':sha(O/'axe_physics.json'),'scope':'Collision-clear board fit with unchanged body/normal hands/continuous cloak; same independent native floor-only axe samples. Numeric36deg half-frame board turn at31 requires full visual review.','author_approved':False});print('FIT_VARIANT_SAVED',flush=True)
