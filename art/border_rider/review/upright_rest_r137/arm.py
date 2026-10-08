import math,numpy as np
from mathutils import Vector
import straight_jab_r47 as jab
class Arm(jab.Arm):
    def __init__(self, *args):
        super().__init__(*args)
        # Upright carry profile: use the existing guarded distal roll, with a tighter
        # wrist workspace including the unchanged source carry. Native bone constraints are never widened.
        self.hi[4] = 68
        self.lo[5:] = (-26, -12)
        self.hi[5:] = (26, 12)
    def solve_salute(self, target, direction, parent, seed, right):
        target = np.array(target, float)
        direction = np.array(Vector(direction).normalized(), float)
        right = np.array(right, float)
        hinge = np.array(self.hinge, float)
        rest = np.array(seed, float)
        x = np.clip(rest, self.lo, self.hi)
        def error(v):
            m, grip, axis, palm = self.features64(v, parent)
            s, e = m['upperarm_r'][:3, 3], m['lowerarm_r'][:3, 3]
            u = e - s; u /= np.linalg.norm(u)
            h = m['upperarm_r'][:3, :3] @ hinge; h /= np.linalg.norm(h)
            guide = right - u * np.dot(right, u); guide /= np.linalg.norm(guide)
            return np.r_[(grip - target) * 45, (axis - direction) * 70,
                max(0, .04 - np.dot(e - s, right)) * 110,
                max(0, math.cos(math.radians(30)) - np.dot(h, guide)) * 100,
                (v - rest) * np.array([.004, .004, .004, .002, .004, .009, .009])]
        best = (float('inf'), x.copy())
        for _ in range(170):
            residual = error(x); score = float(residual @ residual)
            if score < best[0]: best = score, x.copy()
            j = jab.r.bounded_jacobian(error, x, self.lo, self.hi, eps=.02)
            gradient = j.T @ residual
            free = ~(((x <= self.lo + 1e-7) & (gradient > 0)) | ((x >= self.hi - 1e-7) & (gradient < 0)))
            step = np.zeros(7)
            if np.any(free):
                jf = j[:, free]
                step[free] = np.linalg.solve(jf.T @ jf + np.eye(sum(free)) * .001, -gradient[free])
            step *= min(1, 5 / max(1e-9, float(np.max(np.abs(step)))))
            candidate = x.copy()
            for scale in (1, .5, .2, .05, .01):
                trial = np.clip(x + step * scale, self.lo, self.hi)
                if float(error(trial) @ error(trial)) < score:
                    candidate = trial; break
            if np.linalg.norm(candidate - x) < .0001: break
            x = candidate
        x = best[1]
        m, p, d, palm = self.features(x, parent)
        s, e = (m[n].translation for n in ('upperarm_r', 'lowerarm_r'))
        u = (e - s).normalized()
        h = (m['upperarm_r'].to_3x3() @ self.hinge).normalized()
        right = Vector(right); guide = (right - u * right.dot(u)).normalized()
        return x, dict(target_error_m=(p - Vector(target)).length,
            shaft_angle_deg=math.degrees(d.angle(Vector(direction))), grip=list(p), shaft=list(d),
            elbow_outward_m=(e - s).dot(right), hinge_guide_deg=math.degrees(h.angle(guide)),
            controls=x.tolist(), score=best[0])
