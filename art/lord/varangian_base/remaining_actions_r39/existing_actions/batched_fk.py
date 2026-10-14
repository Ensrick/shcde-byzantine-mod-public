"""Exact phase-batched mirror of unchanged ArmModel.fk, not another rig.

The parent/local-rest/basis multiplication law is identical to the scalar model.
Native Blender and frozen scalar guards remain final acceptance authorities.
"""
import numpy as np


def euler_many(values):
    x, y, z = values.T
    cx, sx = np.cos(x), np.sin(x)
    cy, sy = np.cos(y), np.sin(y)
    cz, sz = np.cos(z), np.sin(z)
    out = np.zeros((len(values), 4, 4), dtype=float)
    out[:, 0, 0] = cz * cy
    out[:, 0, 1] = cz * sy * sx - sz * cx
    out[:, 0, 2] = cz * sy * cx + sz * sx
    out[:, 1, 0] = sz * cy
    out[:, 1, 1] = sz * sy * sx + cz * cx
    out[:, 1, 2] = sz * sy * cx - cz * sx
    out[:, 2, 0] = -sy
    out[:, 2, 1] = cy * sx
    out[:, 2, 2] = cy * cx
    out[:, 3, 3] = 1.
    return out


class BatchedArmModel:
    def __init__(self, scalar_model):
        self.scalar = scalar_model
        self.control_indices = {}
        for index, (name, axis) in enumerate(scalar_model.controls):
            self.control_indices.setdefault(name, []).append((index, axis))

    def fk_many(self, values, full=True):
        values = np.asarray(values, dtype=float)
        assert values.ndim == 2 and values.shape[1] == len(self.scalar.controls)
        assert np.isfinite(values).all()
        rotations = {}
        for name, entries in self.control_indices.items():
            angles = np.zeros((len(values), 3), dtype=float)
            for index, axis in entries:
                angles[:, axis] = values[:, index]
            rotations[name] = euler_many(angles)
        cache = {}

        def get(name):
            if name in cache:
                return cache[name]
            parent = self.scalar.parents[name]
            basis = rotations.get(name)
            if basis is None:
                basis = self.scalar.basis[name]
            local = self.scalar.local[name]
            cache[name] = (local if parent is None else get(parent) @ local) @ basis
            # A constant uncontrolled root still follows the scalar law; give
            # every cached result an explicit phase dimension to match outputs.
            if cache[name].ndim == 2:
                cache[name] = np.broadcast_to(cache[name], (len(values), 4, 4))
            return cache[name]

        for name in (self.scalar.parents if full else ('hand_l', 'hand_r')):
            get(name)
        return cache

    def cups_many(self, values, worlds):
        frames = self.fk_many(values, full=False)
        return {side: worlds @ frames['hand_' + side] @ self.scalar.palms[side]
                for side in ('l', 'r')}
