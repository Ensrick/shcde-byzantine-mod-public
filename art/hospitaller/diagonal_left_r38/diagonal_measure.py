"""Narrow diagonal direction and whole-arm excursion, not human-quality approval."""
import math
import numpy as np


def classify(rows):
    high=next(row for row in rows if row['frame']==145.)
    hit=next(row for row in rows if row['frame']==161.)
    a,b=[np.array(row['arm_chain']['ForeArm'])-row['arm_chain']['Arm'] for row in (high,hit)]
    upper=math.degrees(math.acos(float(np.clip(np.dot(a,b)/np.linalg.norm(a)/np.linalg.norm(b),-1,1))))
    drop=high['arm_chain']['Hand'][2]-hit['arm_chain']['Hand'][2]
    lateral=high['arm_chain']['Hand'][0]-hit['arm_chain']['Hand'][0]
    first,last=high['blade_axis'],hit['blade_axis']
    passed=(all(math.isfinite(value) for value in (upper,drop,lateral,*first,*last)) and
        first[0]>.3 and first[2]>.4 and last[0]<-.25 and last[1]<-.7 and last[2]<-.35 and
        upper>95 and drop>1.3 and lateral>.6)
    return dict(passed=passed,upper_arm_sweep_degrees=upper,hand_descent=drop,hand_left_to_right_travel=lateral,
        high_blade=first,finish_blade=last,minimum_tip_z=min(row['blade_tip'][2] for row in rows),
        scope='Actual saved direction/excursion diagnostic only; no universal anatomy or author motion approval.')
