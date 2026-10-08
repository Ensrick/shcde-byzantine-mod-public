"""Numerical selection interior for the unchanged native wrist ellipse.

Original source guard, caps, fixed grasps and all temporal checks are inherited.
The separate module preserves the preceding motion overlay byte-for-byte.
"""
import hashlib
import importlib.util
from pathlib import Path

H = Path(__file__).resolve().parent
BASE = H / 'native_both_motion_solver.py'
BASE_SHA = '81709d8d025561833ffa075bc888cf1538eff3f6650c9b61679f8b2faffd8276'
MAX_SELECTED_ELLIPSE = 0.9999
if hashlib.sha256(BASE.read_bytes()).hexdigest() != BASE_SHA:
    raise ValueError('Frozen native motion overlay differs')
spec = importlib.util.spec_from_file_location('_r36_frozen_motion_before_interior', BASE)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


class NativeBothMotionInteriorSolver(base.NativeBothMotionSolver):
    def __init__(self, *args, **kwargs):
        self._selected_ellipse_max = MAX_SELECTED_ELLIPSE
        super().__init__(*args, **kwargs)

    def _verify(self):
        super()._verify()
        if self._selected_ellipse_max != MAX_SELECTED_ELLIPSE:
            raise base.ArmFitError('Frozen ellipse selection interior modified')

    def _physical(self, side, S, E, Mh, predicted):
        reasons, metrics = super()._physical(side, S, E, Mh, predicted)
        if metrics.get('wrist_ellipse', float('inf')) > MAX_SELECTED_ELLIPSE:
            reasons.append('wrist_ellipse_selection_interior')
        return reasons, metrics

    def receipt(self):
        row = super().receipt()
        row['schema'] = 'hoplite_r36_native_motion_selection_interior/1'
        row['script_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        row['inherited_motion_overlay_sha256'] = BASE_SHA
        row['wrist_ellipse_selection'] = {'maximum': MAX_SELECTED_ELLIPSE,
            'unchanged_original_physical_guard_maximum': 1.0,
            'source_calibration_or_physical_caps_changed': False}
        return row


NativeArmSolver = NativeBothMotionInteriorSolver
