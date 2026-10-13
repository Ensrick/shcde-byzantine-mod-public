"""Read-only recorded120-frame loop diagnostics; no Blender or altered samples."""
import hashlib
import json
from pathlib import Path
import time
import numpy as np

ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
NATIVE = ROOT / 'native_bilinear_fixed_v1'
OUT = ROOT / 'attachment_review/fixed_loop_diagnostics_v1'
RAW_SHA = '29bf992064b16416427238a40facb7e247a95aecc9af14501cd4d1a6b961d3f5'
CANDIDATE_SHA = 'fb749b778d48cf8c948c6b1c5685f78acd9d6e4d88e246431b157098a6faef7f'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stats(distance):
    return {'maximum_m': float(distance.max()), 'rms_m': float(np.sqrt(np.mean(distance ** 2))),
            'mean_m': float(distance.mean()), 'median_m': float(np.median(distance)),
            'p95_m': float(np.quantile(distance, .95)), 'p99_m': float(np.quantile(distance, .99)),
            'vertices_over12mm': int(np.sum(distance > .012)),
            'vertices_over50mm': int(np.sum(distance > .05)),
            'vertices_over100mm': int(np.sum(distance > .1))}


def main():
    started = time.monotonic(); OUT.mkdir(parents=True, exist_ok=False)
    raw_path, build_path, setup_path = NATIVE / 'native_samples.npz', NATIVE / 'build.json', NATIVE / 'setup.json'
    assert sha(raw_path) == RAW_SHA
    build, setup = json.loads(build_path.read_text()), json.loads(setup_path.read_text())
    assert build['native_samples_sha256'] == RAW_SHA and build['candidate_sha256'] == CANDIDATE_SHA
    assert sha(setup_path) == build['setup_sha256']
    arrays = np.load(raw_path, allow_pickle=False); raw, frames, pins = arrays['positions'], arrays['frames'], arrays['pins']
    assert raw.shape == (799, 4380, 3) and np.isfinite(raw).all() and np.array_equal(frames, np.arange(799))
    assert np.array_equal(arrays['review_positions'], raw[600:721])
    assert pins.tolist() == [0, 2, 34, 36, 38, 40, 70, 72]
    rows, columns = setup['physical_grid']; boundary = setup['physical_upper_intervals']
    assert (rows, columns, boundary) == (60, 73, 36)
    vertex_ids = np.arange(rows * columns); upper = vertex_ids // columns <= boundary; lower = ~upper
    free_upper = upper.copy(); free_upper[pins] = False
    def window(start):
        delta = raw[start + 120] - raw[start]; distance = np.linalg.norm(delta, axis=1); peak = int(distance.argmax())
        return {'start': start, 'end': start + 120, 'native_phase_start': start % 120,
                'phase_aligned_to_saved_original_actor': start % 120 == 0,
                'all': stats(distance), 'upper': stats(distance[upper]), 'free_upper': stats(distance[free_upper]),
                'lower': stats(distance[lower]), 'pins': stats(distance[pins]),
                'maximum_vertex': peak, 'maximum_grid_row': peak // columns, 'maximum_grid_column': peak % columns}
    windows = [window(start) for start in range(240, len(raw) - 120)]
    aligned = [row for row in windows if row['phase_aligned_to_saved_original_actor']]
    best_any = min(windows, key=lambda row: row['all']['maximum_m'])
    best_aligned = min(aligned, key=lambda row: row['all']['maximum_m'])
    current = next(row for row in windows if row['start'] == 600)
    assert current['all']['maximum_m'] == build['review_wrap_gap_m']

    def velocity(frame):
        # Estimates from actual recorded positions, not saved solver velocities.
        if 0 < frame < len(raw) - 1:
            return (raw[frame + 1] - raw[frame - 1]) * 30, 'central finite difference at60fps'
        if frame == 0: return (raw[1] - raw[0]) * 60, 'forward finite difference at60fps'
        return (raw[frame] - raw[frame - 1]) * 60, 'backward finite difference at60fps'
    def endpoint_motion(start):
        end = start + 120; a, method_a = velocity(start); b, method_b = velocity(end)
        mismatch = np.linalg.norm(b - a, axis=1)
        seam = np.linalg.norm(raw[end] - raw[start], axis=1)
        around = []
        for frame in sorted(set(range(start - 3, start + 4)) | set(range(end - 3, end + 4))):
            if 0 <= frame < len(raw):
                speed, method = velocity(frame)
                around.append({'frame': frame, 'method': method, 'all_speed_m_per_s': stats(np.linalg.norm(speed, axis=1)),
                               'upper_speed_m_per_s': stats(np.linalg.norm(speed[upper], axis=1)),
                               'lower_speed_m_per_s': stats(np.linalg.norm(speed[lower], axis=1))})
        return {'start': start, 'end': end, 'endpoint_velocity_methods': [method_a, method_b],
                'velocity_mismatch_m_per_s': stats(mismatch), 'upper_velocity_mismatch_m_per_s': stats(mismatch[upper]),
                'lower_velocity_mismatch_m_per_s': stats(mismatch[lower]),
                'one_frame_wrap_displacement_equivalent_speed_m_per_s': stats(seam * 60),
                'recorded_neighbor_speeds': around,
                'limits': 'Finite differences of real recorded positions; internal native solver velocities were not captured. Wrap equivalent speed is a diagnostic of a one-frame jump, not a simulated speed.'}
    current_delta = raw[720] - raw[600]; current_distance = np.linalg.norm(current_delta, axis=1)
    top = np.argsort(current_distance)[-20:][::-1]
    localization = {'start': 600, 'end': 720,
                    'largest20_vertices': [{'vertex': int(i), 'row': int(i // columns), 'column': int(i % columns),
                                           'seam_m': float(current_distance[i]), 'delta_world_m': current_delta[i].tolist(),
                                           'start_world_m': raw[600, i].tolist(), 'end_world_m': raw[720, i].tolist()}
                                          for i in top],
                    'per_row': [{'row': r, **stats(current_distance[r * columns:(r + 1) * columns])}
                                for r in range(rows)],
                    'per_column': [{'column': c, **stats(current_distance[c::columns])} for c in range(columns)]}
    actor_authority_path = NATIVE / 'source_actor_phases.json'
    actor_authority = json.loads(actor_authority_path.read_text())
    assert actor_authority['frames'] == list(range(240, 361)) and actor_authority['source_sha256'] == build['source_sha256']
    report = {'status': 'LOOP OPEN; RECORDED ANALYSIS COMPLETE', 'native_saves': 0, 'cloth_solves': 0,
              'raw_samples': 799, 'actual_native_frames': [0, 798], 'review_window': [600, 720],
              'loop_interval_frames': 120, 'fps': 60, 'starts_examined': [240, 678], 'window_count': len(windows),
              'upper_definition': 'All vertices in rows0..36 inclusive; lower rows37..59. Free upper excludes only the8 declared pins.',
              'upper_vertices': int(upper.sum()), 'lower_vertices': int(lower.sum()),
              'selected_window': current, 'all_phase_aligned_windows': aligned,
              'best_phase_aligned_window': best_aligned, 'best_arbitrary_phase_window': best_any,
              'best_arbitrary_rms_window': min(windows, key=lambda row: row['all']['rms_m']),
              'phase_aligned_maximum_improvement_ratio': current['all']['maximum_m'] / best_aligned['all']['maximum_m'],
              'phase_aligned_original_stop_criteria': {'maximum_m': .012, 'rms_m': .004,
                 'matching_windows': [row['start'] for row in aligned if row['all']['maximum_m'] < .012 and row['all']['rms_m'] < .004]},
              'all_windows': windows, 'selected_window_localization': localization,
              'endpoint_motion': [endpoint_motion(start) for start in dict.fromkeys([600, best_aligned['start'], best_any['start']])],
              'original_actor_clock_evidence': {'phase_mapping': setup['phase_mapping'],
                  'source_actor_authority_sha256': sha(actor_authority_path),
                  'documented_original_surface_cycle_seam_m': actor_authority['maximum_surface_cycle_seam_m'],
                  'maximum_selected_pin_cycle_seam_m': current['pins']['maximum_m'],
                  'phase_alignment_limit': 'Arbitrary starts have the same actor phase at their own endpoints but do not start at source240/native0. They cannot replace the saved phase240..360 garment while keeping the frozen original actor clock. Circular reordering only relocates the existing cloth discontinuity.'},
              'native_selection': 'The frozen20min cap selected the latest complete aligned recorded cycle, not the lowest-seam cycle.',
              'proposal_not_implemented': 'Preserve FIXED input/physics/replay triangles and all8 anchors; test a more damped native profile to settle free-hem response. Change only air_damping from1 to4 for the first controlled trial, retaining wind2 and other settings. Evaluate every complete aligned cycle for both endpoint positions and finite-difference velocity continuity. Longer unchanged warmup is not guaranteed because recorded cycle errors are nonmonotonic.',
              'limits': 'Endpoint comparison only; no contacts, hidden control capture, synthetic closure, smoothing, sample edits, native saves or author acceptance. An earlier-window replacement requires its own saved replay/actual-shell/visual audit.',
              'authority_sha256': {'raw': RAW_SHA, 'build': sha(build_path), 'setup': sha(setup_path), 'recipe': setup['recipe_sha256']},
              'elapsed_seconds': time.monotonic() - started, 'tooling_sha256': sha(__file__)}
    path = OUT / 'LOOP_DIAGNOSTICS.json'; path.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'status': report['status'], 'windows': len(windows), 'selected': current,
                      'best_aligned': best_aligned, 'best_any': best_any,
                      'largest_vertex': localization['largest20_vertices'][0], 'report_sha256': sha(path),
                      'elapsed_seconds': report['elapsed_seconds']}, indent=2))
    assert sha(raw_path) == RAW_SHA


if __name__ == '__main__': main()
