"""Reopen-derived-blend static grip audit using shared numeric preflight."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


HERE=Path(__file__).resolve().parent
ART=HERE.parents[2]
EXPECTED=HERE/'Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend'
assert Path(bpy.data.filepath).resolve()==EXPECTED.resolve()
sys.path.insert(0,str(ART/'tools'))
import grip_quality  # noqa: E402


scene=bpy.context.scene
scene.frame_set(16)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
arms=bpy.data.objects['Male_Peasant_Arms']
spear=bpy.data.objects['Byzantine_Right_Hand_Spear']
report=grip_quality.check_grip(rig,arms,spear,0.0165)
row=(rig.matrix_world @ rig.pose.bones['pinky_01_r'].head -
     rig.matrix_world @ rig.pose.bones['index_01_r'].head).normalized()
axis=(spear.matrix_world.to_3x3() @ Vector((0,0,1))).normalized()
report['world_vertical_knuckle_error_deg']=min(
    row.angle(Vector((0,0,1))),row.angle(Vector((0,0,-1))))*180/3.141592653589793
report['spear_axis_world_vertical_error_deg']=min(
    axis.angle(Vector((0,0,1))),axis.angle(Vector((0,0,-1))))*180/3.141592653589793
manifest=json.loads((HERE/'attachment_frames_aligned.json').read_text(encoding='utf8'))
def make_frame(entry):
    return Matrix.Translation(Vector(entry['translation_m'])) @ Quaternion(entry['rotation_wxyz']).to_matrix().to_4x4()
body_socket=(rig.matrix_world @ rig.pose.bones['hand_r'].matrix @
             make_frame(manifest['body_sockets']['right_palm_shaft_grip']))
prop_socket=spear.matrix_world @ make_frame(manifest['prop_sockets']['spear_main_grip'])
report['socket_world_position_error_m']=(body_socket.translation-prop_socket.translation).length
report['marker_world_position_error_m']=(
    bpy.data.objects['SOCKET.RightPalm.ShaftGrip'].matrix_world.translation-
    prop_socket.translation).length
report['source_blend']=str(EXPECTED)
report['static_only']=True
assert report['passes_numeric_grip_gate']
assert report['socket_world_position_error_m']<1e-5
assert report['marker_world_position_error_m']<1e-5
path=HERE/'saved_grip_quality.json'
path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('GRIP_GATE',report['passes_numeric_grip_gate'])
print('ANGLE',report['knuckle_axis_error_deg'])
print('WORLD_ANGLE',report['world_vertical_knuckle_error_deg'])
print('SPEAR_AXIS_TILT',report['spear_axis_world_vertical_error_deg'])
print('SOCKET_ERROR_M',report['socket_world_position_error_m'])
for label,entry in report['finger_intrusion'].items():
    print('FINGER',label,'inside',entry['inside_shaft_vertices'],
          'deep',entry['deep_penetration_vertices'],
          'max_overlap_mm',entry['deepest_sampled_overlap_m']*1000,
          'contact',entry['surface_contact_vertices'])
for label,entry in report['palm_forearm_intrusion'].items():
    print('BODY',label,'inside',entry['inside_shaft_vertices'],
          'deep',entry['deep_penetration_vertices'],
          'max_overlap_mm',entry['deepest_sampled_overlap_m']*1000,
          'surface_clearance_mm',entry['min_sampled_surface_clearance_m']*1000)
