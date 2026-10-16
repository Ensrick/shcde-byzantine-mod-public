"""Freeze one cape-only trial against the exact previously prepared R42 actor."""
import argparse
from pathlib import Path
import re

from case_common import OWN, WORK, NATIVE, MODEL_SHA, install, read
from attachment import BODY_SHA


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', type=Path, required=True)
    parser.add_argument('--root-case-sha256', required=True)
    parser.add_argument('--body-review', type=Path, required=True)
    parser.add_argument('--body-review-sha256', required=True)
    parser.add_argument('--action-id', default='greeting_cape_r43')
    args = parser.parse_args()
    c = install(args.case)
    c.require(not args.case.exists(), 'Preserve prior trial; fresh owned case required')
    c.require(re.fullmatch('greeting_cape_r43(?:_[a-z0-9]+)*', args.action_id) is not None,
              'Explicit owned R43 cape action ID required')
    scope_path = OWN.parent / 'CASE.json'
    c.require(c.sha(scope_path) == args.root_case_sha256, 'Root cape-only authorization changed')
    scope = read(scope_path)
    c.require(scope['body_sha256'] == BODY_SHA
              and scope['prior_caped_sha256'] == c.R43_REFERENCE['candidate']['sha256']
              and scope['clock'] == dict(frame_start=0, frame_end=432, fps=60, fps_base=1),
              'Root scope must preserve exact R42 body and action clock')
    old_binding = read(c.R43_REFERENCE['binding']['path'])
    old_actor = read(c.R43_REFERENCE['actor']['path'])
    c.require(old_binding['schema'] == 'lord_r42_fresh_cloth_binding/1'
              and old_binding['source_sha256'] == MODEL_SHA
              and old_binding['actor_sha256'] == old_actor['actor_sha256'] == BODY_SHA,
              'Actual previously bound R42 actor required')
    c.require(c.sha(old_actor['actor_scene']) == BODY_SHA, 'Protected source actor changed')
    c.verify_files(old_binding['authorities'])
    c.require(c.sha(args.body_review) == args.body_review_sha256, 'Actual root body/cape release changed')
    review = read(args.body_review)
    actor_receipts = [digest for path, digest in old_binding['authorities'].items()
                      if Path(path).name == 'ACTOR.json']
    c.require(review['candidate_sha256'] == BODY_SHA and review['allow_fresh_cloth'] is True
              and review['actor_receipt_sha256'] in actor_receipts,
              'Root release must bind this actual unchanged R42 actor receipt/body')
    poses = review['reviewed_pose_frames']
    c.require(isinstance(poses, list) and len(set(poses)) >= 5
              and all(type(frame) is int and 0 <= frame <= 432 for frame in poses),
              'Root actual five-pose body review required')
    authorities = dict(old_binding['authorities'])
    authorities[str(scope_path.resolve())] = args.root_case_sha256
    authorities[str(args.body_review.resolve())] = args.body_review_sha256
    authorities.update(c.R43_REFERENCE_FILES)
    binding = dict(old_binding)
    binding.update(schema='lord_r43_tailored_cloth_binding/3', authorities=authorities,
                   scope='Cape-only tailored front gores/clasp fit; exact R42 all-phase body/static reference preserved')
    action = dict(old_actor)
    action.update(action_id=args.action_id, source_motion_provenance={
        'source': 'Verbatim already saved R42 unarmed greeting body; no action authoring',
        'r42_actor_manifest_sha256': c.R43_REFERENCE['actor']['sha256'],
        'r42_phase_authority_sha256': c.R43_REFERENCE['phases']['sha256'],
        'root_cape_scope_sha256': args.root_case_sha256,
        'scope': 'Fresh cape trial only; body and author acceptance remain as previously recorded.'})
    c.validate_manifest(action)
    native = NATIVE / args.action_id
    c.require(not native.exists(), 'Preserve prior native evidence; fresh trial action ID required')
    args.case.mkdir(parents=True, exist_ok=False)
    (args.case / 'TAILORED_PATTERN.npz').write_bytes(c.R43_PATTERN_BYTES)
    c.write(args.case / 'ACTOR_BINDING.json', binding)
    manifest = args.case / 'ACTOR.json'; c.write(manifest, action)
    deps, colliders = c.dependencies()
    with c.np.load(c.INPUT, allow_pickle=False) as data:
        c.validate_pattern(data)
    freeze = dict(schema=1, action=action, profile=c.profile_for('quiet_standing'),
        cloth_profile='quiet_standing', native_floor=None, terminal_settle_frames=0,
        approved_cape=str(c.APPROVED), approved_cape_sha256=c.APPROVED_SHA,
        pattern=str(c.INPUT), pattern_sha256=c.INPUT_SHA, dependencies=deps, colliders=colliders,
        warmup=240, cycles=4, case=str(args.case.resolve()), native_out=str(native),
        manifest_path=str(manifest.resolve()), manifest_sha256=c.sha(manifest),
        status='FROZEN INPUT ONLY; two hard collar pins, six released; fresh native/visual/author unrun')
    c.validate_freeze(freeze); c.write(args.case / 'FREEZE.json', freeze)
    print(dict(freeze=str(args.case / 'FREEZE.json'), freeze_sha256=c.sha(args.case / 'FREEZE.json'),
               native_samples=len(c.make_clock(action)), selected=[240, 672],
               integer_contacts=433, half_integer_replay=865, hard_pins=[5, 43], native_launches=0))


if __name__ == '__main__':
    main()
