"""Freeze fresh cloth only after an actual reopened actor and root body review."""
import argparse
from pathlib import Path
import re

from case_common import OWN, WORK, NATIVE, MODEL_SHA, install, read


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ('actor-receipt', 'body-review', 'case'):
        p.add_argument('--' + flag, type=Path, required=True)
    for flag in ('actor-receipt-sha256', 'body-review-sha256'):
        p.add_argument('--' + flag, required=True)
    p.add_argument('--action-id', default='greeting_r42')
    a = p.parse_args()
    c = install(a.case)
    c.require(not a.case.exists(), 'Preserve prior case evidence; use a fresh owned case')
    c.require(re.fullmatch('greeting_r42(?:_[a-z0-9]+)*', a.action_id) is not None,
              'Explicit owned R42 action ID required')
    c.require(c.sha(a.actor_receipt) == a.actor_receipt_sha256, 'Actual actor receipt changed')
    actor = read(a.actor_receipt)
    c.require(actor['schema'] == 'lord_r42_unarmed_greeting_actor/1', 'New R42 actor schema required')
    c.require(actor['source']['sha256'] == MODEL_SHA and c.sha(actor['source']['path']) == MODEL_SHA,
              'Protected03bb source differs')
    candidate = actor['candidate']
    c.require(candidate['sha256'] != MODEL_SHA and c.sha(candidate['path']) == candidate['sha256'],
              'Actual new saved actor bytes required')
    c.require(actor['saved_reopen'] is True and actor['full_static_preservation'] is True
              and actor['mace_hidden'] is True, 'Actual reopened/preserved/unarmed actor required')
    macro = read(OWN.parent / 'macro_plan.json')
    clock = dict(frame_start=macro['frame_start'], frame_end=macro['frame_end'],
                 fps=macro['fps'], fps_base=1.0)
    c.require(actor['clock'] == clock, 'Actual actor and directed macro clock differ')
    visible = actor['visible_meshes']
    c.require(isinstance(visible, list) and len(visible) == len(set(visible)) == 40
              and all(isinstance(n, str) and n for n in visible) and 'Lord_Mace' not in visible,
              'Actual forty visible unarmed meshes required; do not inherit R41 inventory')
    active = actor['all_rig_actions'] if 'all_rig_actions' in actor else actor['active_actions']
    required = {'Shared_Humanoid_CC0_Rig', 'Lord_R26_Original_Quaternius_Arm_Rig'}
    c.require(required <= set(active) and 2 <= len(active) <= 4, 'Actual body/arm action slots required')
    for name, value in active.items():
        c.require(isinstance(name, str) and bool(name), 'Invalid rig name')
        c.require(value is None or (set(value) == {'name', 'slot'}
                  and isinstance(value['name'], str) and bool(value['name'])
                  and (value['slot'] is None or isinstance(value['slot'], str))), 'Invalid saved action/slot')
    c.require(all(active[n] is not None and active[n]['slot'] for n in required),
              'Body/arm actions need explicit actual saved slots')
    hand = actor['hand_profile']
    c.require(c.sha(hand['path']) == hand['sha256'], 'Actual new source-derived hand profile changed')
    authorities = dict(actor['authorities'])
    c.verify_files(authorities)
    macro_path = (OWN.parent / 'macro_plan.json').resolve()
    c.require(authorities.get(str(macro_path)) == c.sha(macro_path),
              'Actual actor producer must bind this exact macro; do not adopt newer same-clock direction')
    c.require(c.sha(a.body_review) == a.body_review_sha256, 'Root body review changed')
    review = read(a.body_review)
    c.require(review['actor_receipt_sha256'] == a.actor_receipt_sha256
              and review['candidate_sha256'] == candidate['sha256']
              and review['allow_fresh_cloth'] is True, 'Root must release this exact actor for fresh cloth')
    poses = review['reviewed_pose_frames']
    c.require(isinstance(poses, list) and len(set(poses)) >= 5
              and all(type(f) is int and clock['frame_start'] <= f <= clock['frame_end'] for f in poses),
              'Root actual five-pose body review required; schema alone is not readiness')
    for path, digest in ((a.actor_receipt, a.actor_receipt_sha256), (a.body_review, a.body_review_sha256),
                         (Path(candidate['path']), candidate['sha256']),
                         (Path(actor['source']['path']), MODEL_SHA), (Path(hand['path']), hand['sha256'])):
        authorities[str(path.resolve())] = digest
    native = NATIVE / a.action_id
    c.require(not native.exists(), 'Preserve existing native output; use a fresh action ID')
    action = dict(action_id=a.action_id, actor_scene=str(Path(candidate['path']).resolve()),
                  actor_sha256=candidate['sha256'], frame_start=clock['frame_start'], frame_end=clock['frame_end'],
                  fps=clock['fps'], loop=False, source_motion_provenance={
                      'actor_receipt_sha256': a.actor_receipt_sha256, 'root_body_review_sha256': a.body_review_sha256,
                      'actor_status': actor.get('status', 'UNSPECIFIED'),
                      'actor_cloth_ready': actor.get('cloth_ready', False),
                      'source': 'Actual directed unarmed R42 actor; UAL1 Idle_Talking_Loop overlay',
                      'scope': 'Root permits fresh cloth only. Actor diagnostic/contact coverage and author acceptance remain as recorded.'})
    c.validate_manifest(action)
    a.case.mkdir(parents=True, exist_ok=False)
    c.write(a.case / 'ACTOR_BINDING.json', dict(schema='lord_r42_fresh_cloth_binding/1',
            source_sha256=MODEL_SHA, actor_sha256=candidate['sha256'], clock=clock,
            active_actions=active, visible_meshes=sorted(visible), hand_profile=hand,
            authorities=authorities, scope='Actual reopened actor and root release; no R41 fist/carry proof inherited'))
    manifest = a.case / 'ACTOR.json'; c.write(manifest, action)
    deps, colliders = c.dependencies()
    with c.np.load(c.INPUT, allow_pickle=False) as data:
        c.validate_pattern(data)
    freeze = dict(schema=1, action=action, profile=c.profile_for('quiet_standing'),
        cloth_profile='quiet_standing', native_floor=None, terminal_settle_frames=0,
        approved_cape=str(c.APPROVED), approved_cape_sha256=c.APPROVED_SHA,
        pattern=str(c.INPUT), pattern_sha256=c.INPUT_SHA, dependencies=deps, colliders=colliders,
        warmup=120, cycles=4, case=str(a.case.resolve()), native_out=str(native),
        manifest_path=str(manifest.resolve()), manifest_sha256=c.sha(manifest),
        status='FROZEN INPUT ONLY; fresh preparation/solve/reopened audit/pixels/author unrun')
    c.validate_freeze(freeze); c.write(a.case / 'FREEZE.json', freeze)
    duration = clock['frame_end'] - clock['frame_start']
    print(dict(freeze=str(a.case / 'FREEZE.json'), freeze_sha256=c.sha(a.case / 'FREEZE.json'),
               native_samples=len(c.make_clock(action)), selected=[120, 120 + duration],
               integer_contacts=duration + 1, half_and_integer_replay=2 * duration + 1,
               native_launches=0))


if __name__ == '__main__':
    main()
