"""Actual shield frame, diagonal shaft: no pose or mesh edits."""
import math
from mathutils import Matrix,Vector
def fit(rig,shield,lance,angle_deg=45):
    S=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    up=shield.matrix_world.to_3x3().col[2].normalized()
    out=(-shield.matrix_world.to_3x3().col[1]).normalized()
    right=shield.matrix_world.to_3x3().col[0].normalized()
    assert max(abs(up.dot(out)),abs(up.dot(right)),abs(right.dot(out)))<1e-5
    axis=(up*math.cos(math.radians(angle_deg))-right*math.sin(math.radians(angle_deg))).normalized()
    lat=axis.cross(out).normalized()
    rot=Matrix((tuple(lat),tuple(out),tuple(axis))).transposed().to_4x4()
    dg=__import__('bpy').context.evaluated_depsgraph_get();ev=shield.evaluated_get(dg);me=ev.to_mesh()
    inner=min((ev.matrix_world@p.co-S.translation).dot(out) for p in me.vertices);ev.to_mesh_clear()
    center=shield.matrix_world.translation.copy();center+=out*(inner-(center-S.translation).dot(out)-.009)
    L=Matrix.Translation(center)@rot@Matrix.Translation((0,0,-1.6))
    return S.inverted()@L,dict(angle_deg=angle_deg,shaft_under_inner_face_m=.009,actual_shield_frame=True,tip_toward_negative_shield_x=True)
def audit(shield,lance):
    up=shield.matrix_world.to_3x3().col[2].normalized();normal=(-shield.matrix_world.to_3x3().col[1]).normalized()
    axis=lance.matrix_world.to_3x3().col[2].normalized()
    return dict(angle_from_shield_up_deg=math.degrees(axis.angle(up)),axis_normal_dot=float(axis.dot(normal)))
def require_diagonal(row):
    assert 35<=row['angle_from_shield_up_deg']<=55,('Not diagonal across shield',row)
    assert abs(row['axis_normal_dot'])<1e-5,('Points away from back',row)
