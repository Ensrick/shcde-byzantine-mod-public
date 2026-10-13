"""Record checked-run timeout honestly from preserved raw audit evidence.

No Blender import, scene mutation, replacement audit.json or source edits.
"""
import hashlib
import json
from pathlib import Path
import numpy as np

OUT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/audit_review/native_recovered_v1')
ROOT = OUT.parents[1]
REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
LOG = REPO/'art/varangian/_scratch/logs/lord_r35_recovered_audit_v1.log'
ERR = LOG.with_suffix('.err')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4*1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    target = OUT/'PARTIAL_TIMEOUT.json'
    assert not target.exists(), 'Keep previous receipt evidence'
    assert not (OUT/'audit.json').exists(), 'A final receipt must not be relabelled partial'
    build_path = ROOT/'recovered_v1/build.json'
    build = json.loads(build_path.read_text())
    dispatch_path = Path(str(OUT)+'.dispatch')/'dispatch.json'
    dispatch = json.loads(dispatch_path.read_text())
    assert sha(build['candidate']) == build['candidate_sha256'] == dispatch['source_sha256']
    samples = np.load(ROOT/'recovered_v1/native_samples.npz', allow_pickle=False)
    saved = np.load(OUT/'replay_motion.npz', allow_pickle=False)
    world = saved['world_positions']
    raw = samples['positions'][120:241]
    expected = np.empty_like(world)
    expected[::2] = raw
    expected[1::2] = (raw[:-1]+raw[1:])*.5
    replay_error = float(np.linalg.norm(world-expected, axis=2).max())
    assert replay_error <= 1e-6 and np.isfinite(world).all()
    contacts = json.loads((OUT/'contacts.json').read_text())
    assert contacts['summary']['integer_phases'] == 121
    log = LOG.read_text()
    assert '## R33 native motion 240 /240' in log
    assert ERR.stat().st_size == 0
    report = {
        'status': 'PARTIAL NATIVE AUDIT: CHECKED RUN TIMED OUT AT 900 SECONDS; FINAL POSTCHECKS NOT ESTABLISHED',
        'source_sha256': build['source_sha256'],
        'candidate': build['candidate'],
        'candidate_sha256': build['candidate_sha256'],
        'build_sha256': sha(build_path),
        'dispatch_sha256': sha(dispatch_path),
        'dispatched_recipe_sha256': dispatch['recipe_sha256'],
        'completed_control_flow': [
            'Fresh paired immutable source/candidate state and supplemental inventories passed before saved state/extra files were written.',
            'All 241 protected actor half phases were collected and protect_motion returned before replay evaluation; actor hashes were not persisted before timeout.',
            'Pre-replay visibility/state restoration passed before evaluate_replay.',
            'All 121 saved native integer samples and 120 declared linear halves passed before replay_motion.npz was written.',
            'All 121 discrete integer Solidify contact samples completed before contacts.json was written.'
        ],
        'pending_or_unpersisted': [
            'Final post-replay native state and supplemental inventory rechecks have no completion marker or final receipt.',
            'Native end-of-run negative probes have no persisted verdict.',
            'actor_motion.json was not written; original phase hash equality is control-flow evidence, not a standalone saved phase-hash receipt.',
            'audit.json is absent; no full native audit PASS is claimed.'
        ],
        'replay_evidence': {
            'shape': list(world.shape),
            'triangles_shape': list(saved['triangles_by_phase'].shape),
            'native_frames': [120,240],
            'display_frames': [240,360],
            'maximum_replay_error_m': replay_error,
            'pin_error_to_sewn_targets_m': float(np.linalg.norm(world[::2,saved['pins']]-saved['native_targets'],axis=2).max()),
            'maximum_half_step_m': float(np.linalg.norm(np.diff(world,axis=0),axis=2).max()),
            'loop_seam': 'UNFINISHED',
            'wrap_gap_m': float(np.linalg.norm(world[-1]-world[0],axis=1).max()),
            'all_finite': True
        },
        'contacts': contacts['summary'],
        'contact_limits': contacts['limits'],
        'root_quality_verdict': 'Recorded cloak input/contact gate rejected; review prototype only. This audit does not override the rejection.',
        'artifacts_sha256': {p.name: sha(p) for p in OUT.iterdir() if p.is_file()},
        'log_sha256': sha(LOG),
        'stderr_sha256': sha(ERR),
        'native_saves': 0,
        'limitations': 'No full post-sampling preservation pass, collision-clear claim, loop approval, export, deployment or game acceptance.'
    }
    target.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps({'status':report['status'],'receipt':str(target),'sha256':sha(target),'replay':report['replay_evidence']}))


if __name__ == '__main__':
    main()
