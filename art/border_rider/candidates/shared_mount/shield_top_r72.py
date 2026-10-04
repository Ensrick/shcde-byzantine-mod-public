"""Tip the upper shield rim toward the forearm; preserve R71 anatomical attachment; a bounded face-yaw clearance fit."""
import sys,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shield_inward_r70 as prior
source=prior.source;c=prior.c;base=prior.base
OUT=HERE.parents[1]/'review/shield_top_r72'

def mount(s,top_degrees,distal_m=.012,face_degrees=-5):
    # Local +Y of the calibrated forearm is elbow -> wrist. Its positive
    # rotation is a pitch about the shield's horizontal axis, bringing the
    # upper rim toward the back/arm. R70's local-Y face yaw remains -5 degrees.
    cant=Matrix.Translation(prior.PIVOT)@Matrix.Rotation(math.radians(face_degrees),4,'Y')@Matrix.Translation(-prior.PIVOT)
    roll=Matrix.Rotation(math.radians(8+top_degrees),4,'Y')@s['mount']
    roll.translation.y+=distal_m
    return roll@cant

def apply(s,f,top_degrees,distal_m=.012,face_degrees=-5,targets=None):
    fitted=mount(s,top_degrees,distal_m,face_degrees);original=mount(s,4,.012,-5)
    bone=s['stage'].sc.rig.matrix_world@f['pose'].m['lowerarm_l']
    s['shield'].matrix_basis=bone@fitted;bpy.context.view_layer.update()
    normal=(bone@original).to_3x3().col[2].normalized()
    # These board-local witnesses identify the upper/lower edge independently
    # of apparent pattern rotation in a camera view. Measure relative to centre.
    edge=Vector((0,.4,0))
    displacement=(bone@fitted).to_3x3()@edge-(bone@original).to_3x3()@edge
    inward=-displacement.dot(normal)
    return dict(top_degrees=top_degrees,distal_m=distal_m,face_degrees=face_degrees,upper_edge_inward_m=inward,
        contacts=prior.contacts(s,targets or prior.target_trees(s)),mount=list(map(list,fitted)))
