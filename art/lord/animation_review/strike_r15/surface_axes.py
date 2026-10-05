"""Measure a hand axis after the actual piecewise post-skin stature map.

Forward height_direction expects a PRE-map point. Passing an already mapped
palm can choose the wrong side of the neck transition. Transform two nearby
points instead; this also accounts for the hand driver's retained scale.
"""
from mathutils import Vector
def channel(bindings,hand_world,palm_local,axis_local):
 p=Vector(palm_local);a=Vector(axis_local).normalized()*.005
 return (bindings.forward_height(hand_world@(p+a))-bindings.forward_height(hand_world@(p-a))).normalized()
