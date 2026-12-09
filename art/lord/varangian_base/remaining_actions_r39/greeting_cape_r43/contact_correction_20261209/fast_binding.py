"""Compress the cloth binding clock without changing its piecewise linear values."""

from numbers import Integral


def binding_key_points(clock, phase_count):
    """Return one sequence of sparse `(frame, value)` keys per binding shape key.

    The dense source samples one phase's indicator at every native integer
    frame. Keep both ends of each active run and its immediate zero neighbors.
    Everything else is constant and lies on the same line. Use Blender LINEAR
    interpolation and CONSTANT extrapolation, as in the dense reference.
    """
    if not isinstance(phase_count, Integral) or isinstance(phase_count, bool) or phase_count < 1:
        raise ValueError('Positive integer phase count required')
    phases = tuple(clock)
    if not phases or any(not isinstance(phase, Integral) or isinstance(phase, bool)
                         or not 0 <= phase < phase_count for phase in phases):
        raise ValueError('A nonempty clock of valid integer phases is required')

    keys = [{} for _ in range(phase_count)]
    run_start = 0
    for next_frame in range(1, len(phases) + 1):
        phase = phases[run_start]
        if next_frame < len(phases) and phases[next_frame] == phase:
            continue
        curve = keys[phase]
        if run_start > 0:
            curve[run_start - 1] = 0.0
        curve[run_start] = 1.0
        curve[next_frame - 1] = 1.0
        if next_frame < len(phases):
            curve[next_frame] = 0.0
        run_start = next_frame

    if any(not curve for curve in keys):
        raise ValueError('Every binding phase must appear in the clock')
    return tuple(tuple(curve.items()) for curve in keys)
