"""Fresh paired-open R34 preservation + independently sampled R35 replay.

Run via the existing checked headless launcher on the final candidate, with a
new external output directory as last argument. No scene saves; only one new
cape's visibility/Solidify is temporarily toggled and restored in finally.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

OWN = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/walk_cloak_r35/audit_review')
sys.path.insert(0, str(OWN))
import guard
import native_capture as cap
from replay_v2 import evaluate_replay


def main():
    nc, pinned_helpers = cap.load_collectors()
    bpy = nc.bpy
    candidate = Path(bpy.data.filepath)
    build_file = candidate.parent/'build.json'
    build = json.loads(build_file.read_text())
    assert build['native_steps'] == 301 and build['warmup_frames'] == 120
    assert build['native_review_frames'] == [120,240] and build['review_frames'] == [240,360]
    assert build['review_wrap_gap_m'] > .28, 'Recovery must report the actual unfinished seam'
    out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
    assert candidate.resolve() == Path(build['candidate']).resolve(), 'Wrong build/candidate pairing'
    assert cap.sha(candidate) == build['candidate_sha256'], 'Saved candidate bytes changed'
    assert cap.sha(cap.SOURCE) == cap.SOURCE_SHA == build['source_sha256'], 'R34 authority changed'
    names = {'object': build['replay_object'], 'mesh': build['replay_mesh'],
             'key': build['replay_shape_keys'], 'action': build['replay_action']}
    root = candidate.parent
    for filename, field in [('native_samples.npz', 'native_samples_sha256'),
                            ('SETUP.json', 'setup_sha256'), ('initial.npz', 'initial_sha256')]:
        assert cap.sha(root/filename) == build[field], ('Changed native solve authority', filename)
    base = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/source')
    receipt = json.loads((base/'receipt.json').read_text())
    assert receipt['source_sha256'] == cap.SOURCE_SHA
    assert cap.sha(base/'state.json') == receipt['state_sha256']
    frozen = json.loads((base/'state.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(cap.SOURCE))
    source_state = nc.state()
    assert guard.digest(source_state) == guard.digest(frozen), 'Fresh source differs from pinned baseline'
    source_extra = cap.extra_state(nc)
    source_cloth = bpy.data.objects['Lord_R25_Native_Cape_Replay']
    original_uv_name = source_cloth.data.uv_layers.active.name
    source_uv = np.asarray([list(u.uv) for u in source_cloth.data.uv_layers.active.data], np.float32)
    source_faces = np.asarray([list(p.vertices) for p in source_cloth.data.polygons])
    initial_data = np.load(root/'initial.npz', allow_pickle=False)
    assert np.array_equal(source_uv, initial_data['uv'].astype(np.float32)), 'Simulation input original UV changed'
    assert np.array_equal(source_faces, initial_data['faces']), 'Simulation source cape topology changed'
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    candidate_state = nc.state()
    static = guard.protect_state(frozen, candidate_state, names)
    candidate_extra = cap.extra_state(nc)
    extra = guard.protect_extra(source_extra, candidate_extra, names)
    cape = bpy.data.objects[names['object']]
    assert cape.data.uv_layers.active.name == original_uv_name, 'Original garment UV layer name changed'
    nc.write(out/'state.json', candidate_state)
    nc.write(out/'source_extra.json', source_extra)
    nc.write(out/'candidate_extra.json', candidate_extra)
    # Original actor collector is reused, unchanged. Only the declared new mesh
    # is hidden, and all three original new-mesh flags are restored afterward.
    visible = (cape.hide_render, cape.hide_viewport, cape.hide_get())
    try:
        cape.hide_render = True; cape.hide_viewport = True; cape.hide_set(True)
        original_motion = nc.motion()
    finally:
        cape.hide_render, cape.hide_viewport = visible[:2]; cape.hide_set(visible[2])
        bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
    motion_path = cap.REPO/'art/lord/varangian_base/boot_gold_r34/SAVED_MOTION.json'
    expected_motion = json.loads(motion_path.read_text())
    motion = guard.protect_motion(expected_motion, original_motion)
    assert guard.digest(nc.state()) == guard.digest(candidate_state), 'Actor collection visibility/state not restored'
    replay = evaluate_replay(nc, cape, names, build, root, out, contact=True)
    assert guard.digest(nc.state()) == guard.digest(candidate_state), 'Replay sampling changed native state'
    assert guard.digest(cap.extra_state(nc)) == guard.digest(candidate_extra), 'Replay sampling changed scene/clocks/links'
    negatives = []
    for label, category, name, part in [
        ('original trousers raw geometry', 'meshes', 'Male_Peasant_Legs', 'co'),
        ('source elbow skin', 'meshes', 'Lord_R32_Elbow_Underlay_l', 'weights'),
        ('hidden old garment shape keys', 'meshes', 'Broad shoulder drape and clasp fronts', 'shape_keys'),
        ('weapon grasp binding', 'bindings', 'Lord_Mace', 'parent_bone'),
    ]:
        trial = copy.deepcopy(candidate_state)
        trial['signature'][category][name][part] = 'INTENTIONAL DAMAGING CHANGE'
        try:
            guard.protect_state(frozen, trial, names)
        except AssertionError:
            negatives.append({'probe': label, 'result': 'REJECTED'})
        else:
            raise AssertionError(('Damaging source mutation accepted', label))
    for label, edit in [
        ('wrong new mesh binding', lambda t: t['objects'][names['object']].update(data='Lord_Mace_Mesh')),
        ('detached new Key action', lambda t: t['animation'].__setitem__('Key:' + names['key'], None)),
        ('new actor clock', lambda t: t['animation'].__setitem__('Object:' + names['object'], {'action':'forbidden'})),
        ('undeclared additional actor', lambda t: t['inventory']['objects'].append('Unapproved second cloak')),
    ]:
        trial = copy.deepcopy(candidate_extra); edit(trial)
        try:
            guard.protect_extra(source_extra, trial, names)
        except AssertionError:
            negatives.append({'probe': label, 'result': 'REJECTED'})
        else:
            raise AssertionError(('Damaging binding/inventory mutation accepted', label))
    nc.write(out/'actor_motion.json', original_motion)
    files = {p.name: cap.sha(p) for p in out.iterdir() if p.is_file()}
    own_hashes = {p.name: cap.sha(p) for p in OWN.glob('*.py')}
    report = {'status': 'PRESERVATION AND RECOVERED REPLAY PASS; LOOP SEAM UNFINISHED; CONTACT/VISUAL REVIEW PENDING',
              'source_sha256': cap.SOURCE_SHA, 'candidate_sha256': cap.sha(candidate),
              'candidate': str(candidate), 'build_sha256': cap.sha(build_file),
              'source_receipt_sha256': cap.sha(base/'receipt.json'),
              'R34_motion_authority_sha256': cap.sha(motion_path),
              'helper_manifest_sha256': cap.HELPER_MANIFEST_SHA, 'pinned_helpers': pinned_helpers,
              'audit_tooling_sha256': own_hashes, 'static': static,
              'extra': extra, 'motion': motion, 'replay': replay, 'native_recovery': {'steps':301,'native_frames':[120,240],'display_frames':[240,360],'warmup':120,'loop_seam':'UNFINISHED','wrap_gap_m':build['review_wrap_gap_m']},
              'negative_probes': negatives, 'artifacts_sha256': files, 'native_saves': 0,
              'limitations': 'Current carry only. Pin/step/contact/wrap measurements are review evidence; no visual acceptance, loop closure, collision-free certification, export/install or game acceptance is claimed.'}
    nc.write(out/'audit.json', report)
    print('## R35 full original241 motion and saved raw replay PASS; contacts/visuals require review', flush=True)


if __name__ == '__main__':
    main()
