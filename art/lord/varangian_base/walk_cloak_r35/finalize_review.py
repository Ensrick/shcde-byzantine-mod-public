"""Retain exact completed preview receipts without claiming a finished cape."""
from pathlib import Path
import json
import sys

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN / 'media_review'))
from media_common import ROOT, OUT, sha, read_json

audit_path = ROOT / 'audit_review/combined_review_v1/audit.json'
audit = read_json(audit_path)
assert audit['status'].startswith('PRESERVATION/REPLAY CHECKS COMPLETE')
assert audit['native_saves'] == 0 and not audit['loop_export_ready']
build_path = ROOT / 'recovered_v1/build.json'
build = read_json(build_path)
media = read_json(OUT / 'MEDIA.json')
visual = read_json(OWN / 'VISUAL_REVIEW.json')
overview = read_json(OWN / 'OVERVIEW_VISUAL_REVIEW.json')
cleanup = read_json(ROOT / 'CLEANUP.json')
assert audit['candidate_sha256'] == build['candidate_sha256'] == media['native_sha256'] == visual['candidate_sha256']
assert sha(build['candidate']) == build['candidate_sha256']
assert visual['decoded_frames_inspected'] == 240 and not visual['export_ready']
assert overview['status'] == visual['status'] == 'SELF-REVIEW COMPLETE; AUTHOR PENDING'
assert cleanup['deletions_performed'] == 240 and cleanup['status'] == 'COMPLETE VERIFIED'
proposal = {
    'status': 'FULL WALK PREVIEW READY; CLOAK FIT/LOOP OPEN; AUTHOR PENDING',
    'decision': 'REVIEWABLE PROTOTYPE; NECKLINE AND LOOP OPEN',
    'source': build['source'], 'source_sha256': build['source_sha256'],
    'candidate': build['candidate'], 'candidate_sha256': build['candidate_sha256'],
    'build_receipt': str(build_path), 'build_sha256': sha(build_path),
    'native_cloth': {'actual_steps': 301, 'warmup_frames': 120,
                     'simulation_window': [120, 240], 'display_window': [240, 360],
                     'raw_samples_sha256': build['native_samples_sha256'],
                     'loop_gap_m': build['review_wrap_gap_m'], 'synthetic_closure': False},
    'saved_native_audit': audit['status'],
    'audit_receipt': str(audit_path), 'audit_sha256': sha(audit_path),
    'actor_motion_limit': audit['original_actor_motion'],
    'post_sampling': 'Full source state, ID inventory, constraints, rig and clocks exact in separate checked continuation. Exact saved raw replay also checked independently.',
    'visual_review': visual['status'], 'visual_review_sha256': sha(OWN / 'VISUAL_REVIEW.json'),
    'media': str(OUT), 'media_receipt_sha256': sha(OUT / 'MEDIA.json'),
    'overview': str(OUT / 'all_angles_walk.mp4'),
    'overview_review_sha256': sha(OWN / 'OVERVIEW_VISUAL_REVIEW.json'),
    'complete_walk_views': list(media['views']), 'decoded_frames_reviewed': 240,
    'team_color': 'Original procedural wool-PBR preserved, scoped red/blue preview cloak; purple and gold source pieces remain exact.',
    'next_correction': 'Fit the entire new upper attachment strip outside current armor using the actual gate, preserving old garment/body. Then continuous longer native warmup and phase-matched loop review; no invented frames or unreviewed geometry blend.',
    'quality': 'New neck/chest/body crossings, upper bunching and283mm cycle reset are unresolved. This model is retained only as a full-motion prototype, not a final sprite source.',
    'hardening': ['Actual bad attachment rejected by seven input-gate regressions',
                  'Partial renders inherited only after frozen-provenance/metadata/probe checks',
                  'Private material OBJECT override cleared before returning to DATA',
                  'Failed native audit continued by stage instead of falsely labeled complete'],
    'storage': {'new_native_scenes': 1, 'new_native_zip': False,
                'owned_pngs_pruned': 240, 'bytes_reclaimed': cleanup['reclaimed_bytes'],
                'cleanup_sha256': sha(ROOT / 'CLEANUP.json')},
    'author_approval_of_new_cloak': False, 'export_ready': False, 'installed': False,
    'desktop_or_game_used': False}
target = OWN / 'PROPOSED_REVIEW.json'
assert not target.exists()
target.write_text(json.dumps(proposal, indent=2), encoding='utf-8')
brief = read_json(OWN / 'BRIEF.json')
brief['status'] = proposal['status']
(OWN / 'BRIEF.json').write_text(json.dumps(brief, indent=2), encoding='utf-8')
print('R35 complete motion prototype review recorded; fit/loop remain open')
