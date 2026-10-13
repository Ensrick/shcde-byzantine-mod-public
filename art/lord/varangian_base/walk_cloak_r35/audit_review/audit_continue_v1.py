"""One authorized read-only continuation of the timed-out saved-cape audit.

Reuses hashed paired snapshots/contact evidence. No repeated actor-motion or
contact capture, no scene save, no changed actor or frozen helper recipe.
"""
import hashlib
import json
import sys
from pathlib import Path

OWN = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/walk_cloak_r35/audit_review')
sys.path.insert(0, str(OWN))
import guard
import native_capture as cap
from replay_v2 import evaluate_replay

PARTIAL = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review/native_recovered_v1')
PARTIAL_SHA = '9d03ebf8ce6977ed7ef29d68839b2b15574d72516869d69a5953fb6c0e49550e'
DEPENDENCIES_SHA = '8c7d0de1eabb8c47348bff4733ad4cb110bd09c12fbd736de1550d6c42200932'


def main():
    print('## R35 continuation entered; verifying frozen dependencies/evidence',flush=True)
    manifest_path = OWN/'CONTINUATION_DEPENDENCIES.json'
    assert cap.sha(manifest_path) == DEPENDENCIES_SHA, 'Continuation dependency manifest changed'
    dependencies = json.loads(manifest_path.read_text())
    for name, expected in dependencies.items():
        assert cap.sha(OWN/name) == expected, ('Changed continuation helper', name)
    assert cap.sha(PARTIAL/'PARTIAL_TIMEOUT.json') == PARTIAL_SHA
    partial = json.loads((PARTIAL/'PARTIAL_TIMEOUT.json').read_text())
    for name, expected in partial['artifacts_sha256'].items():
        print('## R35 continuation verifying artifact',name,flush=True)
        assert cap.sha(PARTIAL/name) == expected, ('Preserved audit evidence changed',name)
    nc, pinned_helpers = cap.load_collectors()
    print('## R35 continuation frozen collectors loaded; verifying native authority',flush=True)
    bpy = nc.bpy
    candidate = Path(bpy.data.filepath)
    build_file = candidate.parent/'build.json'
    build = json.loads(build_file.read_text())
    assert cap.sha(build_file) == partial['build_sha256']
    assert candidate.resolve() == Path(partial['candidate']).resolve()
    assert cap.sha(candidate) == partial['candidate_sha256'] == build['candidate_sha256']
    assert cap.sha(cap.SOURCE) == cap.SOURCE_SHA == build['source_sha256']
    for filename, field in [('native_samples.npz','native_samples_sha256'),
                            ('SETUP.json','setup_sha256'),('initial.npz','initial_sha256')]:
        assert cap.sha(candidate.parent/filename) == build[field]
    names = {'object':build['replay_object'],'mesh':build['replay_mesh'],
             'key':build['replay_shape_keys'],'action':build['replay_action']}
    out = Path(sys.argv[-1]); out.mkdir(parents=True,exist_ok=False)
    print('## R35 continuation loading paired snapshot evidence',flush=True)
    expected_state = json.loads((PARTIAL/'state.json').read_text())
    expected_extra = json.loads((PARTIAL/'candidate_extra.json').read_text())
    cape = bpy.data.objects[names['object']]
    flags = (cape.hide_render,cape.hide_viewport,cape.hide_get())
    try:
        cape.hide_render = cape.hide_viewport = True; cape.hide_set(True)
        bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
        bpy.context.scene.frame_set(360); bpy.context.view_layer.update()
    finally:
        cape.hide_render,cape.hide_viewport = flags[:2];cape.hide_set(flags[2])
        bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
    print('## R35 continuation sampling replay only; protected actors/contact evidence reused',flush=True)
    replay = evaluate_replay(nc,cape,names,build,candidate.parent,out,contact=False)
    print('## R35 continuation replay complete; capturing full post-state',flush=True)
    post_state = nc.state()
    assert guard.digest(post_state) == guard.digest(expected_state), 'Post-sampling native state changed'
    nc.write(out/'post_state.json',post_state)
    print('## R35 continuation post-state exact; collecting supplemental inventory',flush=True)
    post_extra = cap.extra_state(nc)
    assert guard.digest(post_extra) == guard.digest(expected_extra), 'Post-sampling actor clocks/inventory changed'
    nc.write(out/'post_extra.json',post_extra)
    print('## R35 continuation post-inventory exact',flush=True)
    result = {
        'status':'NATIVE POSTCHECKS PASS; RECOVERED CLOAK REMAINS REJECTED/UNFINISHED',
        'source_sha256':cap.SOURCE_SHA,'candidate_sha256':cap.sha(candidate),
        'partial_receipt_sha256':PARTIAL_SHA,'partial':str(PARTIAL),
        'build_sha256':cap.sha(build_file),'dependency_manifest_sha256':DEPENDENCIES_SHA,
        'dependencies':dependencies,'pinned_helpers':pinned_helpers,
        'post_state':'EXACT complete saved state against paired pre-sampling snapshot',
        'post_extra':'EXACT complete ID/clock/constraint/rig/node inventory against paired pre-sampling snapshot',
        'actor_motion':'Prior original 241-phase equality retained as successful frozen-recipe control-flow evidence; phase hashes not persisted before timeout and not recaptured here.',
        'contacts':'Prior actual121 Solidify contact capture retained unchanged; not recaptured here.',
        'replay':replay,'negative_probes':'Standalone actual-snapshot probes separate; not native geometry writes.',
        'artifacts_sha256':{p.name:cap.sha(p) for p in out.iterdir() if p.is_file()},
        'native_saves':0,
        'limitations':'No collision clearance, loop closure, export/install/game approval.28.337cm wrap seam and torso/neck/body free-cloth intersections remain.'
    }
    nc.write(out/'continuation.json',result)
    print('## R35 saved continuation postchecks PASS; cloak quality rejected/unfinished',flush=True)


if __name__ == '__main__':
    main()
