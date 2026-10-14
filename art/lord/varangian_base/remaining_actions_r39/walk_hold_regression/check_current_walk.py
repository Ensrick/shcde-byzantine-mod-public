"""Check the current walking selection against the actual approved R38 sources.

This protects selection/provenance. It is not a new anatomical/contact audit.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json

HERE = Path(__file__).resolve().parent
CURRENT = HERE.parent / 'CURRENT_WALK.json'
APPROVAL = HERE.parent.parent / 'cape_arms_r38/AUTHOR_APPROVAL.json'
MEDIA_NAMES = {'arm_three_views', 'cape_right_side', 'cape_rear_quarter'}
BODY_ACTION = {'rig': 'Shared_Humanoid_CC0_Rig', 'name': 'Lord R23 compact paired carry walk',
               'slot': 'OBShared_Humanoid_CC0_Rig', 'frames': [240, 360], 'fps': 60}
RESTORED_REEL_SHA256 = '4215cb79bea40880c7abbdc9367f002829213e1febafb723e4418207ea7f1768'


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def validate(selected, approved, files=True):
    require(selected['required_hand_count'] == 2, 'Approved paired hold required')
    require(selected['active_arm_action_expected'] is None, 'New arm action cannot replace approved static carry')
    require(selected['body_action_expected'] == BODY_ACTION, 'Original approved body action/clock required')
    require(set(selected['review_aliases']) == {'calm_walk', 'armed_walk'}, 'Both walking references required')
    for name, actor in selected['review_aliases'].items():
        require(actor == approved['candidate'], name + ': selected scene is not the approved paired carry')
        if files:
            require(Path(actor['path']).stat().st_size == actor['bytes'], name + ': source size changed')
            require(digest(actor['path']) == actor['sha256'], name + ': approved source bytes changed')
    require(selected['body_only_authority'] == approved['arm_candidate'], 'Approved current outfit authority changed')
    if files:
        body = selected['body_only_authority']
        require(Path(body['path']).stat().st_size == body['bytes'] and digest(body['path']) == body['sha256'],
                'Approved body-only source bytes changed')
    require(set(selected['approved_media']) == MEDIA_NAMES, 'All three original approved walking media required')
    for name, media in selected['approved_media'].items():
        require(media == approved['shown_media'][name], 'Unapproved walking media selected')
        if files:
            require(digest(media['path']) == media['sha256'], 'Approved walking media bytes changed')
    require(selected['current_preview']['sha256'] == RESTORED_REEL_SHA256, 'Current preview is not the verified restored reel')
    if files:
        require(digest(selected['current_preview']['path']) == RESTORED_REEL_SHA256, 'Current reel bytes changed')
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    selected = json.loads(CURRENT.read_text(encoding='utf-8'))
    approved = json.loads(APPROVAL.read_text(encoding='utf-8'))
    validate(selected, approved)
    result = {'status': 'PASS original approved actor/media bytes and current paired selection',
              'coverage': 'Selection and byte identity only; no new native pose, rig or collision claim.'}
    if args.self_test:
        previous = json.loads((HERE.parent/'calm_walk/ACTOR_V5_RETRY2.json').read_text(encoding='utf-8'))
        rejected = copy.deepcopy(selected)
        rejected['review_aliases']['calm_walk'] = {
            'path': previous['actor_scene'], 'sha256': previous['actor_sha256']}
        try:
            validate(rejected, approved, files=False)
        except ValueError as exc:
            result['actual_rejected_v5_manifest'] = {'refused': True, 'reason': str(exc)}
        else:
            raise AssertionError('Actual rejected V5 selection was accepted')
        rejected = copy.deepcopy(selected)
        rejected['active_arm_action_expected'] = 'Lord_R39_Calm_Walk_Arms'
        try:
            validate(rejected, approved, files=False)
        except ValueError as exc:
            result['new_arm_action'] = {'refused': True, 'reason': str(exc)}
        else:
            raise AssertionError('Replacement arm action was accepted')
        for label, mutation in (
            ('missing_approved_media', lambda value: value.update(approved_media={})),
            ('changed_body_action', lambda value: value['body_action_expected'].update(name='Lord_R39_Calm_Walk_Body')),
            ('rejected_preview', lambda value: value['current_preview'].update(sha256=value['rejected_preview_sha256'])),
        ):
            rejected = copy.deepcopy(selected)
            mutation(rejected)
            try:
                validate(rejected, approved, files=False)
            except ValueError as exc:
                result[label] = {'refused': True, 'reason': str(exc)}
            else:
                raise AssertionError(label + ' was accepted')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
