"""Archive a completed review without changing its model or rendered pixels."""
import hashlib, json, shutil, sys
from pathlib import Path

root = Path(sys.argv[1])
repo = Path(__file__).resolve().parents[4]
owned = Path(__file__).resolve().parent
audit = json.loads((root/'audit.json').read_text())
transport = json.loads((root/'packaged/transport.json').read_text())
inspection = json.loads((owned/'VISUAL_INSPECTION.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert len(inspection['contact_pages']) == 8
assert all(sha(p) == h for p,h in inspection['contact_pages'].items())
assert audit['replay_error_m'] < 1e-5
assert audit['bone_error'] < 1e-5
assert len(audit['contact_samples']) == 121
dest = Path('C:/Users/danjo/Downloads/Lord_Walk_R19')
dest.mkdir(exist_ok=True)
files = {}
for view in ['quarter', 'side']:
    assert transport[view]['render_frames'] == 61
    for ext in ['gif', 'mp4']:
        source = root/'packaged'/f'Lord_Walk_R19_{view}.{ext}'
        assert source.exists() and source.stat().st_size > 1000
        target = dest/source.name
        shutil.copy2(source, target)
        assert sha(target) == sha(source)
        files[target.name] = sha(target)
    source = root/view/'frame_000.png'
    target = dest/f'{view}.png'
    shutil.copy2(source, target)
    files[target.name] = sha(target)
maximum = {}
for sample in audit['contact_samples']:
    for name, count in sample['contacts'].items():
        maximum[name] = max(maximum.get(name, 0), count)
self_max = max(x.get('nonadjacent_self_pairs', 0) for x in audit['contact_samples'])
receipt = dict(
    status='PROPOSED - complete armed-walk review; author verdict pending',
    date='2026-10-10', author_verdict=None,
    candidate=audit['candidate'], candidate_sha256=audit['candidate_sha256'],
    protected_current_source='C:/CodexArtBackups/lord-varangian/idle_cloak_r18/loop_v4/Lord_Idle_Cloak_R18_POSITION_CLOSED.blend',
    original_walk='D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Walk.blend',
    source=audit['source'], source_sha256=audit['source_sha256'],
    physics_setup='C:/CodexArtBackups/lord-varangian/walk_cloak_r19/native_v3/Native_Setup.blend',
    raw_archive='C:/CodexArtBackups/lord-varangian/walk_cloak_r19/native_v3/native_samples.npz',
    raw_sha256=audit['raw_sha256'], replay_error_m=audit['replay_error_m'],
    bone_error=audit['bone_error'], source_actions_preserved=audit['source_actions_preserved'],
    exact_surface_comparison_frames=audit['protected_surface_frames'],
    native_contact_samples=121, sampled_self_checks=13,
    contact_maximum_pairs=maximum, sampled_self_maximum_pairs=self_max,
    maximum_native_step_m=audit['maximum_step_m'], native_wrap_gap_m=audit['native_wrap_gap_m'],
    headwind=dict(strength=30, units='Blender solver units, not metres per second', direction=[0,1,0], noise=0, flow=0),
    clock=dict(native_fps=60, native_steps=361, warmup_frames=240, review_frames=[240,360], preview_fps=30, preview_frames=61),
    raw_display_processing='None. Exact native positions, no closure, smoothing or projection.',
    saved_clock_rebind='Original approved source sampled at a shared whole-action phase. Explicitly rebound from Native_Setup after source reopen; raw cloth unchanged.',
    preview_directory=str(dest), preview_files=files,
    visual_review=inspection['summary'],
    limitations=audit['limits'] + ['Loop endpoint is not closed. Sampled covered helmet/self contacts must be assessed separately from visual appearance. No all-action approval.'],
    installed=False,
    recipes={p.name:sha(p) for p in sorted(owned.glob('*.py'))},
)
for key in ['protected_current_source', 'original_walk', 'physics_setup']:
    receipt[key+'_sha256'] = sha(receipt[key])
assert sha(receipt['candidate']) == receipt['candidate_sha256']
(owned/'PROPOSED_REVIEW.json').write_text(json.dumps(receipt, indent=2)+'\n')
shutil.copy2(root/'audit.json', owned/'SAVED_AUDIT.json')
shutil.copy2(root/'packaged/transport.json', owned/'TRANSPORT.json')
(dest/'Review.json').write_text(json.dumps(receipt, indent=2)+'\n')
print(json.dumps(dict(preview=str(dest), contact_maximum_pairs=maximum, self_maximum=self_max, wrap_mm=audit['native_wrap_gap_m']*1000)))
