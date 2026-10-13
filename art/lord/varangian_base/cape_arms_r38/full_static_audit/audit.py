"""Independent full captured R34 preservation with four exact coordinate exceptions.

Actual saved prescriptions are verified first. Only their prescribed original
coordinates are restored in disposable memory for the untouched full collectors.
Never save, solve, recapture the source, or use this projection as visible output.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
PRIOR = REPO / 'art/lord/varangian_base/walk_cloak_r36/attachment_review'
OLD = REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review'
sys.path[:0] = [str(OWN), str(PRIOR), str(OLD)]
import guard
import native_capture as cap
import audit_saved as prior

SOURCE_FOLDER = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/saved_v2')
SOURCE_STATE_SHA = '7aeca9acbe09dd5a90801b93e3ad3856f3023e00b738bc1e19fc8f5343ddd4a7'
SOURCE_COMPACT_SHA = '1d8efea38c1bd4bffcab3a424fbab1a3956431bb933da80d34ac60d2a37ae391'
SOURCE_STATE_DIGEST = '95411a882d90e3ab6feba16ea557c0c2fb25d5984e643552b62004a11f1f7a2d'
SOURCE_COMPACT_DIGEST = '9b4a61f82c2b09d136275c06d67e4dfc90f016176852098517fdf893991c9979'
CANDIDATE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
CANDIDATE_SHA = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
BUILD_SHA = 'db7cb2c4aad370e26c911d2798288a4e8e55f2761514041c5ef72a83c4409c5e'
PLAN = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/local_plan_v4/PLAN.json')
PLAN_SHA = '1fb1fe540d4639f7529472be01e1424fa49948aeede7b5ee0d3141839e9acfc4'
BUILD_RECIPE = REPO / 'art/lord/varangian_base/cape_arms_r38/arm_fit/v2/build.py'
BUILD_RECIPE_SHA = 'e2598badc091f6e5a0a3eabdf23dac6d65a03a24526371110b29517282e76e7d'
BUILD_FREEZE = BUILD_RECIPE.parent / 'FREEZE.json'
BUILD_FREEZE_SHA = 'a5c00fe85e26ba08f3d6ad711a3072660e223f6c8a21596b88d93796e806e0f6'
ALLOWED = {
    'Lord_R30_Proximal_Shoulder_Underlay_l': (140, 36, .025),
    'Lord_R30_Proximal_Shoulder_Underlay_r': (140, 36, .025),
    'Lord_R32_Elbow_Underlay_l': (297, 64, .015),
    'Lord_R32_Elbow_Underlay_r': (320, 103, .015),
}
DEPS = {
    PRIOR / 'audit_saved.py': 'b164aebc1daf05e233bf3e57d5ec840689b1a0914f0dde4cd704a6db8a8ff345',
    OLD / 'native_capture.py': '9b2f6b3dd7e00760bec2ca02a254ec5d8b327247ad025a80dde31d5f21009319',
    OLD / 'guard.py': '775ea0290a5926068923025d2f75ec543c39ffd1170000ff24c90c7646e6572c',
}


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def inventory(bpy):
    kinds = sorted(prop.identifier for prop in bpy.data.bl_rna.properties
                   if prop.type == 'COLLECTION' and prop.identifier != 'rna_type')
    return {kind: sorted(data.name for data in getattr(bpy.data, kind)) for kind in kinds}


def raw_coordinates(mesh):
    result = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get('co', result)
    return result.reshape(-1, 3)


def raw_sha(value):
    return hashlib.sha256(np.ascontiguousarray(value, dtype=np.float32).tobytes()).hexdigest()


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    result = {'status': 'RUNNING', 'process_id': os.getpid(), 'stages': [],
              'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0,
              'coordinate_restore_scope': 'Audit-only disposable memory, four prescribed coordinate subsets; no visible output.'}

    def checkpoint(stage, **fields):
        result['stages'].append({'stage': stage, 'elapsed_seconds': time.monotonic() - started, **fields})
        write(args.out / 'progress.json', result)
        print('## R38 full static', stage, json.dumps(fields), flush=True)

    def budget():
        assert time.monotonic() - started < 220, 'Internal220s audit bound reached; retain partial results'

    try:
        checkpoint('started')
        assert Path(prior.__file__).resolve() == (PRIOR / 'audit_saved.py').resolve()
        assert Path(cap.__file__).resolve() == (OLD / 'native_capture.py').resolve()
        assert Path(guard.__file__).resolve() == (OLD / 'guard.py').resolve()
        for path, expected in DEPS.items():
            assert cap.sha(path) == expected, ('Frozen collector changed', str(path))
        expected_inputs = {CANDIDATE: CANDIDATE_SHA, CANDIDATE.parent / 'build.json': BUILD_SHA,
                           PLAN: PLAN_SHA, BUILD_RECIPE: BUILD_RECIPE_SHA, BUILD_FREEZE: BUILD_FREEZE_SHA,
                           SOURCE_FOLDER / 'source_state.json': SOURCE_STATE_SHA,
                           SOURCE_FOLDER / 'source_compact_controls.json': SOURCE_COMPACT_SHA,
                           cap.SOURCE: cap.SOURCE_SHA}
        for path, expected in expected_inputs.items():
            assert cap.sha(path) == expected, ('Frozen input changed', str(path))
        build, plan = json.loads((CANDIDATE.parent / 'build.json').read_text()), json.loads(PLAN.read_text())
        assert build['candidate_sha256'] == CANDIDATE_SHA and Path(build['candidate']).resolve() == CANDIDATE.resolve()
        assert build['source_sha256'] == plan['source_sha256'] == cap.SOURCE_SHA
        assert Path(build['source']).resolve() == Path(plan['source']).resolve() == cap.SOURCE.resolve()
        assert build['plan_sha256'] == PLAN_SHA and build['recipe_sha256'] == BUILD_RECIPE_SHA
        assert build['freeze_sha256'] == BUILD_FREEZE_SHA and set(plan['objects']) == set(ALLOWED)
        source_state = json.loads((SOURCE_FOLDER / 'source_state.json').read_text())
        source_compact = json.loads((SOURCE_FOLDER / 'source_compact_controls.json').read_text())
        assert guard.digest(source_state) == SOURCE_STATE_DIGEST and guard.digest(source_compact) == SOURCE_COMPACT_DIGEST
        nc, helpers = cap.load_collectors()
        bpy = nc.bpy
        assert Path(bpy.data.filepath).resolve() == CANDIDATE.resolve()
        bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
        before_inventory = inventory(bpy)
        assert before_inventory == source_compact['inventory'], 'Original complete ID inventory changed'
        prescriptions = {}
        originals, saved_arrays = {}, {}
        for name, (count, edited_count, hard_cap) in ALLOWED.items():
            row = plan['objects'][name]
            obj = bpy.data.objects[name]
            assert obj.type == 'MESH' and obj.data.shape_keys is None and obj.data.users == 1
            actual = raw_coordinates(obj.data)
            assert actual.shape == (count, 3) and np.isfinite(actual).all()
            assert row['original_vertices'] == count and row['changed_vertices'] == edited_count
            edits = row['edits']; ids = np.asarray([edit['vertex_id'] for edit in edits], np.int64)
            assert len(ids) == edited_count and len(np.unique(ids)) == edited_count
            assert ids.min() >= 0 and ids.max() < count
            protected = np.asarray(row['protected_vertex_ids'], np.int64)
            complement = np.asarray(sorted(set(range(count)) - set(ids.tolist())), np.int64)
            assert np.array_equal(np.sort(protected), complement) and len(np.unique(protected)) == len(protected)
            original = actual.copy()
            for edit in edits:
                index = edit['vertex_id']
                old = np.asarray(edit['from'], dtype=np.float64)
                target = np.asarray(edit['to'], dtype=np.float64)
                assert old.shape == target.shape == (3,) and np.isfinite(old).all() and np.isfinite(target).all()
                assert np.array_equal(actual[index].astype(np.float64), target), ('Saved coordinate differs from exact frozen target', name, index)
                assert np.array_equal(old, old.astype(np.float32).astype(np.float64)), ('Original coordinate loses native precision', name, index)
                assert not np.array_equal(old, target), ('Empty coordinate exception', name, index)
                assert float(np.linalg.norm(target - old)) <= hard_cap, ('Coordinate hard cap exceeded', name, index)
                original[index] = old
            assert np.array_equal(actual[complement], original[complement])
            original_sha = raw_sha(original)
            assert original_sha == source_state['signature']['meshes'][name]['co'], ('Reconstructed full original coordinates/complements differ from immutable R34 authority', name)
            delta = np.linalg.norm(actual.astype(np.float64) - original.astype(np.float64), axis=1)
            assert set(np.flatnonzero(delta).tolist()) == set(ids.tolist())
            assert delta.max() <= hard_cap
            assert build['changes'][name]['editable_vertices'] == edited_count
            prescriptions[name] = {'vertices': count, 'exact_edit_ids': ids.tolist(),
                                   'protected_complement_vertices': len(complement),
                                   'saved_co_sha256': raw_sha(actual), 'original_co_sha256': original_sha,
                                   'maximum_displacement_m': float(delta.max()), 'hard_cap_m': hard_cap,
                                   'saved_targets_exact': True, 'original_whole_coordinates_match_frozen_R34': True}
            originals[name], saved_arrays[name] = original, actual
        write(args.out / 'ACTUAL_SAVED_COORDINATE_EXCEPTIONS.json', prescriptions)
        result.update(candidate=str(CANDIDATE), candidate_sha256=CANDIDATE_SHA,
                      source_sha256=cap.SOURCE_SHA, build_sha256=BUILD_SHA, plan=str(PLAN), plan_sha256=PLAN_SHA,
                      original_inventory_categories=len(before_inventory), exact_prescriptions=prescriptions,
                      pinned_collectors=helpers, audit_recipe_sha256=cap.sha(__file__),
                      inputs_sha256={str(path): expected for path, expected in expected_inputs.items()})
        checkpoint('all saved prescriptions/caps/complements and original whole co authorities exact', objects=4)
        for name, original in originals.items():
            mesh = bpy.data.objects[name].data
            mesh.vertices.foreach_set('co', original.ravel())
            mesh.update()
            assert np.array_equal(raw_coordinates(mesh), original), ('Audit-only coordinate restore failed', name)
        bpy.context.view_layer.update()
        checkpoint('only four coordinate exceptions restored in disposable audit memory; no save')
        budget(); stage_started = time.monotonic()
        current_state = nc.state()
        actual_digest = guard.digest(current_state)
        native_categories = {name: {'actual': guard.digest(value), 'source': guard.digest(source_state[name]),
                                    'exact': guard.digest(value) == guard.digest(source_state[name])}
                             for name, value in current_state.items()}
        write(args.out / 'original_native_category_digests.json', native_categories)
        assert actual_digest == SOURCE_STATE_DIGEST, ('Captured original native fields differ beyond allowed coordinates', native_categories)
        result['original_native_state_except_four_coordinates'] = {
            'status': 'EXACT AFTER VERIFIED FOUR-COORDINATE WHITELIST RESTORE',
            'actual_typed_digest': actual_digest, 'elapsed_seconds': time.monotonic() - stage_started,
            'collector': 'Unchanged pinned nc.state()'}
        checkpoint('full captured original native fields exact beyond4 prescribed coordinate subsets', typed_digest=actual_digest)
        del current_state
        budget(); stage_started = time.monotonic()
        current_compact = prior.compact_extra(nc)
        actual_compact_digest = guard.digest(current_compact)
        compact_categories = {name: {'actual': guard.digest(value), 'source': guard.digest(source_compact[name]),
                                     'exact': guard.digest(value) == guard.digest(source_compact[name])}
                              for name, value in current_compact.items()}
        write(args.out / 'original_compact_category_digests.json', compact_categories)
        assert actual_compact_digest == SOURCE_COMPACT_DIGEST, ('Captured original controls differ', compact_categories)
        result['original_supplemental_controls'] = {'status': 'EXACT', 'actual_typed_digest': actual_compact_digest,
                                                    'elapsed_seconds': time.monotonic() - stage_started,
                                                    'collector': 'Unchanged pinned prior.compact_extra()'}
        checkpoint('full captured supplemental controls exact', typed_digest=actual_compact_digest)
        budget()
        bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
        assert inventory(bpy) == before_inventory
        for name, actual in saved_arrays.items():
            assert np.array_equal(raw_coordinates(bpy.data.objects[name].data), actual), ('Saved candidate did not restore actual prescribed coordinates', name)
        for path, expected in expected_inputs.items():
            assert cap.sha(path) == expected, ('Frozen source/candidate/authority bytes changed', str(path))
        result.update(status='FULL CAPTURED ORIGINAL STATIC PASS WITH EXACT FOUR COORDINATE EXCEPTIONS; AUTHOR PENDING',
                      elapsed_seconds=time.monotonic() - started, scene_reopened_with_actual_saved_edits=True,
                      source_native_coverage=list(source_state), source_compact_coverage=list(source_compact),
                      limits='Exact captured original R34 schemas except four explicitly verified support-coordinate subsets. Audit-only restoration is not output filtering. No arbitrary field/collision/coverage/motion/cape/author or in-game acceptance claim.',
                      artifacts_sha256={path.name: cap.sha(path) for path in args.out.iterdir() if path.is_file()})
        write(args.out / 'STATIC_AUDIT.json', result)
        print('## R38 full static COMPLETE', result['status'], flush=True)
    except BaseException as error:
        result.update(status='INCOMPLETE/REJECT', failure=str(error), traceback=traceback.format_exc(),
                      elapsed_seconds=time.monotonic() - started)
        write(args.out / 'failure.json', result)
        raise


if __name__ == '__main__':
    main()
