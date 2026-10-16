"""Offline front-gore tailoring and initial clasp fit; no Blender or replay edit."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
WORK = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43')
PATTERN = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz')
RAW = Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43/greeting_cape_r43/native_samples.npz')
PREPARED = Path('D:/CodexArtWork/Lord_Greeting_R42/cloth/cloth_r1/prepared/input.npz')
SURFACES = WORK / 'surface_diagnostic_r1/surfaces.npz'
SURFACE_REPORT = SURFACES.with_name('RESULTS.json')
TARGETS = WORK / 'reviews/geometry_diagnosis_v1/PROPOSED_CLASP_TARGETS.json'
SHAS = {
    PATTERN: 'cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a',
    RAW: '82af840f24518edc6444431c36eb79d82365a6142ab2fb7130a2a1d59aedbd14',
    PREPARED: '37bb1f42933925e5b0128cb21d63de54d7081739f84e5c13002e606208f1ec2b',
    SURFACES: '6747afb1d87cf520b5e494e4abe4745a99e51ed0820f2457d18f4f05961b1641',
    TARGETS: '3b3d4567bb3b95fd40c7d89e6003dcef4d5d22e5e20cfe54e612872935956346',
}
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def barycentric_sample(rest, triangles, world, queries):
    """Sample the same fitted material embedding at each shortened rest point."""
    q = rest[triangles, :2]
    e1, e2 = q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]
    det = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]
    assert np.all(abs(det) > 1e-12)
    output = np.empty((len(queries), 3)); worst = 0.
    for begin in range(0, len(queries), 64):
        delta = queries[begin:begin+64, None, :2]-q[None, :, 0]
        b = (delta[:, :, 0]*e2[None, :, 1]-delta[:, :, 1]*e2[None, :, 0])/det
        d = (e1[None, :, 0]*delta[:, :, 1]-e1[None, :, 1]*delta[:, :, 0])/det
        weights = np.stack([1-b-d, b, d], axis=2)
        score = weights.min(axis=2); ids = score.argmax(axis=1)
        chosen = weights[np.arange(len(ids)), ids]
        assert np.min(chosen) >= -1e-7, 'Tailored material query leaves original cloth domain'
        output[begin:begin+len(ids)] = np.einsum('ij,ijk->ik', chosen, world[triangles[ids]])
        worst = min(worst, float(np.min(chosen)))
    return output, worst


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve()
    assert out.is_relative_to(WORK.resolve()) and out != WORK.resolve() and not out.exists()
    for path, expected in SHAS.items():
        assert sha(path) == expected, 'Exact source drift:' + str(path)
    with np.load(PATTERN, allow_pickle=False) as archive:
        pattern = {key: archive[key].copy() for key in archive.files}
    with np.load(RAW, allow_pickle=False) as archive:
        world = archive['review_positions'][0].copy()
        assert np.array_equal(world, archive['positions'][240]) and archive['binding_phase'][240] == 0
    with np.load(PREPARED, allow_pickle=False) as archive:
        spine0 = archive['transforms'][0].copy()
        placement = archive['placement'].copy()
        old_bound = archive['bound'].copy()
    rest = pattern['rest_flat']; triangles = pattern['triangles']
    assert world.shape == rest.shape == (1413, 3) and triangles.shape == (2629, 3)
    # A monotone compression of only the front gores; derivative remains
    # positive. It approaches15% original depth and fades smoothly at the neck.
    tailored = rest.copy(); cut_y = -.17; transition = .01; retained = .15
    depth = np.maximum(cut_y-rest[:, 1], 0.)
    new_depth = depth*(transition+retained*depth)/(transition+depth)
    affected = depth > 0
    tailored[affected, 1] = cut_y-new_depth[affected]
    positions, worst = barycentric_sample(rest, triangles, world, tailored)
    # Fit collar to actual clasp surfaces. A compact intrinsic radial field
    # changes the initial fit and its tangent-plane rest dimensions together.
    target_rows = json.loads(TARGETS.read_text())['targets']
    hard = np.array([row['vertex'] for row in target_rows]); assert hard.tolist() == [5, 43]
    target = np.array([row['proposed_world'] for row in target_rows])
    delta_world = target-positions[hard]
    delta_flat = []
    for vertex, delta in zip(hard, delta_world):
        neighbors = np.unique(triangles[np.any(triangles == vertex, axis=1)])
        neighbors = neighbors[neighbors != vertex]
        tangent = np.linalg.lstsq((rest[neighbors]-rest[vertex])[:, :2],
                                 world[neighbors]-world[vertex], rcond=None)[0].T
        delta_flat.append(np.linalg.lstsq(tangent, delta, rcond=None)[0])
    radius = .09
    distance = np.linalg.norm(rest[:, None, :2]-rest[hard][None, :, :2], axis=2)
    kernel = np.maximum(1-distance/radius, 0.)**3
    delta_world_control = np.linalg.solve(kernel[hard], delta_world)
    delta_flat_control = np.linalg.solve(kernel[hard], np.asarray(delta_flat))
    positions += kernel @ delta_world_control
    tailored[:, :2] += kernel @ delta_flat_control
    assert np.max(abs(positions[hard]-target)) < 1e-12
    assert np.ptp(tailored[:, 2]) < 1e-9
    def signed_area(points):
        e1, e2 = points[triangles[:, 1], :2]-points[triangles[:, 0], :2], points[triangles[:, 2], :2]-points[triangles[:, 0], :2]
        return (e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0])/2
    area0, area1 = signed_area(rest), signed_area(tailored)
    assert np.all(area0*area1 > 0) and np.min(abs(area1)) > 1e-8, 'Tailored planar triangles invert/collapse'
    cross = np.cross(positions[triangles[:, 1]]-positions[triangles[:, 0]], positions[triangles[:, 2]]-positions[triangles[:, 0]])
    world_area = np.linalg.norm(cross, axis=1)/2
    assert np.min(world_area) > 1e-8, 'Initial fitted surface triangles collapse'
    bound = old_bound.copy()
    bound[[0, 7]] = (np.linalg.inv(spine0) @ np.column_stack([target, np.ones(2)]).T).T[:, :3]
    # This file is world-space phase0 for a cheap root preview. Rest is still
    # the original pattern's planar coordinate frame, stated explicitly.
    out.mkdir(parents=True, exist_ok=False)
    np.savez_compressed(out / 'input.npz', positions=positions, rest_flat=tailored,
        faces=pattern['faces'], triangles=triangles, uv=pattern['uv'], uv_vertices=pattern['uv_vertices'],
        pins=pattern['pins'], source_pin_ids=pattern['source_pin_ids'], bound=bound,
        pin_weights=np.array([1.,0.,0.,0.,0.,0.,0.,1.]), hard_slots=np.array([0,7]),
        spine0=spine0, original_placement=placement)
    # Existing two-sided crossing helper, midsurface only. Actual native2mm
    # shell gate remains mandatory; no projected playback or ignored targets.
    helper = REPO / 'art/lord/varangian_base/walk_cloak_r37/uniform_input_v1/contact_gate_uniform.py'
    spec = importlib.util.spec_from_file_location('_r43_offline_contact', helper)
    contact = importlib.util.module_from_spec(spec); spec.loader.exec_module(contact)
    metadata = json.loads(SURFACE_REPORT.read_text()); surfaces = np.load(SURFACES, allow_pickle=False)
    rows = {}; total = 0
    for row in metadata['records']:
        if row['frame'] != 0 or row['name'] not in contact.EXPECTED_SURFACE_NAMES:
            continue
        vertices, faces = surfaces[row['key']+'_v'], surfaces[row['key']+'_t']
        pairs, broad = contact.bounded_crossings(positions[triangles], vertices[faces])
        rows[row['name']] = dict(crossing_pairs=len(pairs), broadphase_tested=broad)
        total += len(pairs)
    assert len(rows) == 34
    report = dict(status='PROPOSED INITIAL FIT; NO NATIVE/SHELL/MOTION/AUTHOR PROOF',
        source_sha256={str(path): value for path, value in SHAS.items()},
        code_sha256=sha(__file__), output_sha256=sha(out/'input.npz'),
        basis=dict(positions='Actual saved R42 body world coordinates at sourcephase0; sourcecape R43 raw240',
                   rest_flat='Original R38 planar textile coordinates, with the same intrinsic front contraction plus tangent clasp adjustment',
                   body_sha256='6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'),
        contraction=dict(axis='Original planar restY front only', cut_y=cut_y, transition_m=transition,
                         retained_depth_factor=retained, affected_vertices=int(affected.sum()),
                         maximum_rest_shift_m=float(np.linalg.norm(tailored-rest,axis=1).max()),
                         original_front_depth_m=float(depth.max()), new_front_depth_m=float(new_depth.max())),
        invariants=dict(vertices=1413,triangles=2629,uv_corners=7887,faces_uv_unchanged=True,
                        planar_rest=True,no_rest_inversions=True,minimum_rest_area_m2=float(abs(area1).min()),
                        minimum_initial_triangle_area_m2=float(world_area.min()),
                        initial_to_rest_area_ratio_percentiles=np.percentile(world_area/abs(area1),[1,50,99]).tolist()),
        hard_targets=target_rows, barycentric_minimum_weight=worst,
        preliminary_midsurface_contacts=dict(targets=rows,total_crossing_pairs=total,
            scope='Actual34phase0surfaces versus full candidate midsurface triangles only; native2mm full-shell entry and saved full-action gates remain mandatory.'),
        native_launches=0,model_edits=0,limits='Initial/rest tailoring only; no changed source body, UVs, triangulation, physics, animation or recorded replay. Numerical checks do not establish natural drape.')
    for path, expected in SHAS.items(): assert sha(path) == expected
    (out/'RESULTS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(output=str(out/'input.npz'),sha256=report['output_sha256'],
                         rest_area_ratio=report['invariants']['initial_to_rest_area_ratio_percentiles'],
                         preliminary_midsurface_crossings=total)))


if __name__ == '__main__':
    main()
