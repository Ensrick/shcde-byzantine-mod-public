"""Relocate the cape's sewn upper edge from the upper arms to the shoulders."""
import numpy as np
import back_fit


def pattern(points):
    result = points.copy()
    row = np.arange(len(points)) // 41
    lift = .18 * np.maximum(1 - row / 12, 0)
    collar = .35 * np.maximum(1 - row / 6, 0)
    center = np.array((.9145, .02225))
    result[:, :2] = center + (points[:, :2] - center) * (1 - collar[:, None])
    result[:, 2] += lift
    return result


def fit(initial, faces, colliders):
    seeded = pattern(initial)
    fitted, report = back_fit.fit(seeded, faces, colliders, radial=True, limit=.18)
    report.update(shoulder_attachment_lift_m=.18, upper_edge_narrowing=.35,
                  lower_twenty_rows_unchanged_by_pattern=True)
    return fitted, report
