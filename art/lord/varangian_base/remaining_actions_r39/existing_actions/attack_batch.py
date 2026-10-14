"""Exact vectorized V6 per-phase geometry and37-channel residual law."""
import numpy as np
from batched_fk import BatchedArmModel


def unit_many(values):
    return values / np.linalg.norm(values, axis=-1, keepdims=True)


def rotation_many(values):
    left, singular, right = np.linalg.svd(values)
    result = left @ right
    assert np.all(np.linalg.det(result) > 0)
    return result


class AttackBatch:
    def __init__(self, model, worlds, grasp, spacing, mount, headlocal, buttlocal, slide):
        self.model = model
        self.batch = BatchedArmModel(model)
        self.worlds = np.asarray(worlds)
        self.grasp = np.asarray(grasp)
        self.spacing = float(spacing)
        self.mount = np.asarray(mount)
        self.headlocal = np.asarray(headlocal)
        self.buttlocal = np.asarray(buttlocal)
        self.slide = np.asarray(slide)

    def evaluate(self, controls):
        controls = np.asarray(controls)
        frames = self.batch.fk_many(controls[:, :-1], full=False)
        right = self.worlds @ frames['hand_r'] @ self.model.palms['r']
        left = self.worlds @ frames['hand_l'] @ self.model.palms['l']
        offsets = np.tile(self.grasp[:3, 3], (len(controls), 1))
        offsets[:, 2] *= controls[:, -1] / self.spacing
        left_goals = right[:, :3, 3] + (right[:, :3, :3] @ offsets[:, :, None])[:, :, 0]
        left_axes = unit_many(right[:, :3, :3] @ self.grasp[:3, 2])
        weapon = self.worlds @ frames['hand_r'] @ self.mount
        tool_axes = unit_many((weapon @ self.headlocal)[:, :3] - (weapon @ self.buttlocal)[:, :3])
        weapon[:, :3, 3] += tool_axes * self.slide[:, None]
        heads = (weapon @ self.headlocal)[:, :3]
        butts = (weapon @ self.buttlocal)[:, :3]
        return frames, right, left, left_goals, left_axes, weapon, heads, butts, tool_axes

    def residual_rows(self, controls, goals, rotgoals, spacegoals, native_length, initial):
        frames, right, left, left_goals, left_axes, weapon, heads, butts, axes = self.evaluate(controls)
        projections = np.column_stack([
            np.einsum('ni,ni->n', cup[:, :3, 3] - butts, axes)
            for cup in (right, left)])
        rows = np.column_stack([
            6000 * (left[:, :3, 3] - left_goals),
            600 * (unit_many(left[:, :3, 2]) - left_axes),
            260 * (heads - goals),
            35 * (rotation_many(weapon[:, :3, :3]) - rotgoals).reshape(len(controls), -1),
            40 * (controls[:, -1] - spacegoals),
            1500 * np.maximum(0, .035 - projections),
            1500 * np.maximum(0, projections - native_length + .09),
            200 * np.maximum(0, .045 - butts[:, 2]),
            5 * (controls - initial)])
        assert rows.shape == (len(controls), 37)
        return rows
