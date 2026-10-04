"""Tip the upper shield rim toward the forearm; preserve R73 pose; bounded rigid forearm clearance fit."""
import sys,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shield_inward_r70 as prior
source=prior.source;c=prior.c;base=prior.base
OUT=HERE.parents[1]/'review/shield_top_r74'

def mount(s,top_degrees,distal_m=.011,face_degrees=-4,outward_m=0,upper_m=0):
    # Preserve the R73 board centre during the extra pitch. Forearm-local +Y
    # remains the elbow-to-wrist (shield-horizontal) pitch axis. Translate only
    # for explicitly bounded clearance fitting, never alter the arm solver proxy.
    cant=Matrix.Translation(prior.PIVOT)@Matrix.Rotation(math.radians(face_degrees),4,'Y')@Matrix.Translation(-prior.PIVOT)
    original=Matrix.Rotation(math.radians(16),4,'Y')@s['mount']
    original.translation.y+=.010
    original=original@cant
    original.translation+=original.to_3x3().col[2].normalized()*.004
    original.translation+=original.to_3x3().col[1].normalized()*.002
    centre=original@prior.PIVOT
    turn=Matrix.Translation(centre)@Matrix.Rotation(math.radians(top_degrees-8),4,'Y')@Matrix.Translation(-centre)
    fitted=turn@original
    fitted.translation.y+=distal_m-.010
    fitted.translation+=fitted.to_3x3().col[2].normalized()*(outward_m-.004)
    fitted.translation+=fitted.to_3x3().col[1].normalized()*(upper_m-.002)
    return fitted

def apply(s,f,top_degrees,distal_m=.011,face_degrees=-4,outward_m=0,upper_m=0,targets=None):
    fitted=mount(s,top_degrees,distal_m,face_degrees,outward_m,upper_m);original=mount(s,8,.010,-4,.004,.002)
    bone=s['stage'].sc.rig.matrix_world@f['pose'].m['lowerarm_l']
    s['shield'].matrix_basis=bone@fitted;bpy.context.view_layer.update()
    normal=(bone@original).to_3x3().col[2].normalized()
    # These board-local witnesses identify the upper/lower edge independently
    # of apparent pattern rotation in a camera view. Measure relative to centre.
    edge=Vector((0,.4,0))
    displacement=(bone@fitted).to_3x3()@edge-(bone@original).to_3x3()@edge
    inward=-displacement.dot(normal)
    absolute=(bone@fitted)@edge-(bone@original)@edge
    centre=(bone@fitted)@prior.PIVOT-(bone@original)@prior.PIVOT
    return dict(top_degrees=top_degrees,distal_m=distal_m,face_degrees=face_degrees,outward_m=outward_m,upper_m=upper_m,upper_edge_inward_m=inward,absolute_upper_inward_m=-absolute.dot(normal),centre_travel_m=centre.length,
        contacts=prior.contacts(s,targets or prior.target_trees(s)),mount=list(map(list,fitted)))
