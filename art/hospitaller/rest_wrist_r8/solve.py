"""Analytic orientation-first audition, without touching Blender pose controls."""
import math

from mathutils import Matrix, Quaternion, Vector
from guard import frame


def candidates_for_grip(rig, guard, upper_rest, lower_rest, hand_rest, old_hand, sword_axis, a, old_c, l1, l2, blade_points):
    world_q = rig.matrix_world.to_quaternion()
    hinge_in_lower = guard.calibration['lower_rest'].inverted() @ guard.calibration['normal']
    profile = guard.native_profile()
    source_q = old_hand.to_quaternion()
    source_direction = source_q @ sword_axis
    wrists = [Quaternion()]
    for angle in (10,20):
        for azimuth in range(0,360,45):
            axis = Vector((math.cos(math.radians(azimuth)),0,math.sin(math.radians(azimuth))))
            wrists.append(Quaternion(axis,math.radians(angle)))
    results = []
    closest = []
    trials = 0
    for bx in (-.2,0,.2):
        for by in (-.4,-.6,-.8):
            direction = Vector((bx,by,-math.sqrt(1-bx*bx-by*by)))
            aligned = source_direction.rotation_difference(direction) @ source_q
            for roll in range(0,360,15):
                hq = Quaternion(direction,math.radians(roll)) @ aligned
                for wrist in wrists:
                    lq = world_q.inverted() @ hq @ wrist.inverted() @ hand_rest.inverted()
                    v = lq @ Vector((0,1,0))
                    if math.degrees((world_q @ v).angle(hq @ Vector((0,1,0))))>30:
                        continue
                    for fore_roll in (0,-20,20,-40,40,-60,60):
                        expected = lq @ Quaternion(Vector((0,1,0)),math.radians(-fore_roll))
                        normal = expected @ hinge_in_lower
                        for flex in range(10,131,10):
                            trials += 1
                            u = Quaternion(normal,math.radians(-flex)) @ v
                            uq = (frame(normal,u) @ guard.calibration['upper_calibration']).to_quaternion()
                            _,twist = (upper_rest.inverted() @ uq).to_swing_twist('Y')
                            if abs(math.degrees(twist))>74.9:
                                continue
                            raw = (uq @ lower_rest).inverted() @ lq
                            euler = raw.to_euler('XYZ')
                            if any(not profile['min_'+axis]+1e-5<=value<=profile['max_'+axis]-1e-5
                                   for axis,value in zip(('x','y','z'),euler)):
                                continue
                            elbow = a+l1*u
                            c = elbow+l2*v
                            delta = (c-old_c).length
                            if len(closest)<5 or delta<closest[-1]['delta']:
                                closest.append(dict(delta=delta,wrist=list(c),elbow=list(elbow),flex=flex,fore_roll=fore_roll,blade=list(direction)))
                                closest.sort(key=lambda r:r['delta'])
                                closest=closest[:5]
                            if delta>.7 or not -1.5<c.x<-.65 or c.y<-.6 or c.y>.3 or not 2.4<c.z<3.3:
                                continue
                            desired = Matrix.LocRotScale(rig.matrix_world @ c,hq,old_hand.to_scale())
                            bottom = min((desired @ p).z for p in blade_points)
                            if bottom<.04:
                                continue
                            score = 3*delta + math.degrees(wrist.angle)*.035 + abs(fore_roll)*.012 + abs(direction.x)*.5
                            results.append((score,uq,lq,hq,c,elbow,dict(solver='orientation-first',
                                wrist_bend_trial=math.degrees(wrist.angle),wrist_roll_trial=0,forearm_roll_trial=fore_roll,
                                flex_trial=flex,offset=list(c-old_c),blade_direction=list(direction),bottom=bottom)))
    print(dict(inverse_trials=trials,eligible=len(results),closest=closest),flush=True)
    return results
