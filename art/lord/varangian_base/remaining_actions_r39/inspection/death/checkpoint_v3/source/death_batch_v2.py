"""Death-specific phase-batched residual; source FK/bounds stay unchanged.

One batch is the same phase evaluated at finite-difference controls. This is
not the attack residual and does not replace scalar/native final guards.
"""
import numpy as np
from batched_fk import BatchedArmModel


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def rotation(a):
    return a[..., :3, :3] / np.linalg.norm(a[..., :3, :3], axis=-2, keepdims=True)


def smooth(a, b, t):
    u = float(np.clip((t - a) / (b - a), 0, 1))
    return u * u * (3 - 2 * u)


class DeathBatch:
    def __init__(self, model, relative, worlds, palm_targets, directions):
        self.model = model
        self.batch = BatchedArmModel(model)
        self.relative = relative
        self.worlds = worlds
        self.palms = palm_targets
        self.directions = directions

    def residual(self, values, index, seed):
        t = index / 2
        frames = self.batch.fk_many(values, full=False)
        world = self.worlds[index]
        cups = {s: world @ frames['hand_' + s] @ self.model.palms[s]
                for s in ('l', 'r')}
        r, l = cups['r'], cups['l']
        expected = r @ self.relative
        targets = self.palms[index]
        parts = []
        if t <= 21:
            parts.extend([
                50000 * (l[:, :3, 3] - expected[:, :3, 3]),
                5000 * (rotation(l) - rotation(expected)).reshape(len(values), -1),
                600 * (r[:, :3, 3] - targets[1, :3, 3]),
                300 * (rotation(r) - rotation(targets[1])).reshape(len(values), -1),
            ])
        else:
            # Only position follows the released old palm. Its old wrist roll
            # cannot be imposed on a current original neutral wrist.
            alpha = smooth(21, 24, t)
            palm_weight = 1 - smooth(24, 36, t)
            direction_weight = smooth(21, 30, t)
            left_goal = (1-alpha) * expected[:, :3, 3] + alpha * targets[0, :3, 3]
            for j, s in enumerate(('l', 'r')):
                cup = cups[s]
                goal = left_goal if s == 'l' else targets[1, :3, 3]
                if palm_weight > 0:
                    parts.append(1200 * palm_weight * (cup[:, :3, 3] - goal))
                upper = world @ frames['upperarm_' + s]
                lower = world @ frames['lowerarm_' + s]
                hand = world @ frames['hand_' + s]
                actual = np.stack([
                    unit(lower[:, :3, 3] - upper[:, :3, 3]),
                    unit(hand[:, :3, 3] - lower[:, :3, 3]),
                    unit(lower[:, :3, 0]),
                ], axis=1)
                parts.extend([
                    300 * direction_weight * (actual[:, :2] - self.directions[index, j, :2]).reshape(len(values), -1),
                    60 * direction_weight * (actual[:, 2] - self.directions[index, j, 2]),
                ])
        parts.append(5 * (values - seed))
        return np.concatenate(parts, axis=1)


def fit_batch(fun, start, lo, hi, iterations=100):
    """Same clipped finite-difference LM law as scalar fit, batched columns."""
    x = np.clip(start, lo + 1e-7, hi - 1e-7)
    lam = .01
    eps = 1e-5
    for iteration in range(iterations):
        probes = np.tile(x, (len(x)+1, 1))
        probes[1:] += eps * np.eye(len(x))
        rows = fun(probes)
        residual = rows[0]
        cost = float(residual @ residual)
        jac = ((rows[1:] - residual) / eps).T
        gradient = jac.T @ residual
        if np.max(abs(gradient)) < 1e-7:
            break
        h = jac.T @ jac
        step = np.linalg.solve(h + np.diag(np.maximum(np.diag(h), 1)) * lam, -gradient)
        y = np.clip(x + step, lo + 1e-7, hi - 1e-7)
        new = fun(y[None])[0]
        if float(new @ new) < cost:
            if np.linalg.norm(y-x) < 1e-8:
                x = y
                break
            x = y
            lam = max(1e-6, lam*.5)
        else:
            lam = min(1e8, lam*5)
    r = fun(x[None])[0]
    return x, float(r @ r), iteration+1
