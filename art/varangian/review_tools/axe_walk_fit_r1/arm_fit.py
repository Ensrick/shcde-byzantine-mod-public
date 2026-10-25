"""Whole native arm abduction; no forearm, wrist, digit or scale fitting."""
import bpy,math
from mathutils import Matrix,Vector
def outward(rig,degrees):
    assert math.isfinite(degrees) and 0<=degrees<=18,'Outside this task\'s bounded arm-fit study'
    bone=rig.pose.bones['upperarm_l']
    rest=rig.data.bones['spine_03'].matrix_local.to_3x3()
    axis=(rig.pose.bones['spine_03'].matrix.to_3x3()@rest.inverted()@Vector((0,-1,0))).normalized()
    m=bone.matrix.copy();p=m.translation.copy()
    bone.matrix=Matrix.Translation(p)@Matrix.Rotation(math.radians(degrees),4,axis)@Matrix.Translation(-p)@m
    bpy.context.view_layer.update()
