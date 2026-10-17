"""Actual humerus contribution, not weapon arc alone or universal biomechanics."""
import math
import numpy as np


def measure(rows):
    phases=[row for row in rows if 145.<=row['frame']<=161.]
    high=next(row for row in phases if row['frame']==145.)
    hit=next(row for row in phases if row['frame']==161.)
    def upper(row):
        chain=row['arm_chain']
        v=np.array(chain['ForeArm'])-chain['Arm']
        return v/np.linalg.norm(v)
    def angle(a,b):
        return math.degrees(math.acos(float(np.clip(np.dot(a,b),-1,1))))
    u=[upper(row) for row in phases]
    sweep=angle(u[0],u[-1])
    path=sum(angle(a,b) for a,b in zip(u,u[1:]))
    elbow_high=np.array(high['arm_chain']['ForeArm'])-high['arm_chain']['Arm']
    elbow_hit=np.array(hit['arm_chain']['ForeArm'])-hit['arm_chain']['Arm']
    drop=float(elbow_high[2]-elbow_hit[2])
    finished=float(elbow_hit[2])
    blade=angle(high['blade_axis'],hit['blade_axis'])
    finite=all(math.isfinite(v) for v in (sweep,path,drop,finished,blade))
    passed=finite and sweep>110 and drop>.9 and finished<-.45 and blade>150
    return dict(passed=passed,upper_arm_endpoint_sweep_degrees=sweep,
        upper_arm_direction_path_degrees=path,shoulder_relative_elbow_drop=drop,
        finish_elbow_relative_z=finished,blade_sweep_degrees=blade,
        scope='Action-specific whole-arm contribution diagnostic, not anatomy/contacts/timing/author approval.')
