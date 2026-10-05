"""Reconcile the Sentinel queue with its measured Archer carrier and author receipts."""
import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
UNIT = ROOT / 'art/sentinel'
WORDS = "What? Are you retarded? We've been doing this awhile and we have guidance, a list of animations we need. This is not one of them you idiot."
FOLLOWUP = "Are you tracking what's completed and what needs doing?"


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\r\n')


def main():
    tracker_path = UNIT / 'CURRENT_REVIEW.json'
    t = read(tracker_path)
    if t.get('last_author_scope_override'):
        raise RuntimeError('Later author scope supersedes this historical reconciliation. Read ANIMATION_CHECKLIST.json and the Claude handoff; do not restore stab/ladder fall/three deaths.')
    keys = ['approved_walk', 'approved_sprint', 'approved_level_shooting',
            'approved_upward_shooting', 'approved_downward_shooting',
            'approved_alert_idle', 'approved_relaxed_idle', 'approved_bow_deformation']
    protected = {key: copy.deepcopy(t[key]) for key in keys}
    carrier = ROOT / 'art/hoplite/CARRIER_ARCHER.md'
    assert 'It has no hit or' in carrier.read_text(encoding='utf-8')
    assert t['approved_walk']['action'] == 'Sentinel_Walk_R48'
    assert t['approved_walk']['candidate_sha256'] == '279b0708601ddc10169d312066ceac857ecc4a3bfa7eaa5f51bb9c12dd06a429'
    assert t['approved_sprint']['action'] == 'Sentinel_Sprint_R45'
    rows = []
    for identifier, label, key, slots in [
        ('walk', 'Walk', 'approved_walk', '0-127 and in-betweens'),
        ('sprint', 'Sprint (future faster-speed variant)', 'approved_sprint', '128-255 and in-betweens'),
        ('shoot_level', 'Level draw / aim / release', 'approved_level_shooting', '256-327, 384-447'),
        ('shoot_up', 'Upward draw / aim / release', 'approved_upward_shooting', '256-319, 448-543'),
        ('shoot_down', 'Downward draw / aim / release', 'approved_downward_shooting', '256-319, 544-639'),
        ('alert_idle', 'Alert idle (bow up)', 'approved_alert_idle', '688-703'),
        ('relaxed_idle', 'Relaxed idle (bow down)', 'approved_relaxed_idle', '688-703'),
    ]:
        receipt = t[key]
        rows.append({'id': identifier, 'label': label, 'slots': slots,
                     'status': 'author_approved_3d', 'action': receipt['action'],
                     'approval_key': key, 'candidate_sha256': receipt['candidate_sha256'],
                     'review': receipt.get('review', 'review/rear_foot_r27'),
                     'author_words': receipt.get('author_words', receipt.get('evidence', {}).get('author_words'))})
    pending = [
        ('melee_stab', 'Hand-axe stab / primary melee (also building attack)', '792-839', 'Sentinel_Melee', 'art/sentinel/melee_b3_report.json'),
        ('melee_swing', 'Hand-axe swing / alternate melee', '864-887', 'Sentinel_Melee', 'art/sentinel/melee_b3_report.json'),
        ('standing_rest', 'Standing rest / settle and return (sit/rest block)', '704-718', None, 'art/sentinel/standing_rest_report.json'),
        ('celebrate', 'Celebration', '640-687; code requests 643-690', None, 'art/sentinel/celebrate_report.json'),
        ('ladder_up', 'Ladder climb up', '888-983', None, 'art/shared_motions/README.md'),
        ('ladder_down', 'Ladder climb down (reverse climb)', '888-983', None, 'art/shared_motions/README.md'),
        ('ladder_fall', 'Ladder fall', '984-1047', 'Sentinel_Death_Ladder', 'art/shared_motions/README.md'),
        ('dig_moat', 'Dig moat', '1048-1175', None, 'art/shared_motions/HUMAN_MOTION_HANDOFF.md'),
        ('fill_moat', 'Fill moat (reverse dig)', '1048-1175', None, 'art/shared_motions/HUMAN_MOTION_HANDOFF.md'),
        ('death_arrow', 'Arrow death', '1176-1367', 'Sentinel_Death_Arrow', 'art/sentinel/deaths_report.json'),
        ('death_forward', 'Forward death', '1368-1559', 'Sentinel_Death_Forward', 'art/sentinel/deaths_report.json'),
        ('death_backward', 'Backward death', '1560-1751', 'Sentinel_Death_Back', 'art/sentinel/deaths_report.json'),
    ]
    for identifier, label, slots, action, evidence in pending:
        assert (ROOT / evidence).is_file()
        rows.append({'id': identifier, 'label': label, 'slots': slots,
                     'status': 'existing_draft_needs_current_sentinel_review',
                     'historical_action': action, 'historical_evidence': evidence,
                     'note': 'Existing draft / earlier installation is preserved; current Sentinel approval is not recorded. Shared Hoplite approvals do not approve Sentinel-specific equipment fit.'})
    receipt = {
        'date': '2026-10-05', 'action': 'Sentinel_Hit_R49',
        'status': 'withdrawn_out_of_scope', 'required': False,
        'author_words': WORDS, 'followup': FOLLOWUP,
        'reason': 'Measured Archer carrier explicitly has no hit or flinch state. Agent selected an unrequired action without consulting the existing list.',
        'authority': 'art/hoplite/CARRIER_ARCHER.md#summary',
        'preservation': 'Archive R49 files and technical evidence; do not treat this scope correction as a quality approval or rejection. Approved R48 is the next-action baseline.',
        'candidate': 'D:/CodexArtReviews/sentinel_hit_r49/Sentinel_Hit_R49.blend',
        'candidate_sha256': '1e9875b11272f66d8ddd88c916a6f3c3757a8767f6a0f023e5acc7e5667c56b6',
    }
    write(HERE / 'disposition.json', receipt)
    checklist = {
        'date': '2026-10-05', 'unit': 'sentinel', 'carrier': 'Archer',
        'authority': ['art/hoplite/CARRIER_ARCHER.md', 'art/ANIMATION_PLAYBOOK.md#63-sentinel-runs-on-the-archer', 'art/NIGHT_SHIFT.md#sentinel-sol'],
        'carrier_sha256': hashlib.sha256(carrier.read_bytes()).hexdigest(),
        'scope': 'Current Sentinel 3D animation approvals. Historical drafts/installs and live-game acceptance remain separate.',
        'rows': rows, 'review_order': [row[0] for row in pending],
        'next_required_review': 'melee_stab',
        'excluded': [receipt, {'id': 'ready_to_shoot_idle_r32', 'required': False, 'status': 'optional_not_in_required_queue', 'reason': 'Author questioned necessity and selected alert/relaxed idles instead.'}],
        'after_3d_approval': ['Freeze current appearance and per-action render recipes', 'Carrier timing / facing / in-between mapping and shared-slot compatibility', 'Sprite render and atlas validation', 'Deployment receipt and author in-game review'],
    }
    write(UNIT / 'ANIMATION_CHECKLIST.json', checklist)
    lines = [
        '# Sentinel animation checklist', '',
        'Reconciled 2026-10-05 against [the measured Archer carrier](../hoplite/CARRIER_ARCHER.md),',
        '[the Sentinel guidance](../ANIMATION_PLAYBOOK.md#63-sentinel-runs-on-the-archer),',
        'and the author receipts in [CURRENT_REVIEW.json](CURRENT_REVIEW.json).', '',
        '**Next required review: hand-axe stab, then hand-axe swing.**', '',
        'Seven animation groups are approved in 3D. Twelve remaining entries have earlier drafts;',
        'they need review with the current Sentinel and his equipment. Climb/down and dig/fill',
        'share motions, so these entries are not twelve independent new clips.', '',
        '| Animation | Current status | Approved version or earlier evidence |',
        '|---|---|---|',
    ]
    for row in rows:
        if row['status'] == 'author_approved_3d':
            reference = f"[{row['action']}]({row['review']}/)"
            state = 'Author-approved in 3D'
        else:
            ref = Path(row['historical_evidence']).relative_to('art').as_posix()
            reference = f'[Earlier draft](../{ref})'
            state = 'Current Sentinel review pending'
        lines.append(f"| {row['label']} | {state} | {reference} |")
    lines += ['', 'Level shooting retains the approved R27 motion with the separately approved R29',
              'recurve deformation; direct up/down shooting retains R31. R38 and R39 retain',
              'the author-assigned alert and relaxed roles. Default speed is Crossbowman speed;',
              'walk is used normally, and sprint is prepared for the future faster-speed add-on.', '',
              'The sit/rest carrier block has an existing **standing-rest** replacement. This is',
              'separate from the approved relaxed idle. Existing Hoplite/shared-motion approvals',
              'remain valid; they do not establish fit for the current Sentinel loadout.', '',
              '**Excluded:** R49 hit reaction. The Archer has no hit/flinch state. It is archived',
              'as out of scope, with [the correction receipt](review/scope_correction_2026_10_05/disposition.json).',
              'R32 ready-to-shoot idle remains optional and is outside the required queue.', '',
              'After all required 3D reviews: freeze inputs, resolve carrier timing/facings and',
              'shared slots, render/validate sprites, then deployment and in-game acceptance.',
              'Earlier art installations are historical receipts; they do not mark the new',
              'current-look actions rendered, installed, or accepted in game.', '']
    (UNIT / 'ANIMATION_CHECKLIST.md').write_text('\n'.join(lines), encoding='utf-8', newline='\n')
    for row in t['motion_reviews']:
        if row.get('action') == 'Sentinel_Hit_R49':
            row.update(status='withdrawn_out_of_scope', required=False,
                       disposition='review/scope_correction_2026_10_05/disposition.json')
        elif row.get('action') == 'Sentinel_Downward_Bow_R30':
            row['status'] = 'superseded_by_approved_direct_down_r31'
        elif row.get('action') == 'Sentinel_Ready_Idle_R32':
            row['status'] = 'optional_not_in_required_queue'
    walk = t['approved_walk']
    media = read(UNIT / 'review/walk_free_swing_r48/media_audit.json')['actions']['walk']
    t.update(date='2026-10-05', request=FOLLOWUP,
             current_candidate=walk['candidate'], current_candidate_sha256=walk['candidate_sha256'],
             current_candidate_note='Approved R48 baseline restored. R49 hit archived as out of scope; next required review is hand-axe stab. Seven approvals preserved.',
             status='required_queue_reconciled_next_melee_stab',
             active_review=None, changed_actions=[],
             animation_checklist='ANIMATION_CHECKLIST.json',
             animation_preview=media['display']['path'], animation_front_preview=media['front']['path'],
             animation_side_preview=media['right']['path'], animation_game_preview=media['game']['path'],
             preview=media['front']['sheet'], side_preview=media['right']['sheet'], whole_figure=media['quarter']['sheet'])
    t.pop('hit_action', None)
    t['next_review'] = {'actions': ['melee_stab'], 'action': 'Sentinel_Melee',
                        'status': 'current_look_review_required_not_yet_prepared',
                        'authority': 'ANIMATION_CHECKLIST.json',
                        'note': 'Primary axe stab first, alternate swing next; shield on forearm, bow stowed. Historical action name is not a current-look approval.'}
    t['last_author_scope_correction'] = receipt
    if receipt not in t.setdefault('author_verdict_history', []):
        t['author_verdict_history'].append(receipt)
    t['last_author_verdict'] = receipt
    assert all(t[key] == protected[key] for key in keys)
    write(tracker_path, t)
    case_path = ROOT / 'art/reference_workflow/cases/sentinel-hit-r49/case.json'
    case = read(case_path)
    case['scope_disposition'] = receipt
    case['author_review'] = {'status': 'withdrawn_out_of_scope', 'candidate_sha256': receipt['candidate_sha256'],
                             'evidence': {'receipt': 'art/sentinel/review/scope_correction_2026_10_05/disposition.json', 'author_words': WORDS}}
    write(case_path, case)
    write(HERE / 'verification.json', {'date': '2026-10-05', 'approved_groups': 7,
          'remaining_required_entries': 12, 'protected_approval_records_unchanged': keys,
          'active_hit_removed': 'hit_action' not in t and t['active_review'] is None,
          'next_required_review': t['next_review']['actions'],
          'approved_walk_source_restored': t['current_candidate_sha256'] == protected['approved_walk']['candidate_sha256'],
          'native_assets_changed': False})
    print('Required queue reconciled: 7 approved groups, 12 pending entries; next: axe stab. R49 excluded. All approval records unchanged.')


if __name__ == '__main__':
    main()
