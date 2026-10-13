"""Rigid axe mounting on the source fist axis; never change arm/hand channels."""
import bpy
from mathutils import Matrix,Vector
def fit_mount(rig,sword,axe):
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
 axis=(sword.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
 forward=Vector((0,-1,0));edge=(forward-axis*axis.dot(forward)).normalized();normal=edge.cross(axis).normalized()
 world=Matrix((normal,edge,axis)).transposed().to_4x4();world.translation=sword.matrix_world.translation
 return hand.inverted()@world
def place(rig,axe,mount):
 axe.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount
 bpy.context.view_layer.update()
