"""Record this owned static proposal without changing another deliverable."""
import copy
import hashlib
import json
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]

def ref(path):
    p = ROOT / path
    return {'path': path, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
            'bytes': p.stat().st_size}

def local(name):
    return ref((H / name).relative_to(ROOT).as_posix())

authority = ROOT / 'art/hoplite/actions/DIG_CURRENT.json'
old_bytes = authority.read_bytes()
a = json.loads(old_bytes)
assert a['current_static_study']['revision'] == 'R39 straight-down arm study'
assert a['previous_r38_author_rejected_x']['author_approved'] is False
summary = json.loads((H / 'out/independent_proposed_left_restore_summary.json').read_bytes())
assert summary['mechanical_passed'] and not summary['geometry_passed']
assert not summary['complete_motion_coverage']
proposal = {
    'revision': 'R39 static underhand arm-push proposal',
    'state': 'STATIC_REVIEW_PENDING_ARM_PATH_AND_LEFT_COAT_CONTACTS_OPEN',
    'scene': local('out/end_m36_proposed_left_restore.blend'),
    'start': local('out/start_m36_reference.blend'),
    'recipe': local('out/m36_proposed_left_restore_probe.json'),
    'mechanical_review': local('out/independent_proposed_left_restore.json'),
    'summary': local('out/independent_proposed_left_restore_summary.json'),
    'mechanical_passed': True, 'equipped_geometry_passed': False,
    'media_manifest': local('out/start_and_shove_4view.json'),
    'preview': local('out/start_and_shove_4view.png'),
    'grip_detail': local('out/left_grip_4view.png'),
    'unobstructed_review': local('out/proposed_shove_unobstructed_4view.png'),
    'pixel_review': 'Root inspected start/end front, right, left, back plus shield-hidden four-view and LH grip closeups. Native pixels only.',
    'body_reference': 'Exact corrected M36 starting body; not literal author-approved p14 body. Torso, hips, legs, head, feet, clavicles and fingers fixed between endpoints.',
    'grip_contract': 'LH remains underhand at unchanged M36 shaft station; end restores p14 orientation/radial XY using45deg shaft orbit. Exact M36 LH G deliberately changes under latest author wrist-angle clarification. RH entire source G unchanged.',
    'arm_motion': 'RH elbow down18.2344cm, wrist down17.50cm; LH elbow down6.0373cm, wrist down10.1887cm. RH elbow flex75.79to76.34deg: mainly shoulder swing, not near-lockout extension.',
    'tool_motion': 'Whole tool yaw25deg, five degrees shallower, end shaft40deg above ground; blade minZ=-0.01452735m. Not a pure vertical translation or proved straight thrust path.',
    'remaining': ['Requested straight-down/forward near-extended RH elbow remains unresolved.', 'Left distal arm/coat contacts remain refused:27 new identities versus p14,23 beyond M36 seed.', 'RH wrist near numeric ellipse boundary and LH supination near65deg limit; no intermediate guard coverage.', 'Original p14 body restoration trials refused; M36 body used explicitly as a diagnostic reference, without new author approval.'],
    'complete_native_loop': False, 'author_approved': False, 'installed': False,
    'scope': 'Two static endpoints only. No interpolation, motion approval, full dig/fill, accepted shared bank, sprite export or game install.'
}
a['r39_prior_current_metadata'] = {k: copy.deepcopy(a.get(k)) for k in
    ['current_direction_review', 'preview', 'manifest', 'limitations',
     'current_arm_drive_study', 'latest_author_dig_correction']}
a['latest_request'] = '2026-10-09: stepwise return to starting stance; shoulder/elbow joints must push arms straight down into ground, no added body bend. Latest author clarifies LH must remain UNDERHAND and wrist angle may tilt. Keep shaft station/fingers; no palm flip. Review static poses from at least four directions before connecting motion.'
a['dig_motion_status'] = 'R38 X AUTHOR_REJECTED. R39 two-pose arm-push proposal ready for visual review; mechanical endpoints pass, geometry/path/elbow-extension concerns remain open. No accepted new dig/fill motion.'
a['current_dig_candidate'] = copy.deepcopy(proposal)
a['current_static_end_pose'] = copy.deepcopy(proposal)
a['current_static_study'] = copy.deepcopy(proposal)
a['current_static_study']['folder'] = H.relative_to(ROOT).as_posix()
a['current_static_study']['revision'] = 'R39 straight-down arm study'
a['current_static_study']['body_source'] = summary['references']['frozen_body']
a['current_static_study']['original_anatomical_reference'] = summary['references']['original_anatomical_calibration_assets_rest_fingers_feet']
a['current_static_study']['frame'] = 1
a['current_direction_review'] = proposal['media_manifest']
a['preview'] = proposal['preview']
a['manifest'] = proposal['media_manifest']
a['author_approved'] = False
a['installed'] = False
a['active_full_motion_development'] = None
a['current_arm_drive_study'] = {'state': proposal['state'], 'scope': proposal['scope'],
    'actual_arm_motion': proposal['arm_motion'], 'unresolved_path': proposal['tool_motion']}
a['latest_author_dig_correction'] = {'date': '2026-10-09',
    'type': 'AUTHOR_REJECTED_TORSO_BEND_STATIC_ARM_STEP_AND_UNDERHAND_CLARIFICATION',
    'words': ["He's bending over too much, again use the arms, let's go step by step, return to the original starting position use the joints in the shoulder and elbows to push the arms in a straight down to the ground direction", 'You seem incapable of understanding arm motion, use the arms!!!', "KEEP IT UNDERHAND YOU IDIOT. THAT'S HOW PEOPLE USE SHOVELS. Also, you can adjust the angle by tilting the wrist!"],
    'scope': 'Static start/end arm push before interpolation. Underhand role required; exact wrist angle may change. This is not acceptance of the R39 shown pose.'}
a['author_feedback']['active_chunk'] = 'R39 static arm push; body held fixed during arm study'
a['author_feedback']['scope'] = a['latest_request']
a['current_grip_study']['superseded_by'] = proposal['grip_contract']
a['limitations'] = proposal['remaining'] + [proposal['scope']]
a['unapproved_reusable_body_source_motion_verdict'] = 'R38_AUTHOR_REJECTED; R39_STATIC_ONLY_NO_NEW_BODY_BANK'
a['next_work'] = 'Review actual R39 static start/shove images. Correct LEFT coat overlap and requested forward/near-extended RH elbow and straight shovel thrust; resolve body reference explicitly. Preserve underhand LH at same shaft station with natural guarded wrist tilt. No connecting keys until static stance/path is suitable; complete dig/fill/shared bank/export/game remain open.'
assert authority.read_bytes() == old_bytes, 'Authority changed during preparation'
authority.write_text(json.dumps(a, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

board = ROOT / 'PROJECT_WORK_ITEMS.json'
old_bytes = board.read_bytes()
w = json.loads(old_bytes)
hop = next(p for p in w['deliverables'] if p['id'] == 'U-HOP')
others = {p['id']: copy.deepcopy(p) for p in w['deliverables'] if p['id'] != 'U-HOP'}
hop['current_parts'] = 'Installed and historical component approvals retained. R38 X dig rejected for excessive torso bend and insufficient arm drive. R39 two static poses shown with fixed M36 starting body and underhand LH; arm path/elbow extension and LEFT coat contacts still open. No new motion approval, export or install.'
item = next(i for i in hop['items'] if i['id'] == 'U-HOP-02')
item['status'] = 'open'
item['evidence'] += ' 2026-10-09 R39 static review: art/hoplite/actions/dig_straight_down_r39/out/start_and_shove_4view.png; canonical end2ea141697f5c8c96736c8292a8cf2a07637e9464298f9188230e5801a2d90fe9. M36 body fixed, RH elbow down18.23cm but flex remains76deg; tool yaw25deg makes this not pure vertical. Author requires LH underhand and permits wrist tilt; same shaft station, role preserved, exact LH G changes. Independent two-pose original limits pass, equipped LEFT coat contacts fail. No interpolation/complete motion/game; static pose approval pending.'
assert others == {p['id']: p for p in w['deliverables'] if p['id'] != 'U-HOP'}
assert board.read_bytes() == old_bytes, 'Board changed during preparation'
board.write_text(json.dumps(w, ensure_ascii=False) + '\n', encoding='utf-8')
result = '\n2026-10-09 Sol Hoplite R39 RESULT: static proposal only; canonical end2ea141697f5c8c96736c8292a8cf2a07637e9464298f9188230e5801a2d90fe9 and exact M36 reference bodya46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b. Earlier p14-body restoration fits refused and are preserved; displayed body is explicitly M36, not author-approved p14. Latest author requires LH underhand and allows wrist tilt: restored p14 contact angle at unchanged M36 shaft station, fingers unchanged; RH full G unchanged. RH elbow descends18.23cm with no added body bend but flex stays76deg, tool yaws25deg: requested forward/near-extended elbow and straight thrust not established. Original sealed native limits pass both endpoints; LEFT coat contacts fail, wrist margin tight, no intermediate motion checks. Start/end four-direction native board, shield-hidden arms and LH closeups self-reviewed and independently pinned. U-HOP-02 OPEN; no new source acceptance, body bank, sprites, export, install/game/desktop.\n'
with (ROOT / 'WORK_LOG.md').open('a', encoding='utf-8', newline='') as f:
    f.write(result)
print('R39 owned authority and U-HOP-02 updated; all foreign deliverables preserved')
