"""Small outward sheath mount correction; the weapon geometry and roll stay intact."""
import math
import bpy
from mathutils import Matrix,Vector

OUTWARD_M=.03
TILT_DEGREES=7
def apply():
    root=bpy.data.objects['SPATHION_SHEATHED__mouth_grip_origin']
    baseline=root.matrix_world.copy();mouth=baseline@Vector((0,0,.096))
    # Character +X is its left/outside. Pivot about the actual sheath mouth;
    # rotate about world Y so the grip moves outward rather than into the torso.
    root.matrix_world=Matrix.Translation(Vector((OUTWARD_M,0,0)))@Matrix.Translation(mouth)@Matrix.Rotation(math.radians(TILT_DEGREES),4,'Y')@Matrix.Translation(-mouth)@baseline
    bpy.context.view_layer.update()
    return dict(root=root.name,outward_m=OUTWARD_M,tilt_degrees=TILT_DEGREES,
                pivot_world=list(mouth),before=[list(r) for r in baseline],after=[list(r) for r in root.matrix_world])
