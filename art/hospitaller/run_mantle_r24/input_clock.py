"""Exact sample weights for disposable native collision copies only."""
import numpy as np


def relative_tracks(obj, states, name, prior):
    keys = []
    for i, coords in enumerate([states[0], *states]):
        key = obj.shape_key_add(name='Basis' if i == 0 else f'Input {i:04d}')
        key.data.foreach_set('co', np.asarray(coords, dtype=np.float32).ravel())
        keys.append(key)
    data = obj.data.shape_keys
    data.use_relative = True
    for i, key in enumerate(keys[1:], 1):
        key.relative_key = keys[0]
        for phase, value in ((i-1, 0.), (i, 1.), (i+1, 0.)):
            key.value = value
            key.keyframe_insert(data_path='value', frame=phase)
    action = data.animation_data.action
    action.name = name+' | exact relative sample weights'
    action.use_fake_user = True
    for curve in prior.ac.channelbag(action, data.animation_data.action_slot).fcurves:
        curve.extrapolation = 'CONSTANT'
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
