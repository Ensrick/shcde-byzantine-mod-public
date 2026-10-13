"""Candidate-only original static comparison using persisted exact authorities.

Only the four explicitly identified new garment IDs are removed in disposable
memory. The saved scene is never changed. Frozen collectors remain untouched.
"""
import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path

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
PRIOR_SHA = 'b164aebc1daf05e233bf3e57d5ec840689b1a0914f0dde4cd704a6db8a8ff345'
CAP_SHA = '9b2f6b3dd7e00760bec2ca02a254ec5d8b327247ad025a80dde31d5f21009319'
GUARD_SHA = '775ea0290a5926068923025d2f75ec543c39ffd1170000ff24c90c7646e6572c'
ALLOWED_CANDIDATES = tuple(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37') / branch / 'Lord_R37_Cloaked_Walk.blend'
                           for branch in ('damped_v1', 'air_drag_v1'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def inventory(bpy):
    categories = sorted(p.identifier for p in bpy.data.bl_rna.properties
                        if p.type == 'COLLECTION' and p.identifier != 'rna_type')
    return {kind: sorted(data.name for data in getattr(bpy.data, kind)) for kind in categories}


def action_counts(bpy):
    actions = {}
    for action in bpy.data.actions:
        curves = []
        if action.is_action_layered:
            for layer in action.layers:
                for strip in layer.strips:
                    if hasattr(strip, 'channelbags'):
                        for bag in strip.channelbags: curves.extend(bag.fcurves)
        else:
            curves = list(action.fcurves)
        actions[action.name] = {'fcurves': len(curves),
                                'keyframe_points': sum(len(curve.keyframe_points) for curve in curves),
                                'sampled_points': sum(len(curve.sampled_points) for curve in curves)}
    return actions


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--candidate-path', type=Path, required=True)
    parser.add_argument('--build-sha', required=True)
    parser.add_argument('--focused-receipt', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = args.out; out.mkdir(parents=True, exist_ok=False)
    result = {'status': 'RUNNING', 'process_id': os.getpid(), 'native_saves': 0,
              'native_solves': 0, 'source_recaptures': 0, 'stages': [],
              'new_garment_static_scope': 'Explicit four new IDs recorded then excluded in memory; new garment verification belongs to the separate focused audit.'}
    def checkpoint(stage, **fields):
        result['stages'].append({'stage': stage, 'elapsed_seconds': time.monotonic() - started, **fields})
        write(out / 'progress.json', result); print('## static', stage, json.dumps(fields), flush=True)
    def budget():
        assert time.monotonic() - started < 570, 'Finite internal static-audit budget reached; retain actual partial comparisons'
    try:
        checkpoint('started', process_id=os.getpid())
        assert Path(prior.__file__).resolve() == (PRIOR / 'audit_saved.py').resolve()
        assert cap.sha(PRIOR / 'audit_saved.py') == PRIOR_SHA
        assert cap.sha(OLD / 'native_capture.py') == CAP_SHA and cap.sha(OLD / 'guard.py') == GUARD_SHA
        state_path, compact_path = SOURCE_FOLDER / 'source_state.json', SOURCE_FOLDER / 'source_compact_controls.json'
        assert cap.sha(state_path) == SOURCE_STATE_SHA and cap.sha(compact_path) == SOURCE_COMPACT_SHA
        source_state, source_compact = json.loads(state_path.read_text()), json.loads(compact_path.read_text())
        assert guard.digest(source_state) == SOURCE_STATE_DIGEST and guard.digest(source_compact) == SOURCE_COMPACT_DIGEST
        nc, helpers = cap.load_collectors(); bpy = nc.bpy
        candidate = Path(bpy.data.filepath); build_path = candidate.parent / 'build.json'
        assert args.candidate_path.resolve() in tuple(p.resolve() for p in ALLOWED_CANDIDATES), 'Candidate is not an authorized R37 trial path'
        assert candidate.resolve() == args.candidate_path.resolve(), 'Unexpected candidate path'
        assert cap.sha(build_path) == args.build_sha, 'Frozen build receipt changed'
        build = json.loads(build_path.read_text())
        assert build['replay_object'] == 'Lord_R37_Native_Cape_Replay', 'Wrong new garment object'
        assert candidate.resolve() == Path(build['candidate']).resolve()
        assert cap.sha(candidate) == args.candidate_sha == build['candidate_sha256']
        assert cap.sha(cap.SOURCE) == cap.SOURCE_SHA == build['source_sha256']
        before = inventory(bpy); expected_inventory = source_compact['inventory']
        assert set(before) == set(expected_inventory), 'ID inventory schema changed'
        allowed = {'objects': 'Object', 'meshes': 'Mesh', 'shape_keys': 'Key', 'actions': 'Action'}
        names = {}
        for kind in before:
            added = sorted(set(before[kind]) - set(expected_inventory[kind]))
            removed = sorted(set(expected_inventory[kind]) - set(before[kind]))
            assert not removed, ('Protected source ID removed', kind, removed)
            if kind in allowed:
                assert len(added) == 1 and before[kind] == sorted(expected_inventory[kind] + added), ('Expected one explicit addition', kind, added)
                names[kind] = added[0]
            else:
                assert before[kind] == expected_inventory[kind], ('Undeclared ID addition/change', kind, added)
        cape, mesh, key, action = (getattr(bpy.data, kind)[names[kind]] for kind in ('objects', 'meshes', 'shape_keys', 'actions'))
        assert cape.name == build['replay_object'] and cape.type == 'MESH'
        assert cape.data == mesh and mesh.shape_keys == key
        assert key.animation_data and key.animation_data.action == action
        assert not cape.animation_data and not mesh.animation_data
        assert len(set(names.values())) == 4
        assert all(data.library is None for data in (cape, mesh, key, action))
        original_ids = {data for kind in before for data in getattr(bpy.data, kind)} - {cape, mesh, key, action}
        users = bpy.data.user_map(subset={mesh, key, action})
        assert not any(user in original_ids for data in (mesh, key, action) for user in users.get(data, set())), 'Original ID references a new garment ID'
        links = {'scenes': {scene.name: sorted(obj.name for obj in scene.objects) for scene in bpy.data.scenes},
                 'collections': {collection.name: sorted(obj.name for obj in collection.objects) for collection in bpy.data.collections},
                 'scene_root_collections': {scene.name: sorted(obj.name for obj in scene.collection.objects) for scene in bpy.data.scenes}}
        record = {'candidate_sha256': args.candidate_sha, 'build_sha256': cap.sha(build_path), 'full_ID_inventory_before': before,
                  'new_IDs': {kind: {'name': names[kind], 'id_type': data.bl_rna.identifier, 'users': data.users}
                              for kind, data in zip(('objects', 'meshes', 'shape_keys', 'actions'), (cape, mesh, key, action))},
                  'links': links, 'mesh_vertices': len(mesh.vertices), 'mesh_polygons': len(mesh.polygons),
                  'shape_blocks': len(key.key_blocks), 'shape_points': sum(len(block.data) for block in key.key_blocks),
                  'material_slots': [{'link': slot.link, 'material': slot.material.name if slot.material else None} for slot in cape.material_slots],
                  'rule': 'Remove only these four new IDs in disposable memory, never save; protected original IDs and materials remain.'}
        write(out / 'EXPLICIT_ADDITION_BEFORE_REMOVAL.json', record)
        bpy.data.batch_remove(ids={cape, mesh, key, action})
        after = inventory(bpy); assert after == expected_inventory, 'Post-removal inventory differs from complete protected source inventory'
        bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
        write(out / 'original_action_counts.json', action_counts(bpy))
        result.update(candidate=str(candidate), candidate_sha256=args.candidate_sha,
                      source_sha256=cap.SOURCE_SHA, source_state_sha256=SOURCE_STATE_SHA,
                      source_compact_sha256=SOURCE_COMPACT_SHA, addition=names,
                      pinned_helpers=helpers, tooling_sha256=cap.sha(__file__))
        checkpoint('exact four IDs removed in memory; original inventory exact', categories=len(after),
                   receipt_sha256=cap.sha(out / 'EXPLICIT_ADDITION_BEFORE_REMOVAL.json'))
        budget(); base_started = time.monotonic()
        current_state = nc.state()
        actual_digest = guard.digest(current_state)
        category_digests = {name: {'actual': guard.digest(value), 'source': guard.digest(source_state[name]),
                                  'exact': guard.digest(value) == guard.digest(source_state[name])} for name, value in current_state.items()}
        write(out / 'original_native_state_category_digests.json', category_digests)
        assert actual_digest == SOURCE_STATE_DIGEST, ('Original frozen native state differs', category_digests)
        result['original_native_state'] = {'status': 'EXACT', 'actual_typed_digest': actual_digest,
                                           'collector': 'Untouched pinned nc.state', 'elapsed_seconds': time.monotonic() - base_started}
        checkpoint('all original frozen native state exact', **result['original_native_state'])
        del current_state
        budget(); compact_started = time.monotonic()
        current_compact = prior.compact_extra(nc)
        actual_compact_digest = guard.digest(current_compact)
        category_digests = {name: {'actual': guard.digest(value), 'source': guard.digest(source_compact[name]),
                                  'exact': guard.digest(value) == guard.digest(source_compact[name])} for name, value in current_compact.items()}
        write(out / 'original_compact_category_digests.json', category_digests)
        assert actual_compact_digest == SOURCE_COMPACT_DIGEST, ('Original supplemental writable controls differ', category_digests)
        result['original_supplemental_controls'] = {'status': 'EXACT', 'actual_typed_digest': actual_compact_digest,
                                                   'collector': 'Unchanged pinned prior.compact_extra', 'elapsed_seconds': time.monotonic() - compact_started}
        checkpoint('all original supplemental writable controls exact', **result['original_supplemental_controls'])
        if args.focused_receipt:
            focused = json.loads(args.focused_receipt.read_text())
            assert focused['candidate_sha256'] == args.candidate_sha and focused['build_sha256'] == args.build_sha, 'Focused receipt is from a different candidate'
            result['focused_receipt'] = {'path': str(args.focused_receipt), 'sha256': cap.sha(args.focused_receipt),
                                         'scope': 'External addition/motion/contact evidence; not inferred from this static original-ID check.'}
        bpy.ops.wm.open_mainfile(filepath=str(candidate))
        assert inventory(bpy) == before, 'Original saved candidate inventory did not restore in memory'
        assert cap.sha(candidate) == args.candidate_sha and cap.sha(cap.SOURCE) == cap.SOURCE_SHA
        assert cap.sha(build_path) == args.build_sha, 'Build receipt changed during static audit'
        result.update(status='ALL ORIGINAL CAPTURED STATIC FIELDS EXACT', elapsed_seconds=time.monotonic() - started,
                      scene_restored_in_memory=True,
                      source_native_coverage=list(source_state), source_compact_coverage=list(source_compact),
                      limits='Exact coverage is the persisted frozen collector schemas, not every possible Blender field. New garment is explicitly excluded and needs its separate focused verification; no motion/contact/loop/author approval inferred.',
                      artifacts_sha256={p.name: cap.sha(p) for p in out.iterdir() if p.is_file()})
        write(out / 'STATIC_AUDIT.json', result); print('## static COMPLETE', result['status'], flush=True)
    except BaseException as error:
        result.update(status='INCOMPLETE/REJECT', failure=str(error), traceback=traceback.format_exc(),
                      elapsed_seconds=time.monotonic() - started)
        write(out / 'failure.json', result); raise


if __name__ == '__main__': main()
