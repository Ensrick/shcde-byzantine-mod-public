"""Offline R42 attachment evidence and an explicitly untested R43 proposal.

No Blender import, native evaluation, projection, simulation or scene save.
The proposed initial shape is an exact recorded R42 native sample, not a new
simulated result. Actual shoulder binding matrices must be captured separately.
"""
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np


PREPARED = Path('D:/CodexArtWork/Lord_Greeting_R42/cloth/cloth_r1/prepared/input.npz')
PATTERN = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz')
NATIVE = Path('D:/CodexArtBackups/lord-varangian/greeting_r42/greeting_r42/native_samples.npz')
SETUP = NATIVE.with_name('SETUP.json')
AUDIT = PREPARED.parent.parent / 'saved_audit/RESULTS.json'
WORK = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/attachment_review')
NEW_IDS = np.asarray([5, 43, 13, 14, 15, 33, 34, 35], dtype=np.int32)
WEIGHTS = np.asarray([1., 1., .08, .16, .08, .08, .16, .08])


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert out.is_relative_to(WORK.resolve()) and out != WORK.resolve() and not out.exists()
    sources = {str(path.resolve()): sha(path) for path in [Path(__file__), PREPARED, PATTERN, NATIVE, SETUP, AUDIT]}
    with np.load(PREPARED, allow_pickle=False) as archive:
        entry = {key: archive[key].copy() for key in archive.files}
    with np.load(PATTERN, allow_pickle=False) as archive:
        pattern = {key: archive[key].copy() for key in ['uv_vertices', 'boundary', 'edges']}
    with np.load(NATIVE, allow_pickle=False) as archive:
        raw = archive['positions']
        review = archive['review_positions']
        phases = archive['binding_phase']
        assert np.array_equal(archive['faces'], entry['faces'])
        assert np.array_equal(archive['triangles'], entry['triangles'])
        assert np.array_equal(archive['pins'], entry['pins'])
    assert raw.shape == (553, 1413, 3) and review.shape == (433, 1413, 3)
    assert np.array_equal(review[0], raw[120]) and phases[119] == phases[120] == 0
    assert np.array_equal(entry['pins'], [5, 6, 23, 24, 25, 26, 42, 43])
    assert np.isfinite(raw).all() and np.isfinite(entry['rest_flat']).all()
    setup = json.loads(SETUP.read_text(encoding='utf-8'))
    audit = json.loads(AUDIT.read_text(encoding='utf-8'))
    points = review[0]
    front = entry['positions'][[5, 6, 42, 43]]
    rear = entry['positions'][[23, 24, 25, 26]]
    outer_boundary = sorted(set(pattern['boundary'].ravel().tolist()))
    assert all(int(vertex) in outer_boundary for vertex in NEW_IDS)
    delta = np.linalg.norm(raw[120] - raw[119], axis=1)
    upper = np.flatnonzero(pattern['uv_vertices'][:, 1] <= .34)
    old_rows = []
    for index, old_source in zip(entry['pins'], entry['source_pin_ids']):
        old_rows.append(dict(id=int(index), historical_id=int(old_source),
                             role='front' if index in (5, 6, 42, 43) else 'rear_nape',
                             prepared_world=entry['positions'][index].tolist(),
                             first_selected_world=points[index].tolist(),
                             source_spine_local=entry['bound'][list(entry['pins']).index(index)].tolist(),
                             native_settling_displacement_m=float(np.linalg.norm(points[index] - entry['positions'][index]))))
    new_rows = []
    for vertex, weight in zip(NEW_IDS, WEIGHTS):
        hard = vertex in (5, 43)
        side = None if hard else ('r' if vertex < 20 else 'l')
        new_rows.append(dict(id=int(vertex), hard=hard, proposed_pin_weight=float(weight),
                             initial_world=points[vertex].tolist(),
                             initial_uv=pattern['uv_vertices'][vertex].tolist(),
                             anatomical_side=side,
                             shoulder_rig=None if hard else 'Lord_R26_Original_Quaternius_Arm_Rig',
                             shoulder_bone=None if hard else 'Lord_R28_Clavicle_' + side,
                             proposed_chest_transport_share=1. if hard else .65,
                             proposed_clavicle_transport_share=0. if hard else .35))
    def edge_length(ids, positions):
        return float(np.linalg.norm(np.diff(positions[ids], axis=0), axis=1).sum())
    result = dict(schema='lord_greeting_cape_r43_offline_attachment_design/1',
        status='MEASURED_R42_BASELINE; UNTESTED_R43_ATTACHMENT_PROPOSAL', sources=sources,
        coordinate_frames=dict(world='Actual R42 saved actor world, metres, Z up. Entry negative X is anatomical right; positive X is anatomical left.',
             chest='Shared_Humanoid_CC0_Rig.matrix_world @ pose.bones[spine_03].matrix',
             support='Lord_R26_Original_Quaternius_Arm_Rig.matrix_world @ pose.bones[Lord_R28_Clavicle_{r,l}].matrix',
             warning='Old bound coordinates are spine-local, not world XYZ; do not use their Y/Z as world vertical.'),
        actual_topology=dict(vertices=1413, triangles=2629, uv_loops=7887, boundary_edges=len(pattern['boundary'])),
        old_anchors=old_rows, old_fixed_frame='One spine_03 world matrix for all eight pins; all weights1',
        measurements=dict(front_to_rear_world_y_span_m=float(rear[:, 1].mean() - front[:, 1].mean()),
             rear_minus_front_average_world_height_m=float(rear[:, 2].mean() - front[:, 2].mean()),
             rear_width_world_x_m=float(np.ptp(rear[:, 0])),
             retained_two_clasp_separation_m=float(np.linalg.norm(points[43] - points[5])),
             front_extension_0_to_5_rest_length_m=edge_length(list(range(6)), entry['rest_flat']),
             front_extension_43_to_49_rest_length_m=edge_length(list(range(43, 50)), entry['rest_flat']),
             raw119_to120_same_actor_phase_max_step_m=float(delta.max()),
             raw119_to120_same_actor_phase_rms_step_m=float(np.sqrt(np.mean(delta ** 2))),
             raw119_to120_upper_uv_le034_max_step_m=float(delta[upper].max()),
             upper_selection_count=int(len(upper)), native_selected_first=120, source_actor_phase=0),
        actual_settings=dict(wind=setup['actual_wind_strength'], bend=setup['actual_settings']['bending_stiffness'],
             bending_damping=setup['actual_settings']['bending_damping'],
             cloth_distance_min=setup['profile']['distance_min'], collider_outer=setup['profile']['collider_thickness_outer']),
        historical_sampled_contacts=dict(frames=audit['actual_saved_integer_contact_frames'],
             body_crossings=audit['total_body_crossings'], self_crossings=audit['total_nonadjacent_self_crossings'],
             authority='Historical exact R42 saved scene only; fresh proposed garment entry and motion must be checked again.'),
        proposal=dict(slots=new_rows, released_old_ids=[6, 23, 24, 25, 26, 42],
             placement='Verbatim actual native raw120 / review_positions[0], body phase0; not a playback correction.',
             unchanged=['Original planar rest_flat', '1413 vertices /2629 triangles /UV loops', 'Team-colour material', 'Actual body actions/model', 'Quiet physics for first controlled trial'],
             target_formula='q_bone(t)=W_bone(t) @ inverse(W_bone(0)) @ homogeneous(initial_point); hard=q_chest; soft=.65*q_chest+.35*q_clavicle. Blend world points, not4x4 matrices.',
             role='Two clasp points hard; three soft neckline samples on each shoulder; nape free to settle against actual guard/armor.',
             acceptance='Exact hard-pin readback only on5/43; record all soft target errors, do not require soft points to equal targets. Explicitly version the old eight-hard-pins contract. Capture all433 original actor/support transforms; fresh actual2mm entry/full-action contacts, source/action preservation, complete three-angle drape review.',
             physical_fit='First trial retains existing collision offsets. If fitting is needed, evaluate actual enabled guard/shoulder surfaces in native preparation and fit only initial garment placement with full-strip intersection rejection; no projection of recorded playback.',
             warning='Weights and35% clavicle share are untested trial values, not anatomical limits or proof of natural drape. Retained front extensions are14–18cm of fabric; dimensions preservation means draping them, not deleting the lip geometry.'),
        limits='Offline saved arrays only. No actual body/collider vertex arrays available here, so no new shoulder clearance, exact gap, native soft-goal response, stable drape or visual acceptance proven. No native launch/save/render or actor edit.')
    out.mkdir(parents=True, exist_ok=False)
    proposal_path = out / 'PROPOSED_INITIAL_CLOTH.npz'
    np.savez_compressed(proposal_path, positions=points, rest_flat=entry['rest_flat'],
                        faces=entry['faces'], triangles=entry['triangles'], uv=entry['uv'],
                        pins=NEW_IDS, hard_pins=np.asarray([5, 43], dtype=np.int32),
                        pin_weights=WEIGHTS, support_sides=np.asarray(['', '', 'r', 'r', 'r', 'l', 'l', 'l']))
    result['proposal_array'] = dict(path=str(proposal_path), sha256=sha(proposal_path),
        status='DESIGN_INPUT_ONLY; lacks actual captured support matrices/targets; not a native preparation receipt')
    assert all(sha(path) == digest for path, digest in sources.items())
    report = out / 'ATTACHMENT_DESIGN.json'
    report.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(path=str(report), sha256=sha(report), measurements=result['measurements'], proposal=result['proposal_array'])))


if __name__ == '__main__':
    main()
