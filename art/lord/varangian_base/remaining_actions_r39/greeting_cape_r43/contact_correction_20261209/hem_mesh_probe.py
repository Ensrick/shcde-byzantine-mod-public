"""Resample the actual simulation entry surface at five interior hem points."""

import hashlib
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import narrow_trial
import trial

MODE = 'hem_mesh6_normal'
DRIVER_SHA = '1ca71958be98affd77eaeec94ffd632206a33e1f02c88dd41cb5daab939531e7'
DELTAS = {201: (0., 1.65), 210: (3.25, .45), 213: (0., .8), 214: (0., .8), 223: (.65, .45)}


def resample(positions, rest, placement, triangles, pins):
    """Sample a new distribution on the existing fitted textile, with a fixed rim."""
    import numpy as np

    boundary_edges, counts = np.unique(np.sort(np.concatenate(
        (triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]])), axis=1),
        axis=0, return_counts=True)
    boundary = np.unique(boundary_edges[counts == 1])
    indices = sorted(DELTAS)
    trial.require(not (set(indices) & (set(boundary) | set(pins))), 'Hem samples must be interior and unpinned')
    output = positions.copy()
    pattern = rest.copy()
    for index in indices:
        offset = np.array([*DELTAS[index], 0.]) @ placement[:3, :3].T / 1000.
        pattern[index] = rest[index] + offset
        neighbors = triangles[np.any(triangles == index, axis=1)]
        support = rest[neighbors]
        vectors = support[:, 1:, :2] - support[:, :1, :2]
        rhs = pattern[index, :2] - support[:, 0, :2]
        tails = np.linalg.solve(vectors.transpose(0, 2, 1), rhs[:, :, None])[..., 0]
        weights = np.column_stack((1 - tails.sum(axis=1), tails))
        chosen = weights.min(axis=1).argmax()
        trial.require(weights[chosen].min() >= -1e-8, 'Hem sample leaves its local fabric')
        output[index] = weights[chosen] @ positions[neighbors[chosen]]

    def normals(points):
        edges = points[triangles[:, 1:]] - points[triangles[:, :1]]
        return np.cross(edges[:, 0], edges[:, 1])

    old_normals, new_normals = normals(positions), normals(output)
    touched = np.any(np.isin(triangles, indices), axis=1)
    ratios = np.linalg.norm(new_normals[touched], axis=1) / np.linalg.norm(old_normals[touched], axis=1)
    displacement = np.linalg.norm(output - positions, axis=1)
    trial.require(np.array_equal(output[boundary], positions[boundary])
                  and np.array_equal(output[pins], positions[pins])
                  and np.flatnonzero(displacement > 0).tolist() == indices
                  and np.all(np.sum(old_normals[touched]*new_normals[touched], axis=1) > 0)
                  and ratios.min() > .60 and ratios.max() < 1.60 and displacement.max() < .0035,
                  'Hem resampling changes the visible edge, attachment, or face quality')
    return output, dict(vertices=indices, boundary_vertices=int(len(boundary)),
                        affected_start_faces=int(touched.sum()), maximum_initial_shift_m=float(displacement.max()),
                        minimum_and_maximum_face_area_ratio=list(map(float, (ratios.min(), ratios.max()))))


def transform(source):
    from localized_probe import MODES, adapt

    MODES[MODE] = (.006, True)
    native = adapt(source, MODE)
    native = trial.replace_once(native, "        mesh = bpy.data.meshes.new('R39 actual accepted flat textile')",
        "        from hem_mesh_probe import resample\n"
        "        positions, redistribution = resample(positions, rest, data['placement'], data['triangles'], pins)\n"
        "        shell = n.placed_shell(positions, faces)\n"
        "        try:\n"
        "            entry_contacts = n.shell_entry_gate(shell, freeze['colliders'])\n"
        "        finally:\n"
        "            n.delete_shell(shell)\n"
        "        c.require(entry_contacts['total_crossing_pairs'] == 0, 'Resampled 2 mm fabric crosses an equipped entry surface')\n"
        "        c.write(out / 'RESAMPLED_ENTRY.json', {'resampling': redistribution, 'entry': entry_contacts})\n"
        "        mesh = bpy.data.meshes.new('R39 actual accepted flat textile')")
    return trial.replace_once(native, "                setup = c.read(out / 'SETUP.json')",
        "                result['entry_resampling'] = redistribution\n"
        "                result['resampled_entry_sha256'] = c.sha(out / 'RESAMPLED_ENTRY.json')\n"
        "                setup = c.read(out / 'SETUP.json')")


def wrapper():
    path = HERE / 'probe_trial.py'
    raw = path.read_bytes()
    trial.require(hashlib.sha256(raw).hexdigest() == DRIVER_SHA, 'Frozen diagnostic driver changed')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    replacements = (
        ("'margin3-probe-retry'", "'hem-mesh6-probe'"),
        ("'cloth_contact4_margin3_retry_20261209'", "'cloth_contact7_hem_mesh6_20261209'"),
        ("'greeting_cape_r43_contact4_margin3_retry'", "'greeting_cape_r43_contact7_hem_mesh6'"),
        ('trial.HELMET_MARGIN = .003', 'trial.HELMET_MARGIN = .006'),
        ("adapt(full_source(source), 'margin3_normal')", 'transform(full_source(source))'),
        ("probe_result['mode'] == 'margin3_normal'", f"probe_result['mode'] == '{MODE}'"),
        ("('probe_trial.py', 'localized_probe.py')", "('probe_trial.py', 'localized_probe.py', 'hem_mesh_probe.py')"),
        ("'native_worker.py', 'probe_trial.py'", "'native_worker.py', 'hem_mesh_probe.py'"),
        ("fast.HERE / 'probe_trial.py'", "fast.HERE / 'hem_mesh_probe.py'"),
        ('    from localized_probe import adapt', '    from hem_mesh_probe import transform'),
    )
    for old, new in replacements:
        source = trial.replace_once(source, old, new)
    driver = types.ModuleType('_hem_mesh_probe_driver')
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
