"""Narrow actual-weapon choreography diagnostic, separate from native anatomy."""
import math


def classify(rows):
    high=next(row for row in rows if row['frame']==145.)
    hit=next(row for row in rows if row['frame']==161.)
    down=high['arm_chain']['Hand'][2]-hit['arm_chain']['Hand'][2]
    values=[down,*high['blade_axis'],*hit['blade_axis']]
    passed=(all(math.isfinite(value) for value in values) and
        high['blade_axis'][1]>.45 and high['blade_axis'][2]>.55 and
        hit['blade_axis'][1]<-.7 and hit['blade_axis'][2]<-.45 and down>1.5)
    return dict(passed=passed,hand_drop=down,high_blade=high['blade_axis'],finish_blade=hit['blade_axis'],
        minimum_tip_z=min(row['blade_tip'][2] for row in rows),
        scope='Actual saved weapon pose/hand excursion; not anatomical or human-quality approval.')
