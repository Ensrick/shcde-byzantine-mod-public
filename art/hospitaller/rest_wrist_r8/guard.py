"""Additional purpose/comfort checks for this sword-down static rest only."""
import importlib.util
import math
from pathlib import Path

from mathutils import Vector

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('protected_r7_guard', HERE.parent/'rest_elbow_r7/guard.py')
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
P = native.P
frame = native.frame
observation = native.observation


class RestGuard(native.RestGuard):
    def __init__(self, rig, sword_axis):
        super().__init__(rig)
        self.sword_axis = Vector(sword_axis).normalized()

    def check(self):
        measured = super().check()
        hand = self.rig.pose.bones[P+'RightHand']
        blade = self.rig.matrix_world.to_quaternion() @ hand.matrix.to_quaternion() @ self.sword_axis
        measured.update(blade_direction=list(blade), blade_forward=-blade.y)
        # These are intentional rest-style bounds, not universal human ROM.
        if abs(measured['wrist_twist']) > 15:
            raise ValueError('Rest wrist axial roll exceeds 15 degrees: '+str(measured))
        if measured['wrist_bend'] > 30:
            raise ValueError('Rest wrist bend exceeds 30 degrees: '+str(measured))
        if blade.z > -.6 or -blade.y < .2 or abs(blade.x) > .4:
            raise ValueError('Rest blade must point down and forward: '+str(measured))
        return measured
