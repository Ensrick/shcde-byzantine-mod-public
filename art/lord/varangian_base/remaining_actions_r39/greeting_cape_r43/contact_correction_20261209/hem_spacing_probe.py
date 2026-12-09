"""Test a local rest-space change against the measured 6 mm helmet trial."""

import hashlib
from pathlib import Path
import sys
import types


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import narrow_trial
import trial

PROBE_SOURCE_SHA = '1ca71958be98affd77eaeec94ffd632206a33e1f02c88dd41cb5daab939531e7'
MODE = 'hem_spacing6_normal'
REST_DELTAS = {210: (.00325, .00045), 223: (.00065, .00045)}


def spaced_rest(rest, placement, triangles, pins):
    """Move only two interior rest vertices in the flat textile's own plane."""
    import numpy as np

    indices = sorted(REST_DELTAS)
    if rest.shape != (1413, 3) or set(indices) & set(pins):
        raise ValueError('Unexpected garment or attempted attachment-point edit')
    local_deltas = np.array([(*REST_DELTAS[i], 0.) for i in indices])
    changed = rest.copy()
    changed[indices] += local_deltas @ placement[:3, :3].T
    # Check signed planar area in double precision with the inverse of the
    # original placement. This also verifies the two deltas remain in plane.
    inverse = np.linalg.inv(placement)
    def local(values):
        return (np.column_stack((values, np.ones(len(values)))) @ inverse.T)[:, :3]
    before = local(rest)
    after = local(changed)
    if np.max(np.abs((after - before)[indices] - local_deltas)) > 1e-10:
        raise ValueError('Rest spacing moved outside the declared textile plane')
    def area(points):
        edges = points[triangles[:, 1:], :2] - points[triangles[:, :1], :2]
        return edges[:, 0, 0] * edges[:, 1, 1] - edges[:, 0, 1] * edges[:, 1, 0]
    original_area, changed_area = area(before), area(after)
    touched = np.any(np.isin(triangles, indices), axis=1)
    ratios = changed_area[touched] / original_area[touched]
    if not (np.all(original_area * changed_area > 0) and touched.sum() == 11
            and np.array_equal(original_area[~touched], changed_area[~touched])
            and float(ratios.min()) > .90 and float(ratios.max()) < 1.13):
        raise ValueError('Rest spacing exceeded the measured local area bounds')
    return changed, {'vertices': indices, 'affected_triangles': int(touched.sum()),
                     'min_signed_area_ratio': float(ratios.min()),
                     'max_signed_area_ratio': float(ratios.max())}


def transform(source):
    from localized_probe import MODES, adapt

    MODES[MODE] = (.006, True)
    payload = adapt(source, MODE)
    payload = trial.replace_once(payload, "        rest_key = cape.shape_key_add(name='Exact accepted planar textile rest');",
        "        from hem_spacing_probe import spaced_rest\n"
        "        rest, rest_spacing = spaced_rest(rest, data['placement'], data['triangles'], pins)\n"
        "        rest_key = cape.shape_key_add(name='Exact accepted planar textile rest');")
    payload = trial.replace_once(payload, "                setup = c.read(out / 'SETUP.json')",
        "                result['rest_spacing'] = rest_spacing\n"
        "                setup = c.read(out / 'SETUP.json')")
    return payload


def wrapper():
    source_path = HERE / 'probe_trial.py'
    raw = source_path.read_bytes()
    trial.require(hashlib.sha256(raw).hexdigest() == PROBE_SOURCE_SHA, 'Frozen diagnostic driver changed')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    replacements = (
        ("'margin3-probe-retry'", "'hem-spacing6-probe-retry'"),
        ("'cloth_contact4_margin3_retry_20261209'", "'cloth_contact5_hem_spacing6_retry_20261209'"),
        ("'greeting_cape_r43_contact4_margin3_retry'", "'greeting_cape_r43_contact5_hem_spacing6_retry'"),
        ('trial.HELMET_MARGIN = .003', 'trial.HELMET_MARGIN = .006'),
        ("adapt(full_source(source), 'margin3_normal')", 'transform(full_source(source))'),
        ("probe_result['mode'] == 'margin3_normal'", f"probe_result['mode'] == '{MODE}'"),
        ("('probe_trial.py', 'localized_probe.py')", "('probe_trial.py', 'localized_probe.py', 'hem_spacing_probe.py')"),
        ("'native_worker.py', 'probe_trial.py'", "'native_worker.py', 'hem_spacing_probe.py'"),
        ("fast.HERE / 'probe_trial.py'", "fast.HERE / 'hem_spacing_probe.py'"),
        ('    from localized_probe import adapt', '    from hem_spacing_probe import transform'),
    )
    for old, new in replacements:
        source = trial.replace_once(source, old, new)
    module = types.ModuleType('_hem_spacing_probe_driver')
    module.__file__ = str(source_path)
    exec(compile(source, str(source_path), 'exec'), module.__dict__)
    return module


if __name__ == '__main__':
    driver = wrapper()
    args = sys.argv[1:]
    if args == ['prepare']:
        fast = driver.bind()
        sys.argv = [sys.argv[0], '--stage', 'solve']
        fast.main()
    elif args[:1] == ['transport']:
        driver.transport_main(args[1:])
    else:
        driver.native_main()
