"""Read/evaluate frozen greeting proposal without SciPy or Blender imports.

The current native writer supplies its own freshly calibrated bounded FK and
targets.  A mismatched source is refused, never silently rebound or refitted.
"""
import hashlib
import json
from pathlib import Path
import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_compatible_plan(bundle_path, expected_sha256, model, palm, targets, axes, elbows):
    """Return283x6 controls only after exact source-array compatibility.

    These comparisons establish numerical input compatibility only.  The writer
    must still apply original native guards and actual5mm source/contact checks
    at every keyed and half phase.  No anatomy/material/mesh edits occur here.
    """
    path = Path(bundle_path)
    assert sha(path) == expected_sha256, 'Greeting numerical bundle SHA changed'
    bundle = json.loads(path.read_text(encoding='utf-8'))
    plan = bundle['plan']
    assert plan['quality_pass'] and plan['status'] == 'NUMERICAL PROPOSAL ONLY'
    original = bundle['model']
    assert [tuple(x) for x in original['params']] == model.params
    for name, actual in [('initial', model.initial), ('lo', model.lo), ('hi', model.hi), ('palm', palm)]:
        assert np.array_equal(actual, original[name]), 'Fresh source differs: '+name
    assert original['parents'] == model.parents, 'Fresh original hierarchy differs'
    for key in ('rest', 'static'):
        actual = getattr(model, key)
        assert set(actual) == set(original[key])
        assert all(np.array_equal(actual[n], original[key][n]) for n in actual), 'Fresh original '+key+' differs'
    for name, actual in [('targets', targets), ('axes', axes), ('elbows', elbows)]:
        assert np.array_equal(actual, bundle[name]), 'Fresh generated '+name+' differs; capture/refit required'
    controls = np.asarray(plan['controls'], dtype=float)
    assert controls.shape == (283, 6) and np.isfinite(controls).all()
    assert np.array_equal(controls[0], model.initial) and np.array_equal(controls[-1], model.initial)
    assert np.all(controls >= model.lo) and np.all(controls <= model.hi)
    # Re-evaluate all source positions through the caller's actual scalar model.
    palm = np.asarray(palm)
    errors = [np.linalg.norm((model.fk(v)['hand_l']@palm)[:3, 3]-goal)*1000
              for v, goal in zip(controls, np.asarray(targets))]
    assert max(errors) < 5., ('Fresh original scalar source-fidelity refused', max(errors))
    return controls, dict(status='Numerical source compatibility only; native565 gates pending',
                          bundle_sha256=expected_sha256, maximum_scalar_palm_error_mm=float(max(errors)),
                          frames=283, source_frame_start=0, source_frame_end=282, source_fps=60)


def component_linear(controls, frame):
    """Exact source-domain linear channel sample, no pose authority claim."""
    controls = np.asarray(controls, dtype=float)
    assert controls.shape == (283, 6) and np.isfinite(controls).all()
    assert np.isfinite(frame) and 0 <= frame <= 282
    left = int(frame); right = min(282, left+1); ratio = frame-left
    return (1-ratio)*controls[left]+ratio*controls[right]
