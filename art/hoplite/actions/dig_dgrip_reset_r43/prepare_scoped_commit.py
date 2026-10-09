"""Adapt the established private-index commit procedure, retaining foreign staging."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H.parent/'dig_standing_hold_r41/commit_review.py').read_text()
s=s.replace('R41','R43').replace('r41','r43')
s=s.replace("'historical_r40_static_rejected'}", "'historical_r40_static_rejected','verification','current_review_notes','current_shared_dig_candidate','historical_r41_author_reset','accepted_detail_to_preserve','active_contact_policy','approved_primed_pose','unapproved_reusable_body_source','current_static_initial_pose_r36'}")
s=s.replace("item['evidence'] = dig['evidence']", "item['evidence'] = dig['evidence']\n        item['acceptance'] = dig['acceptance']")
s=s.replace("b'2026-10-09 Hoplite human digging reference (author direction'", "b'2026-10-09 Hoplite fresh shovel reset (author direction'")
s=s.replace("('reference_pre_lift_h.blend','reference_pre_lift_m.blend','reference_pre_lift_p.blend')", "('fresh_end_grip_aj.blend',)")
s=s.replace('len(paths) < 160','len(paths) < 500')
s=s.replace("and not Path(p).name.startswith('probe_')", "and not Path(p).name.startswith(('probe_','build_static','prepare_','build_reference_landmarks','build_grasp_refit'))")
s=s.replace('Add Hoplite human-reference static digging pose and failure review','Reset Hoplite digging with new shovel and marked-reference static review')
(H/'commit_review.py').write_text(s,encoding='utf-8')
