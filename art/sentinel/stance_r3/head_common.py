import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'hoplite_body_candidate'),str(HERE.parent/'stance_r1')]
import common as base,review as render,carry
SOURCE=HERE.parent/'stance_r2/Sentinel_Standing_Carry_R2.blend'
CANDIDATE=HERE/'Sentinel_Head_Forward_R3.blend'
SOURCE_ACTION='Sentinel_Standing_Carry_R2_Study'
ACTION='Sentinel_Standing_Carry_R3_Study'
def measure(rig):
    ctx=carry.b1.Ctx();tf=carry.b2.torso_frame(ctx);front=-tf['dep'];front.z=0;front.normalize();head=rig.pose.bones['Head'];rest=rig.data.bones['Head'].matrix_local
    face=(head.matrix.to_3x3()@rest.to_3x3().inverted()@Vector((0,-1,0))).normalized();flat=Vector((face.x,face.y,0)).normalized()
    return {'face_direction_armature':list(face),'chest_forward_horizontal':list(front),'head_to_chest_yaw_deg':math.degrees(math.atan2(Vector((0,0,1)).dot(front.cross(flat)),front.dot(flat))),'gaze_pitch_deg':math.degrees(math.asin(max(-1,min(1,face.z))))}
def pose_source():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));rig=bpy.data.objects[base.RIG];carry.b1.ac.play(rig,bpy.data.actions[SOURCE_ACTION]);bpy.context.scene.frame_set(1);return rig
