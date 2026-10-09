"""Record the idle-only candidate after actual complete-render inspection.

python finalize_review.py BACKUP_ROOT VIDEO_FILE
Not a visual acceptance substitute; all contact pages must be inspected first.
"""
import datetime, hashlib, json, sys
from pathlib import Path
from PIL import Image, ImageDraw

root, video = map(Path, sys.argv[-2:])
here = Path(__file__).parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p: json.loads(Path(p).read_text())
sewn = root / 'sewn_v1'
r = load(sewn / 'report.json')
audit = load(sewn / 'seam_audit.json')
thick = load(sewn / 'thick_bridge_audit.json')
parent = load(root / 'loop_v2/report.json')
body = load(root / 'loop_v2/reopened_audit.json')
fabric = load(root / 'native_v1/native_fabric_audit.json')
assert sha(r['candidate']) == r['candidate_sha256'] == audit['candidate_sha256']
assert sha(r['source']) == r['source_sha256'] == parent['candidate_sha256']
assert sha(parent['source']) == r['original_idle_source_sha256']
approved_attack = load(here.parent / 'seam_repair_r11/APPROVED_REVIEW.json')
assert sha(approved_attack['candidate']) == approved_attack['candidate_sha256']
assert not any(body['protected_asset_changes'].values())
assert body['all_display_samples_clear'] and body['half_frame_observations'] == 361
assert body['maximum_body_weapon_error_m'] < 1e-5
assert not any(audit['protected_asset_changes'].values()) and audit['body_error_m'] == 0
assert audit['samples'] == 361 and audit['display_error_m'] < 1e-5
assert not audit['new_bridge_body_crossings'] and audit['minimum_bridge_area_m2'] > 1e-10
assert all(not audit['topology'][k] for k in ['unsewn_shared_edges', 'nonmanifold_edges', 'inconsistent_orientation_edges'])
assert sum(o['baseline_aperture_rays'] for o in audit['aperture_rays']) > 0
assert all(not o['unfilled_rays'] for o in audit['aperture_rays'])
assert thick['samples'] == 361 and thick['clear'] and not thick['crossings']
closure = parent['loop_closure']
assert closure['endpoint_max_m'] < 1e-5 and closure['maximum_correction_m'] < .002
assert closure['endpoint_velocity_difference_m_per_frame'] <= closure['native_maximum_internal_velocity_change_m_per_frame']
transport = load(root / 'decode_v1/pixel_audit.json')
assert transport['pass_transport']
coverage = load(root / 'contact_pages_v1/coverage.json')
assert coverage['frames'] == 181 and len(coverage['pages']) == 10
for view in ['game_rear', 'quarter']:
    folder = root / f'review_v1/cycles_{view}'
    receipt = load(folder / 'receipt.json')
    assert receipt['candidate_sha256'] == r['candidate_sha256']
    assert receipt['frames'] == [660, 840] and receipt['fps'] == 60
    assert receipt['engine'] == 'CYCLES' and receipt['samples'] == 16
    assert receipt['denoiser'] == 'OPENIMAGEDENOISE'
    assert len(list(folder.glob('*.png'))) == 181

comparison = root / 'Lord_Rest_R12_Connected_Shoulders.png'
assert not comparison.exists()
page = Image.new('RGB', (960, 510), (35, 35, 35))
draw = ImageDraw.Draw(page)
for x, folder, label in [(0, 'native_proof_v1', 'Native idle: open shoulder seam'),
                          (480, 'sewn_proof_v1', 'R12: connected shoulder seam')]:
    im = Image.open(root / folder / 'close_rear_704.png').convert('RGB')
    assert im.size == (480, 480)
    page.paste(im, (x, 30))
    draw.text((x + 10, 8), label, fill='white')
page.save(comparison)
record = dict(
    recorded_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    status='PROPOSED', author_approved=False, exported=False, installed=False,
    original_idle_source_sha256=r['original_idle_source_sha256'],
    source=r['source'], source_sha256=r['source_sha256'],
    candidate=r['candidate'], candidate_sha256=r['candidate_sha256'],
    sample_archive_sha256=sha(sewn / 'sewn_display.npz'),
    recipes={p.name: sha(p) for p in sorted(here.glob('*.py'))},
    approved_seam_recipe_sha256=r['approved_seam_recipe_sha256'],
    protected_assets_and_original_actions_changed=body['protected_asset_changes'],
    maximum_body_weapon_error_vs_original_m=body['maximum_body_weapon_error_m'],
    maximum_body_weapon_error_sewing_vs_parent_m=audit['body_error_m'],
    maximum_declared_replay_error_m=audit['display_error_m'],
    contact_samples=361, topology=audit['topology'],
    aperture_rays=audit['aperture_rays'], thick_bridge=thick,
    native_fabric=fabric, loop_closure=closure,
    comparison=dict(path=str(comparison), sha256=sha(comparison)),
    video=dict(filename=video.name, sha256=sha(video), fps=60, frames=181,
               duration_seconds=181 / 60, transport=transport['samples']),
    coverage=dict(frames=181, angles=2, tile_pages=10,
                  page_hashes=[p['sha256'] for p in coverage['pages']],
                  inspection='Single-agent still-sequence inspection of all ten pages and close-ups; not realtime playback or author acceptance.'),
    scope='Approved standing idle, cloak only. Gravity-only native solve, three warmup cycles, explicit small position-only loop correction, connected shoulder seam. Body, fists, mace, original assets/actions/materials preserved. No sprites or installation.',
    limitations=[
        'Position-closed loop is not exact finite-velocity or C1 closure; approved pin/body motion is preserved.',
        'Reopened checks sample half frames; no continuous-time or universal self-contact guarantee.',
        'Thick seam audit excludes unchanged fitted mantle and two short outer sidewalls.',
        'Reduced-resolution Cycles reviews use the actual atlas lighting and tint; full sprite export remains separate.',
        'Death cloak and other Lord actions remain separate open tasks.',
        'Exact external source files and recorded preservation helper are required; this is not a standalone fresh-clone asset package.',
    ],
)
(here / 'PROPOSED_REVIEW.json').write_text(json.dumps(record, indent=2) + '\n')
print('Recorded proposed idle R12:', r['candidate_sha256'])
