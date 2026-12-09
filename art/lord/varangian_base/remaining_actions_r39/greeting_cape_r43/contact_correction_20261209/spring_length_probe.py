"""Test the proven spring-length control at the Lord's measured hem fold."""

import hashlib
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import narrow_trial
import trial

MODE = 'hem_springs6_normal'
DRIVER_SHA = '1ca71958be98affd77eaeec94ffd632206a33e1f02c88dd41cb5daab939531e7'
WEIGHTS = {209: .65, 210: 0., 222: .65, 223: .5}
GROWTH = .075


def apply_local_growth(cape, cloth, pins, triangles):
    """Give only the incident springs a longer rest length."""
    import numpy as np

    if set(WEIGHTS) & set(pins) or len(cape.data.vertices) != 1413:
        raise ValueError('Local spring-length probe touches an attachment or unexpected mesh')
    group = cape.vertex_groups.new(name='Local hem spring length')
    # With min negative and max zero, weight 1 means unmodified. Vertices
    # outside the fold explicitly receive weight 1, including the rim and pins.
    group.add([vertex.index for vertex in cape.data.vertices if vertex.index not in WEIGHTS], 1., 'REPLACE')
    for index, weight in WEIGHTS.items():
        group.add([index], weight, 'REPLACE')
    settings = cloth.settings
    settings.vertex_group_shrink = group.name
    settings.shrink_min = -GROWTH
    settings.shrink_max = 0.
    weights = np.asarray([group.weight(vertex.index) for vertex in cape.data.vertices])
    edges = np.unique(np.sort(np.concatenate((triangles[:, [0, 1]], triangles[:, [1, 2]],
                                               triangles[:, [2, 0]])), axis=1), axis=0)
    factors = 1 + GROWTH * (1 - weights)
    length_ratios = np.sqrt(factors[edges[:, 0]] * factors[edges[:, 1]])
    trial.require(settings.vertex_group_shrink == group.name and abs(settings.shrink_min + GROWTH) < 1e-8
                  and settings.shrink_max == 0.
                  and np.flatnonzero(weights != 1).tolist() == sorted(WEIGHTS)
                  and 1 < float(length_ratios.max()) <= 1 + GROWTH + 1e-8,
                  'Observed native spring-length group differs from the declared local domain')
    return {'vertices': WEIGHTS, 'maximum_endpoint_growth': GROWTH,
            'affected_spring_edges': int(np.count_nonzero(length_ratios != 1)),
            'maximum_edge_length_ratio': float(length_ratios.max())}


def transform(source):
    from localized_probe import MODES, adapt

    MODES[MODE] = (.006, True)
    payload = adapt(source, MODE)
    payload = trial.replace_once(payload, '        cs.vertex_group_mass = pin.name; cs.rest_shape_key = rest_key',
        '        cs.vertex_group_mass = pin.name; cs.rest_shape_key = rest_key\n'
        '        from spring_length_probe import apply_local_growth\n'
        "        spring_growth = apply_local_growth(cape, cloth, pins, data['triangles'])")
    return trial.replace_once(payload, "                setup = c.read(out / 'SETUP.json')",
        "                result['spring_growth'] = spring_growth\n"
        "                setup = c.read(out / 'SETUP.json')")


def wrapper():
    path = HERE / 'probe_trial.py'
    raw = path.read_bytes()
    trial.require(hashlib.sha256(raw).hexdigest() == DRIVER_SHA, 'Frozen diagnostic driver changed')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    replacements = (
        ("'margin3-probe-retry'", "'hem-springs6-probe'"),
        ("'cloth_contact4_margin3_retry_20261209'", "'cloth_contact6_hem_springs6_20261209'"),
        ("'greeting_cape_r43_contact4_margin3_retry'", "'greeting_cape_r43_contact6_hem_springs6'"),
        ('trial.HELMET_MARGIN = .003', 'trial.HELMET_MARGIN = .006'),
        ("adapt(full_source(source), 'margin3_normal')", 'transform(full_source(source))'),
        ("probe_result['mode'] == 'margin3_normal'", f"probe_result['mode'] == '{MODE}'"),
        ("('probe_trial.py', 'localized_probe.py')", "('probe_trial.py', 'localized_probe.py', 'spring_length_probe.py')"),
        ("'native_worker.py', 'probe_trial.py'", "'native_worker.py', 'spring_length_probe.py'"),
        ("fast.HERE / 'probe_trial.py'", "fast.HERE / 'spring_length_probe.py'"),
        ('    from localized_probe import adapt', '    from spring_length_probe import transform'),
    )
    for old, new in replacements:
        source = trial.replace_once(source, old, new)
    driver = types.ModuleType('_spring_length_probe_driver')
    driver.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), driver.__dict__)
    return driver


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
